"""YouTube — Publicación automática de videos propios de las noticias (YouTube Data API v3 + OAuth 2.0)."""
import os
import re
import uuid
import asyncio
import secrets
import urllib.parse
from datetime import datetime, timezone, timedelta
from typing import Optional

import httpx
from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict, Field

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
REVOKE_URL = "https://oauth2.googleapis.com/revoke"
API = "https://www.googleapis.com/youtube/v3"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly"
CHUNK = 8 * 1024 * 1024
MAX_ATTEMPTS = 5
BACKOFF_MIN = [1, 5, 15, 60, 180]
SHORT_MAX_SEC = 180
PRIVACY = ("private", "unlisted", "public")
JOB_STATES = ("pending", "processing", "published", "error", "review")
CATEGORY_LABELS = {"actualidad": "Actualidad", "culturas": "Culturas", "historias": "Historias", "sociedad": "Sociedad",
                   "mundo": "Mundo", "especiales": "Especiales", "multimedia": "Multimedia", "opinion": "Opinión"}
SITE_BASE = "https://nexodumnoticias.com"


class Retryable(Exception):
    pass


class Fatal(Exception):
    pass


class YtSettingsIn(BaseModel):
    model_config = ConfigDict(extra="ignore")
    auto_publish: bool = False
    default_privacy: str = Field("unlisted", pattern="^(private|unlisted|public)$")
    shorts_auto: bool = True
    add_to_tv: bool = True
    expected_channel_id: str = Field("", max_length=64)


class JobEditIn(BaseModel):
    model_config = ConfigDict(extra="ignore")
    title: str = Field(..., min_length=1, max_length=100)
    description: str = Field("", max_length=4900)
    tags: list = Field(default_factory=list, max_length=40)
    privacy: str = Field("unlisted", pattern="^(private|unlisted|public)$")
    is_short: bool = False


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def fernet() -> Fernet:
    key = os.environ.get("YOUTUBE_TOKEN_KEY", "")
    if not key:
        raise HTTPException(status_code=500, detail="Falta YOUTUBE_TOKEN_KEY en el servidor")
    return Fernet(key.encode())


def client_creds():
    cid = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
    secret = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
    return cid, secret


def public_base(request: Request) -> str:
    proto = request.headers.get("x-forwarded-proto", "https").split(",")[0].strip()
    host = (request.headers.get("x-forwarded-host") or request.headers.get("host", "")).split(",")[0].strip()
    return f"{proto}://{host}"


def clean_text(s: str) -> str:
    return re.sub(r"[<>]", "", s or "").strip()


def is_eligible(a: dict) -> bool:
    vf = a.get("video_file") or {}
    return a.get("status") == "published" and bool(vf.get("path")) and bool(a.get("video_rights"))


def classify_short(vf: dict, shorts_auto: bool) -> bool:
    w, h, d = int(vf.get("width") or 0), int(vf.get("height") or 0), int(vf.get("duration") or 0)
    return bool(shorts_auto and w and h and h > w and 0 < d <= SHORT_MAX_SEC)


def build_metadata(a: dict, is_short: bool) -> dict:
    title = clean_text(a.get("title", ""))[:100]
    if is_short and len(title) + 8 <= 100:
        title = f"{title} #Shorts"
    link = f"{SITE_BASE}/{a.get('category', '')}/{a.get('slug', '')}"
    author = (a.get("author") or "").strip()
    if not author or author.lower().startswith("administrador"):
        author = "Redacción NEXODUM Noticias"
    cat = CATEGORY_LABELS.get(a.get("category", ""), a.get("category", "").capitalize())
    lead = clean_text(a.get("excerpt") or a.get("subtitle") or "")
    parts = [lead, f"▶ Nota completa en NEXODUM Noticias: {link}", f"Informe: {author} — NEXODUM Noticias"]
    if a.get("video_credit"):
        parts.append(f"Imágenes: {clean_text(a['video_credit'])}")
    parts.append("NEXODUM Noticias — Historias que nos conectan\nhttps://nexodumnoticias.com")
    hashtags = ["#NEXODUM", f"#{re.sub(r'[^0-9A-Za-zÁÉÍÓÚáéíóúÑñ]', '', cat)}"]
    for t in a.get("tags", [])[:3]:
        h = re.sub(r"[^0-9A-Za-zÁÉÍÓÚáéíóúÑñ]", "", t)
        if h:
            hashtags.append(f"#{h}")
    parts.append(" ".join(dict.fromkeys(hashtags)))
    description = "\n\n".join(p for p in parts if p)[:4900]
    tags, total = [], 0
    for t in [*a.get("tags", []), cat, "NEXODUM Noticias", "noticias", "Argentina"]:
        t = clean_text(t)[:60]
        if t and t.lower() not in [x.lower() for x in tags] and total + len(t) + 2 <= 450:
            tags.append(t)
            total += len(t) + 2
    return {"title": title, "description": description, "tags": tags, "link": link, "author": author}


def build_youtube_router(db, get_current_user, ROLE_PERMISSIONS, get_object, logger):
    router = APIRouter(prefix="/api")
    token_cache = {"access": None, "exp": datetime.min.replace(tzinfo=timezone.utc)}

    def need_admin():
        async def checker(user: dict = Depends(get_current_user)) -> dict:
            if "youtube_admin" not in ROLE_PERMISSIONS.get(user.get("role", ""), set()):
                raise HTTPException(status_code=403, detail="Solo el Administrador gestiona la publicación en YouTube")
            return user
        return checker

    async def get_settings() -> dict:
        s = await db.yt_settings.find_one({"key": "main"}, {"_id": 0})
        if not s:
            s = {"key": "main", **YtSettingsIn().model_dump(), "test_ok": False, "test_job_id": ""}
            await db.yt_settings.insert_one(dict(s))
        return s

    async def get_auth() -> Optional[dict]:
        return await db.yt_auth.find_one({"key": "auth"}, {"_id": 0})

    async def log_job(job_id: str, msg: str, level: str = "info"):
        entry = {"at": iso(now_utc()), "level": level, "msg": msg[:500]}
        await db.yt_jobs.update_one({"id": job_id}, {"$push": {"log": {"$each": [entry], "$slice": -40}}})

    # ---------- tokens ----------
    async def access_token(force: bool = False) -> str:
        if not force and token_cache["access"] and token_cache["exp"] > now_utc() + timedelta(seconds=60):
            return token_cache["access"]
        auth = await get_auth()
        if not auth or auth.get("state") != "connected":
            raise Fatal("YouTube no está conectado")
        cid, secret = client_creds()
        try:
            refresh = fernet().decrypt(auth["refresh_token_enc"].encode()).decode()
        except InvalidToken:
            raise Fatal("No se pudo descifrar la credencial de YouTube: reconectá la cuenta")
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post(TOKEN_URL, data={"client_id": cid, "client_secret": secret,
                                              "refresh_token": refresh, "grant_type": "refresh_token"})
        if r.status_code in (400, 401):
            await db.yt_auth.update_one({"key": "auth"}, {"$set": {"state": "expired", "last_error": r.text[:300]}})
            raise Fatal("La autorización de YouTube expiró o fue revocada: reconectá la cuenta")
        if r.status_code >= 300:
            raise Retryable(f"Google OAuth respondió {r.status_code}")
        d = r.json()
        token_cache["access"] = d["access_token"]
        token_cache["exp"] = now_utc() + timedelta(seconds=int(d.get("expires_in", 3600)))
        return token_cache["access"]

    async def yt_get(path: str, params: dict) -> dict:
        tok = await access_token()
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.get(f"{API}/{path}", params=params, headers={"Authorization": f"Bearer {tok}"})
            if r.status_code == 401:
                tok = await access_token(force=True)
                r = await c.get(f"{API}/{path}", params=params, headers={"Authorization": f"Bearer {tok}"})
        if r.status_code >= 500:
            raise Retryable(f"YouTube respondió {r.status_code}")
        if r.status_code >= 400:
            raise Fatal(f"YouTube respondió {r.status_code}: {r.text[:300]}")
        return r.json()

    async def my_channel() -> dict:
        d = await yt_get("channels", {"part": "snippet", "mine": "true"})
        items = d.get("items") or []
        if not items:
            raise Fatal("La cuenta autorizada no tiene un canal de YouTube")
        ch = items[0]
        return {"channel_id": ch["id"], "channel_title": ch["snippet"].get("title", ""),
                "channel_handle": ch["snippet"].get("customUrl", ""),
                "thumbnail": ((ch["snippet"].get("thumbnails") or {}).get("default") or {}).get("url", "")}

    # ---------- OAuth ----------
    @router.get("/admin/youtube/status")
    async def status(request: Request, user: dict = Depends(need_admin())):
        cid, secret = client_creds()
        auth = await get_auth()
        s = await get_settings()
        counts = {st: await db.yt_jobs.count_documents({"status": st}) for st in JOB_STATES}
        since = iso(now_utc() - timedelta(hours=24))
        uploads_24h = await db.yt_jobs.count_documents({"uploaded_at": {"$gte": since}})
        safe_auth = None
        if auth:
            safe_auth = {k: auth.get(k) for k in ("state", "channel_id", "channel_title", "channel_handle", "thumbnail",
                                                  "connected_by", "connected_at", "last_test_at", "last_error")}
        base = public_base(request)
        return {"configured": bool(cid and secret and os.environ.get("YOUTUBE_TOKEN_KEY")),
                "client_id_set": bool(cid), "client_secret_set": bool(secret),
                "redirect_uri": f"{base}/api/admin/youtube/oauth/callback",
                "redirect_uri_production": f"{SITE_BASE}/api/admin/youtube/oauth/callback",
                "auth": safe_auth, "settings": {k: v for k, v in s.items() if k != "key"},
                "counts": counts, "uploads_24h": uploads_24h, "daily_upload_limit": 100}

    @router.post("/admin/youtube/connect")
    async def connect(request: Request, user: dict = Depends(need_admin())):
        cid, secret = client_creds()
        if not cid or not secret:
            raise HTTPException(status_code=400, detail="Faltan el ID de cliente y el secreto de Google")
        fernet()
        state = secrets.token_urlsafe(32)
        redirect_uri = f"{public_base(request)}/api/admin/youtube/oauth/callback"
        await db.yt_oauth_states.insert_one({"state": state, "user_id": user["id"], "user_name": user.get("name", ""),
                                             "redirect_uri": redirect_uri, "created": now_utc()})
        q = {"client_id": cid, "redirect_uri": redirect_uri, "response_type": "code", "scope": SCOPES,
             "access_type": "offline", "prompt": "consent select_account", "include_granted_scopes": "true", "state": state}
        return {"auth_url": f"{AUTH_URL}?{urllib.parse.urlencode(q)}"}

    @router.get("/admin/youtube/oauth/callback")
    async def oauth_callback(request: Request, state: str = "", code: str = "", error: str = ""):
        page = f"{public_base(request)}/redaccion-nexodum/youtube"

        def back(ok: bool, msg: str):
            return RedirectResponse(f"{page}?yt={'ok' if ok else 'error'}&msg={urllib.parse.quote(msg)}", status_code=302)

        st = await db.yt_oauth_states.find_one_and_delete({"state": state}) if state else None
        if not st or st["created"].replace(tzinfo=timezone.utc) < now_utc() - timedelta(minutes=10):
            return back(False, "La solicitud de autorización venció o no es válida. Intentá de nuevo.")
        if error or not code:
            return back(False, "Google no otorgó la autorización.")
        cid, secret = client_creds()
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post(TOKEN_URL, data={"code": code, "client_id": cid, "client_secret": secret,
                                              "redirect_uri": st["redirect_uri"], "grant_type": "authorization_code"})
        if r.status_code >= 300:
            logger.error("YouTube OAuth exchange failed: %s", r.text[:300])
            return back(False, "No se pudo completar la autorización con Google.")
        d = r.json()
        refresh = d.get("refresh_token")
        if not refresh:
            return back(False, "Google no entregó acceso permanente. Quitá el acceso de NEXODUM en tu cuenta de Google y conectá de nuevo.")
        granted = d.get("scope", "")
        if "youtube.upload" not in granted:
            return back(False, "Falta el permiso para subir videos. Conectá de nuevo y aceptá todos los permisos.")
        token_cache["access"] = d["access_token"]
        token_cache["exp"] = now_utc() + timedelta(seconds=int(d.get("expires_in", 3600)))
        try:
            async with httpx.AsyncClient(timeout=30) as c:
                cr = await c.get(f"{API}/channels", params={"part": "snippet", "mine": "true"},
                                 headers={"Authorization": f"Bearer {d['access_token']}"})
            items = cr.json().get("items") or []
        except Exception:
            items = []
        if not items:
            await revoke(refresh)
            return back(False, "La cuenta elegida no tiene un canal de YouTube.")
        ch = items[0]
        s = await get_settings()
        expected = (s.get("expected_channel_id") or "").strip()
        if not expected:
            tvs = await db.tv_settings.find_one({"key": "channel"}, {"_id": 0}) or {}
            expected = (tvs.get("youtube_channel_id") or "").strip()
        if expected and ch["id"] != expected:
            await revoke(refresh)
            token_cache["access"] = None
            return back(False, f"La cuenta elegida corresponde al canal «{ch['snippet'].get('title', '')}», que no es el canal oficial de NEXODUM. No se guardó la conexión.")
        prev_auth = await get_auth()
        if not prev_auth or prev_auth.get("channel_id") != ch["id"]:
            await db.yt_settings.update_one({"key": "main"}, {"$set": {"test_ok": False, "auto_publish": False}})
        await db.yt_auth.update_one({"key": "auth"}, {"$set": {
            "key": "auth", "state": "connected", "refresh_token_enc": fernet().encrypt(refresh.encode()).decode(),
            "channel_id": ch["id"], "channel_title": ch["snippet"].get("title", ""),
            "channel_handle": ch["snippet"].get("customUrl", ""),
            "thumbnail": ((ch["snippet"].get("thumbnails") or {}).get("default") or {}).get("url", ""),
            "connected_by": st["user_name"], "connected_at": iso(now_utc()), "scopes": granted, "last_error": ""}}, upsert=True)
        if not s.get("expected_channel_id"):
            await db.yt_settings.update_one({"key": "main"}, {"$set": {"expected_channel_id": ch["id"]}})
        logger.info("YouTube conectado: canal %s", ch["id"])
        return back(True, f"Canal conectado: {ch['snippet'].get('title', '')}")

    async def revoke(token: str):
        try:
            async with httpx.AsyncClient(timeout=20) as c:
                await c.post(REVOKE_URL, data={"token": token})
        except Exception as e:  # noqa: BLE001
            logger.warning("YouTube revoke failed: %s", e)

    @router.post("/admin/youtube/disconnect")
    async def disconnect(user: dict = Depends(need_admin())):
        auth = await get_auth()
        if auth and auth.get("refresh_token_enc"):
            try:
                await revoke(fernet().decrypt(auth["refresh_token_enc"].encode()).decode())
            except InvalidToken:
                pass
        await db.yt_auth.delete_one({"key": "auth"})
        await db.yt_settings.update_one({"key": "main"}, {"$set": {"auto_publish": False, "test_ok": False}})
        token_cache["access"] = None
        return {"ok": True}

    @router.post("/admin/youtube/test-connection")
    async def test_connection(user: dict = Depends(need_admin())):
        try:
            ch = await my_channel()
        except (Fatal, Retryable) as e:
            await db.yt_auth.update_one({"key": "auth"}, {"$set": {"last_error": str(e)}})
            raise HTTPException(status_code=400, detail=str(e))
        s = await get_settings()
        if s.get("expected_channel_id") and ch["channel_id"] != s["expected_channel_id"]:
            raise HTTPException(status_code=400, detail="El canal conectado no coincide con el canal oficial configurado")
        await db.yt_auth.update_one({"key": "auth"}, {"$set": {**ch, "last_test_at": iso(now_utc()), "last_error": ""}})
        return {"ok": True, **ch}

    @router.put("/admin/youtube/settings")
    async def save_settings(payload: YtSettingsIn, user: dict = Depends(need_admin())):
        s = await get_settings()
        data = payload.model_dump()
        auth = await get_auth()
        if data["auto_publish"] and not s.get("auto_publish"):
            if not auth or auth.get("state") != "connected":
                raise HTTPException(status_code=400, detail="Conectá YouTube antes de activar la publicación automática")
            if not s.get("test_ok"):
                raise HTTPException(status_code=400, detail="Primero completá una prueba privada satisfactoria")
        if auth and data["expected_channel_id"] and data["expected_channel_id"] != auth.get("channel_id"):
            raise HTTPException(status_code=400, detail="El canal oficial no coincide con el canal conectado")
        await db.yt_settings.update_one({"key": "main"}, {"$set": data})
        return await get_settings()

    # ---------- jobs ----------
    def job_out(j: dict) -> dict:
        j.pop("_id", None)
        j.pop("session_url", None)
        return j

    async def enqueue(article: dict, privacy: str, test: bool, created_by: str) -> dict:
        s = await get_settings()
        vf = article.get("video_file") or {}
        dedupe = f"{article['id']}:{vf.get('path')}:{'test' if test else 'pub'}"
        existing = await db.yt_jobs.find_one({"dedupe_key": dedupe}, {"_id": 0})
        if existing:
            return existing
        is_short = classify_short(vf, s.get("shorts_auto", True))
        meta = build_metadata(article, is_short)
        status, note = "pending", ""
        other = await db.yt_jobs.find_one({"file_path": vf.get("path"), "article_id": {"$ne": article["id"]}, "test": {"$ne": True}})
        if other:
            status, note = "review", "Este archivo ya se usó en otra noticia: revisá antes de publicar para evitar duplicados"
        if not vf.get("width") or not vf.get("height"):
            status, note = "review", "No se pudo leer el formato del video (horizontal/vertical): confirmá la clasificación"
        job = {"id": str(uuid.uuid4()), "dedupe_key": dedupe, "article_id": article["id"], "article_title": article.get("title", ""),
               "article_link": meta["link"], "file_path": vf.get("path"), "file_size": int(vf.get("size") or 0),
               "duration": int(vf.get("duration") or 0), "width": int(vf.get("width") or 0), "height": int(vf.get("height") or 0),
               "title": meta["title"], "description": meta["description"], "tags": meta["tags"], "author": meta["author"],
               "privacy": "private" if test else privacy, "is_short": is_short, "test": test, "status": status,
               "review_note": note, "attempts": 0, "next_attempt_at": iso(now_utc()), "last_error": "",
               "youtube_id": "", "youtube_url": "", "verified": False, "yt_upload_status": "", "tv_video_id": "",
               "created_by": created_by, "created_at": iso(now_utc()), "updated_at": iso(now_utc()), "log": []}
        try:
            await db.yt_jobs.insert_one(dict(job))
        except Exception:  # duplicate key race
            return await db.yt_jobs.find_one({"dedupe_key": dedupe}, {"_id": 0})
        await log_job(job["id"], "Trabajo creado" + (" (prueba privada)" if test else "") + (f" — {note}" if note else ""))
        await db.articles.update_one({"id": article["id"]}, {"$set": {"youtube.job_id": job["id"], "youtube.status": status}})
        return job

    async def on_article_published(article_id: str):
        try:
            s = await get_settings()
            auth = await get_auth()
            if not s.get("auto_publish") or not auth or auth.get("state") != "connected":
                return
            a = await db.articles.find_one({"id": article_id}, {"_id": 0})
            if a and is_eligible(a):
                await enqueue(a, s.get("default_privacy", "unlisted"), False, "automático")
        except Exception as e:  # noqa: BLE001
            logger.error("YouTube enqueue failed for %s: %s", article_id, e)

    @router.get("/admin/youtube/jobs")
    async def list_jobs(status: Optional[str] = None, user: dict = Depends(need_admin())):
        q = {"status": status} if status in JOB_STATES else {}
        items = await db.yt_jobs.find(q, {"_id": 0, "session_url": 0}).sort("created_at", -1).to_list(300)
        return {"items": items}

    @router.get("/admin/youtube/eligible")
    async def eligible(user: dict = Depends(need_admin())):
        q = {"status": "published", "video_file.path": {"$nin": [None, ""]}, "video_rights": True}
        arts = await db.articles.find(q, {"_id": 0, "id": 1, "title": 1, "category": 1, "slug": 1, "video_file": 1,
                                          "published_at": 1, "author": 1}).sort("published_at", -1).to_list(200)
        jobs = {j["article_id"] for j in await db.yt_jobs.find({"test": {"$ne": True}}, {"article_id": 1}).to_list(5000)}
        tests = {j["article_id"] for j in await db.yt_jobs.find({"test": True}, {"article_id": 1}).to_list(5000)}
        s = await get_settings()
        out = []
        for a in arts:
            a["queued"] = a["id"] in jobs
            a["tested"] = a["id"] in tests
            a["is_short"] = classify_short(a.get("video_file") or {}, s.get("shorts_auto", True))
            out.append(a)
        return {"items": out}

    async def load_eligible(article_id: str) -> dict:
        a = await db.articles.find_one({"id": article_id}, {"_id": 0})
        if not a:
            raise HTTPException(status_code=404, detail="Noticia no encontrada")
        if not is_eligible(a):
            raise HTTPException(status_code=400, detail="La noticia debe estar publicada, tener un video propio y la declaración de derechos")
        auth = await get_auth()
        if not auth or auth.get("state") != "connected":
            raise HTTPException(status_code=400, detail="Conectá YouTube primero")
        return a

    @router.post("/admin/youtube/test-upload/{article_id}")
    async def test_upload(article_id: str, user: dict = Depends(need_admin())):
        a = await load_eligible(article_id)
        job = await enqueue(a, "private", True, user.get("name", ""))
        await db.yt_settings.update_one({"key": "main"}, {"$set": {"test_job_id": job["id"]}})
        return job_out(job)

    @router.post("/admin/youtube/publish/{article_id}")
    async def publish_now(article_id: str, user: dict = Depends(need_admin())):
        a = await load_eligible(article_id)
        s = await get_settings()
        if not s.get("test_ok"):
            raise HTTPException(status_code=400, detail="Primero completá una prueba privada satisfactoria")
        return job_out(await enqueue(a, s.get("default_privacy", "unlisted"), False, user.get("name", "")))

    @router.post("/admin/youtube/jobs/{job_id}/retry")
    async def retry(job_id: str, user: dict = Depends(need_admin())):
        j = await db.yt_jobs.find_one({"id": job_id})
        if not j:
            raise HTTPException(status_code=404, detail="Trabajo no encontrado")
        if j["status"] not in ("error", "review"):
            raise HTTPException(status_code=400, detail="Solo se pueden reintentar trabajos con error o en revisión")
        nxt = "published" if j.get("youtube_id") else "pending"
        await db.yt_jobs.update_one({"id": job_id}, {"$set": {"status": nxt, "attempts": 0, "next_attempt_at": iso(now_utc()),
                                                              "last_error": "", "review_note": "", "updated_at": iso(now_utc())}})
        await log_job(job_id, f"Reintento solicitado por {user.get('name', '')}")
        return {"ok": True}

    @router.put("/admin/youtube/jobs/{job_id}")
    async def edit_job(job_id: str, payload: JobEditIn, user: dict = Depends(need_admin())):
        j = await db.yt_jobs.find_one({"id": job_id})
        if not j:
            raise HTTPException(status_code=404, detail="Trabajo no encontrado")
        if j["status"] not in ("pending", "error", "review") or j.get("youtube_id"):
            raise HTTPException(status_code=400, detail="Solo se editan trabajos que todavía no se subieron")
        data = payload.model_dump()
        data["title"] = clean_text(data["title"])[:100]
        data["description"] = clean_text(data["description"])
        data["tags"] = [clean_text(str(t))[:60] for t in data["tags"] if str(t).strip()]
        if j.get("test"):
            data["privacy"] = "private"
        await db.yt_jobs.update_one({"id": job_id}, {"$set": {**data, "updated_at": iso(now_utc())}})
        await log_job(job_id, f"Metadatos editados por {user.get('name', '')}")
        return job_out(await db.yt_jobs.find_one({"id": job_id}))

    @router.delete("/admin/youtube/jobs/{job_id}")
    async def cancel_job(job_id: str, user: dict = Depends(need_admin())):
        j = await db.yt_jobs.find_one({"id": job_id})
        if not j:
            raise HTTPException(status_code=404, detail="Trabajo no encontrado")
        if j.get("youtube_id") or j["status"] == "processing":
            raise HTTPException(status_code=400, detail="No se puede cancelar un video que ya está en YouTube o subiéndose")
        await db.yt_jobs.delete_one({"id": job_id})
        await db.articles.update_one({"id": j["article_id"]}, {"$unset": {"youtube": ""}})
        return {"ok": True}

    # ---------- worker ----------
    async def schedule_retry(job: dict, err: str, delay_min: Optional[int] = None):
        attempts = job.get("attempts", 0) + 1
        if attempts >= MAX_ATTEMPTS:
            await db.yt_jobs.update_one({"id": job["id"]}, {"$set": {"status": "error", "attempts": attempts, "last_error": err,
                                                                     "updated_at": iso(now_utc())}})
            await db.articles.update_one({"id": job["article_id"]}, {"$set": {"youtube.status": "error"}})
            await log_job(job["id"], f"Error definitivo tras {attempts} intentos: {err}", "error")
            return
        wait = delay_min if delay_min is not None else BACKOFF_MIN[min(attempts - 1, len(BACKOFF_MIN) - 1)]
        back_to = "published" if job.get("youtube_id") else "pending"
        await db.yt_jobs.update_one({"id": job["id"]}, {"$set": {
            "status": back_to, "attempts": attempts, "last_error": err, "updated_at": iso(now_utc()),
            "next_attempt_at": iso(now_utc() + timedelta(minutes=wait))}})
        await log_job(job["id"], f"Intento {attempts} falló: {err}. Nuevo intento en {wait} min", "warning")

    def classify_http(r: httpx.Response):
        if r.status_code >= 500 or r.status_code == 429:
            raise Retryable(f"YouTube respondió {r.status_code}")
        body = r.text[:400]
        if r.status_code == 403 and ("quotaExceeded" in body or "uploadLimitExceeded" in body or "rateLimitExceeded" in body):
            raise Retryable("QUOTA: se alcanzó el límite diario de YouTube")
        raise Fatal(f"YouTube rechazó la subida ({r.status_code}): {body}")

    async def upload(job: dict) -> dict:
        data, _ = await asyncio.to_thread(get_object, job["file_path"])
        total = len(data)
        tok = await access_token()
        session = job.get("session_url") or ""
        offset = 0
        async with httpx.AsyncClient(timeout=httpx.Timeout(120, connect=30)) as c:
            if session:
                r = await c.put(session, headers={"Authorization": f"Bearer {tok}", "Content-Range": f"bytes */{total}", "Content-Length": "0"})
                if r.status_code in (200, 201):
                    return r.json()
                if r.status_code == 308:
                    rng = r.headers.get("Range", "")
                    offset = int(rng.split("-")[-1]) + 1 if rng else 0
                    await log_job(job["id"], f"Reanudando subida desde {offset // (1024 * 1024)} MB")
                else:
                    session = ""
            if not session:
                body = {"snippet": {"title": job["title"], "description": job["description"], "tags": job["tags"],
                                    "categoryId": "25", "defaultLanguage": "es", "defaultAudioLanguage": "es"},
                        "status": {"privacyStatus": job["privacy"], "selfDeclaredMadeForKids": False,
                                   "containsSyntheticMedia": False, "embeddable": True}}
                r = await c.post(f"{UPLOAD_URL}?uploadType=resumable&part=snippet,status", json=body,
                                 headers={"Authorization": f"Bearer {tok}", "X-Upload-Content-Length": str(total),
                                          "X-Upload-Content-Type": "video/*"})
                if r.status_code == 401:
                    tok = await access_token(force=True)
                    raise Retryable("Token renovado, se reintenta")
                if r.status_code >= 300:
                    classify_http(r)
                session = r.headers["Location"]
                await db.yt_jobs.update_one({"id": job["id"]}, {"$set": {"session_url": session}})
                await log_job(job["id"], f"Sesión de subida iniciada ({total // (1024 * 1024)} MB)")
            while offset < total:
                end = min(offset + CHUNK, total) - 1
                try:
                    r = await c.put(session, content=data[offset:end + 1], headers={
                        "Authorization": f"Bearer {tok}", "Content-Range": f"bytes {offset}-{end}/{total}"})
                except httpx.HTTPError as e:
                    raise Retryable(f"Corte de conexión durante la subida: {e.__class__.__name__}")
                if r.status_code == 308:
                    rng = r.headers.get("Range", "")
                    offset = int(rng.split("-")[-1]) + 1 if rng else 0
                    await db.yt_jobs.update_one({"id": job["id"]}, {"$set": {"bytes_sent": offset}})
                    continue
                if r.status_code in (200, 201):
                    return r.json()
                if r.status_code == 404:
                    await db.yt_jobs.update_one({"id": job["id"]}, {"$set": {"session_url": ""}})
                    raise Retryable("La sesión de subida venció; se inicia una nueva")
                if r.status_code == 401:
                    await access_token(force=True)
                    raise Retryable("Token renovado, se reanuda")
                classify_http(r)
        raise Retryable("La subida terminó sin respuesta de YouTube")

    async def after_publish(job: dict, video_id: str):
        url = f"https://www.youtube.com/shorts/{video_id}" if job.get("is_short") else f"https://www.youtube.com/watch?v={video_id}"
        await db.yt_jobs.update_one({"id": job["id"]}, {"$set": {
            "status": "published", "youtube_id": video_id, "youtube_url": url, "session_url": "", "uploaded_at": iso(now_utc()),
            "attempts": 0, "last_error": "", "next_attempt_at": iso(now_utc() + timedelta(minutes=1)), "updated_at": iso(now_utc())}})
        await db.articles.update_one({"id": job["article_id"]}, {"$set": {"youtube": {
            "job_id": job["id"], "status": "published", "video_id": video_id, "url": url, "privacy": job["privacy"],
            "is_short": job.get("is_short", False), "published_at": iso(now_utc())}}})
        await log_job(job["id"], f"Subido a YouTube: {url} ({job['privacy']})")
        s = await get_settings()
        if s.get("add_to_tv") and not job.get("test") and not job.get("tv_video_id"):
            tv_id = str(uuid.uuid4())
            a = await db.articles.find_one({"id": job["article_id"]}, {"_id": 0, "video_file": 1, "image": 1}) or {}
            await db.tv_videos.insert_one({
                "id": tv_id, "title": job["title"].replace(" #Shorts", ""), "description": job["description"][:1000],
                "program_id": "", "genre": "noticiero", "source_type": "file", "url": (a.get("video_file") or {}).get("url", ""),
                "duration_sec": job.get("duration", 0), "thumbnail": a.get("image", ""), "origin": "", "origin_authorized": False,
                "in_library": True, "in_continuity": False, "continuity_order": 0, "language": "es", "subtitles_url": "",
                "assigned_to": [], "status": "pending", "created_by": "youtube", "created_by_name": "YouTube — Publicación automática",
                "created_at": iso(now_utc()), "updated_at": iso(now_utc()), "approved_by": "", "review_note": "",
                "youtube_url": url, "article_id": job["article_id"]})
            await db.yt_jobs.update_one({"id": job["id"]}, {"$set": {"tv_video_id": tv_id}})
            await log_job(job["id"], "Agregado a la videoteca de NEXODUM TV como pendiente de aprobación")

    async def verify(job: dict):
        d = await yt_get("videos", {"part": "status,processingDetails", "id": job["youtube_id"]})
        items = d.get("items") or []
        if not items:
            raise Retryable("YouTube todavía no muestra el video")
        st = items[0].get("status", {})
        up = st.get("uploadStatus", "")
        upd = {"yt_upload_status": up, "yt_privacy": st.get("privacyStatus", ""), "updated_at": iso(now_utc())}
        if up == "processed":
            upd.update({"verified": True, "verified_at": iso(now_utc()), "attempts": 0})
            await db.yt_jobs.update_one({"id": job["id"]}, {"$set": upd})
            await log_job(job["id"], f"Verificado en YouTube: procesado ({st.get('privacyStatus', '')})")
            if job.get("test"):
                await db.yt_settings.update_one({"key": "main"}, {"$set": {"test_ok": True, "test_ok_at": iso(now_utc())}})
            return
        if up in ("rejected", "failed", "deleted"):
            reason = st.get("rejectionReason") or st.get("failureReason") or up
            upd.update({"status": "review", "review_note": f"YouTube marcó el video como «{up}»: {reason}"})
            await db.yt_jobs.update_one({"id": job["id"]}, {"$set": upd})
            await db.articles.update_one({"id": job["article_id"]}, {"$set": {"youtube.status": "review"}})
            await log_job(job["id"], upd["review_note"], "error")
            return
        await db.yt_jobs.update_one({"id": job["id"]}, {"$set": {**upd, "next_attempt_at": iso(now_utc() + timedelta(minutes=2))}})

    async def process(job: dict):
        try:
            if job.get("youtube_id"):
                await verify(job)
                return
            a = await db.articles.find_one({"id": job["article_id"]}, {"_id": 0})
            if not a or not is_eligible(a):
                await db.yt_jobs.update_one({"id": job["id"]}, {"$set": {
                    "status": "review", "review_note": "La noticia ya no está publicada o perdió el video/derechos", "updated_at": iso(now_utc())}})
                await log_job(job["id"], "Pausado: la noticia ya no es elegible", "warning")
                return
            await log_job(job["id"], f"Procesando (intento {job.get('attempts', 0) + 1})")
            res = await upload(job)
            await after_publish(job, res["id"])
        except Retryable as e:
            delay = 360 if str(e).startswith("QUOTA") else None
            await schedule_retry(job, str(e), delay)
        except Fatal as e:
            await db.yt_jobs.update_one({"id": job["id"]}, {"$set": {"status": "error", "last_error": str(e), "updated_at": iso(now_utc())}})
            await db.articles.update_one({"id": job["article_id"]}, {"$set": {"youtube.status": "error"}})
            await log_job(job["id"], str(e), "error")
        except Exception as e:  # noqa: BLE001
            logger.exception("YouTube job %s failed", job["id"])
            await schedule_retry(job, f"Error inesperado: {e.__class__.__name__}")

    async def worker():
        while True:
            try:
                auth = await get_auth()
                if auth and auth.get("state") == "connected":
                    now = iso(now_utc())
                    lease = iso(now_utc() + timedelta(minutes=30))
                    job = await db.yt_jobs.find_one_and_update(
                        {"$or": [{"status": "pending", "next_attempt_at": {"$lte": now}},
                                 {"status": "processing", "lease_until": {"$lte": now}}]},
                        {"$set": {"status": "processing", "lease_until": lease, "updated_at": now}},
                        sort=[("next_attempt_at", 1)], return_document=True, projection={"_id": 0})
                    if not job:
                        job = await db.yt_jobs.find_one_and_update(
                            {"status": "published", "verified": False, "next_attempt_at": {"$lte": now}},
                            {"$set": {"next_attempt_at": iso(now_utc() + timedelta(minutes=2))}},
                            return_document=True, projection={"_id": 0})
                    if job:
                        await process(job)
                        continue
            except Exception as e:  # noqa: BLE001
                logger.error("YouTube worker loop: %s", e)
            await asyncio.sleep(15)

    async def startup():
        await db.yt_jobs.create_index("id", unique=True)
        await db.yt_jobs.create_index("dedupe_key", unique=True)
        await db.yt_jobs.create_index([("status", 1), ("next_attempt_at", 1)])
        await db.yt_oauth_states.create_index("created", expireAfterSeconds=900)
        asyncio.create_task(worker())

    return router, on_article_published, startup
