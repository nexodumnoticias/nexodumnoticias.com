"""NEXODUM TV: programas, grilla (EPG), videoteca, continuidad, señal en vivo y aprobaciones."""
import os
import re
import uuid
import asyncio
import hashlib
import io
import zipfile
import hmac
import secrets
import requests
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import List, Optional
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File, Form
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

TZ = ZoneInfo("America/Argentina/Buenos_Aires")
BASE_DIR = Path(__file__).parent
CACHE_DIR = BASE_DIR / "tv_cache"
VIDEO_MIME = {"mp4": "video/mp4", "webm": "video/webm", "m4v": "video/mp4"}
MAX_VIDEO_BYTES = 300 * 1024 * 1024
CONTINUITY_ANCHOR = datetime(2026, 1, 1, tzinfo=TZ)

TV_STATES = ["draft", "pending", "approved", "rejected"]
GENRES = ["noticiero", "entrevista", "informe", "documental", "cultural", "local", "argentina", "internacional", "especial"]


class ProgramIn(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str
    description: str = ""
    genre: str = "noticiero"
    host: str = ""
    image: str = ""
    language: str = "es"
    assigned_to: List[str] = Field(default_factory=list)


class VideoIn(BaseModel):
    model_config = ConfigDict(extra="ignore")
    title: str
    description: str = ""
    program_id: str = ""
    genre: str = "noticiero"
    source_type: str = "youtube"  # youtube | file
    url: str
    duration_sec: int = 0
    thumbnail: str = ""
    origin: str = ""  # fuente original (retransmisiones autorizadas)
    origin_authorized: bool = False
    in_library: bool = True
    in_continuity: bool = False
    continuity_order: int = 0
    language: str = "es"
    subtitles_url: str = ""
    assigned_to: List[str] = Field(default_factory=list)


class SlotIn(BaseModel):
    model_config = ConfigDict(extra="ignore")
    program_id: str = ""
    title: str = ""
    kind: str = "vod"  # vod | live
    weekday: int = 0  # 0 = lunes
    date: str = ""  # YYYY-MM-DD opcional (emisión única)
    start: str = "20:00"  # HH:MM
    duration_min: int = 60
    video_id: str = ""
    live_source_type: str = "youtube"  # youtube | hls
    live_url: str = ""
    origin: str = ""
    notes: str = ""
    assigned_to: List[str] = Field(default_factory=list)


class SignalIn(BaseModel):
    model_config = ConfigDict(extra="ignore")
    source_type: str = "youtube"
    url: str = ""
    title: str = ""
    message: str = ""
    origin: str = ""


class HeartbeatIn(BaseModel):
    model_config = ConfigDict(extra="ignore")
    mode: str = Field("slate", pattern="^(live|breaking|recorded|slate)$")
    title: Optional[str] = Field(None, max_length=300)
    video_id: Optional[str] = Field(None, max_length=64)
    origin: str = Field("", max_length=300)
    since: Optional[str] = Field(None, max_length=40)
    output_ok: bool = False
    uplink_ok: bool = False
    uplink_configured: bool = False
    output_restarts: int = 0
    live_input_ready: bool = False
    failed_ids: List[str] = Field(default_factory=list, max_length=200)
    uptime_sec: int = 0
    version: str = Field("", max_length=20)
    cache_files: int = 0
    api_ok: bool = False
    last_error: str = Field("", max_length=500)


class SettingsIn(BaseModel):
    model_config = ConfigDict(extra="ignore")
    rtmp_server: str = ""
    stream_key: Optional[str] = None
    youtube_channel_url: str = ""
    default_hls_url: str = ""
    youtube_channel_id: str = ""
    playout_enabled: bool = False
    languages: List[str] = Field(default_factory=lambda: ["es"])
    subtitles_enabled: bool = False


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def clean(doc: Optional[dict]) -> Optional[dict]:
    if doc:
        doc.pop("_id", None)
    return doc


def parse_hhmm(s: str):
    m = re.match(r"^(\d{1,2}):(\d{2})$", s or "")
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        raise HTTPException(status_code=400, detail="Horario inválido (usá HH:MM)")
    return int(m.group(1)), int(m.group(2))


def slot_occurrences(slot: dict, frm: datetime, to: datetime):
    """Yield (start, end) local datetimes for a slot between frm and to."""
    h, mi = parse_hhmm(slot["start"])
    dur = timedelta(minutes=max(1, int(slot.get("duration_min", 60))))
    if slot.get("date"):
        try:
            d = datetime.strptime(slot["date"], "%Y-%m-%d")
        except ValueError:
            return
        st = datetime(d.year, d.month, d.day, h, mi, tzinfo=TZ)
        if st + dur > frm and st < to:
            yield st, st + dur
        return
    day = (frm - timedelta(days=1)).date()
    while datetime(day.year, day.month, day.day, tzinfo=TZ) < to:
        if day.weekday() == int(slot.get("weekday", 0)):
            st = datetime(day.year, day.month, day.day, h, mi, tzinfo=TZ)
            if st + dur > frm and st < to:
                yield st, st + dur
        day += timedelta(days=1)


YT_ID_RE = re.compile(r"(?:v=|youtu\.be/|/shorts/|/live/|/embed/|/v/)([\w-]{11})")


def check_youtube_embeddable(url: str):
    """Verifica vía oEmbed que el video exista y permita inserción en sitios externos."""
    m = YT_ID_RE.search(url or "") or re.fullmatch(r"([\w-]{11})", (url or "").strip())
    if not m:
        raise HTTPException(status_code=400, detail="URL de YouTube inválida")
    try:
        r = requests.get("https://www.youtube.com/oembed",
                         params={"url": f"https://www.youtube.com/watch?v={m.group(1)}", "format": "json"}, timeout=8)
    except requests.RequestException:
        return
    if r.status_code in (401, 403):
        raise HTTPException(status_code=400, detail="El propietario de este video de YouTube no permite insertarlo en otros sitios. Elegí otro video.")
    if r.status_code in (400, 404):
        raise HTTPException(status_code=400, detail="El video de YouTube no existe, es privado o fue eliminado.")


def build_tv_router(db, get_current_user, role_permissions, put_object, get_object, logger):
    router = APIRouter(prefix="/api")
    CACHE_DIR.mkdir(exist_ok=True)

    def perms(user):
        return role_permissions.get(user.get("role", ""), set())

    def need(perm):
        async def checker(user: dict = Depends(get_current_user)) -> dict:
            if perm not in perms(user):
                raise HTTPException(status_code=403, detail="No tenés permisos para esta acción en NEXODUM TV")
            return user
        return checker

    def need_any(*wanted):
        async def checker(user: dict = Depends(get_current_user)) -> dict:
            if not perms(user) & set(wanted):
                raise HTTPException(status_code=403, detail="No tenés permisos para subir videos")
            return user
        return checker

    async def audit(user, action, target_type="", target_id="", detail=""):
        await db.tv_audit.insert_one({
            "id": str(uuid.uuid4()), "at": iso(now_utc()), "user_id": user["id"], "user_name": user.get("name", ""),
            "role": user.get("role"), "action": action, "target_type": target_type, "target_id": target_id, "detail": detail,
        })

    async def get_settings() -> dict:
        s = await db.tv_settings.find_one({"key": "channel"}, {"_id": 0})
        if not s:
            s = {"key": "channel", "live": {"active": False}, "breaking": {"active": False},
                 "rtmp_server": "rtmps://a.rtmps.youtube.com:443/live2", "stream_key": "", "youtube_channel_url": "",
                 "default_hls_url": "", "languages": ["es"], "subtitles_enabled": False}
            await db.tv_settings.insert_one(dict(s))
        return s

    def visible_query(user):
        if "tv_prepare" in perms(user):
            return {}
        return {"$or": [{"assigned_to": user["id"]}, {"created_by": user["id"]}]}

    def initial_status(user, requested: str = "draft"):
        if "tv_admin" in perms(user):
            return "approved"
        return "pending" if requested == "pending" else "draft"

    # -------- generic CRUD for programs / videos / slots --------
    COLLECTIONS = {"programs": "tv_programs", "videos": "tv_videos", "slots": "tv_slots"}
    LABELS = {"programs": "programa", "videos": "video", "slots": "bloque de grilla"}

    def validate(kind, data):
        if kind == "videos":
            if data["source_type"] not in ("youtube", "file"):
                raise HTTPException(status_code=400, detail="Fuente de video inválida")
            if data["duration_sec"] < 1 and data["in_continuity"]:
                raise HTTPException(status_code=400, detail="Para usar el video en continuidad indicá su duración")
            if data["origin"] and not data["origin_authorized"]:
                raise HTTPException(status_code=400, detail="Confirmá la autorización de la fuente original para retransmitir")
            if data["source_type"] == "youtube":
                check_youtube_embeddable(data["url"])
        if kind == "slots":
            parse_hhmm(data["start"])
            if data["kind"] not in ("vod", "live"):
                raise HTTPException(status_code=400, detail="Tipo de bloque inválido")
            if not 0 <= int(data["weekday"]) <= 6:
                raise HTTPException(status_code=400, detail="Día inválido")
            if data["kind"] == "live" and data["live_source_type"] not in ("youtube", "hls", "playout"):
                raise HTTPException(status_code=400, detail="Fuente de directo inválida")
            if data["kind"] == "vod" and not data["video_id"]:
                raise HTTPException(status_code=400, detail="Elegí el video a emitir en este bloque")
            if data["duration_min"] < 1 or data["duration_min"] > 24 * 60:
                raise HTTPException(status_code=400, detail="Duración inválida")

    def make_crud(kind, model):
        coll = COLLECTIONS[kind]

        @router.get(f"/admin/tv/{kind}", name=f"tv_list_{kind}")
        async def list_items(user: dict = Depends(need("tv_view"))):
            items = await db[coll].find(visible_query(user), {"_id": 0}).sort("updated_at", -1).to_list(2000)
            return {"items": items}

        @router.post(f"/admin/tv/{kind}", name=f"tv_create_{kind}")
        async def create_item(payload: model, request: Request, user: dict = Depends(need("tv_prepare"))):
            data = payload.model_dump()
            validate(kind, data)
            requested = request.query_params.get("submit") and "pending" or "draft"
            now = iso(now_utc())
            data.update({"id": str(uuid.uuid4()), "status": initial_status(user, requested), "created_by": user["id"],
                         "created_by_name": user.get("name", ""), "created_at": now, "updated_at": now,
                         "approved_by": user.get("name", "") if "tv_admin" in perms(user) else "", "review_note": ""})
            await db[coll].insert_one(dict(data))
            await audit(user, "crear", kind, data["id"], data.get("title") or data.get("name", ""))
            return clean(data)

        @router.put(f"/admin/tv/{kind}/{{item_id}}", name=f"tv_update_{kind}")
        async def update_item(item_id: str, payload: model, user: dict = Depends(need("tv_prepare"))):
            existing = await db[coll].find_one({"id": item_id})
            if not existing:
                raise HTTPException(status_code=404, detail=f"No se encontró el {LABELS[kind]}")
            p = perms(user)
            if "tv_manage" not in p and existing.get("created_by") != user["id"]:
                raise HTTPException(status_code=403, detail="Solo podés editar tus propias propuestas")
            data = payload.model_dump()
            validate(kind, data)
            data["updated_at"] = iso(now_utc())
            # Cualquier modificación sin rol Administrador vuelve a requerir aprobación
            if "tv_admin" not in p:
                data["status"] = "pending" if existing.get("status") in ("approved", "pending") else existing.get("status", "draft")
            await db[coll].update_one({"id": item_id}, {"$set": data})
            await audit(user, "editar", kind, item_id, data.get("title") or data.get("name", ""))
            return clean(await db[coll].find_one({"id": item_id}))

        @router.delete(f"/admin/tv/{kind}/{{item_id}}", name=f"tv_delete_{kind}")
        async def delete_item(item_id: str, user: dict = Depends(need("tv_prepare"))):
            existing = await db[coll].find_one({"id": item_id})
            if not existing:
                raise HTTPException(status_code=404, detail=f"No se encontró el {LABELS[kind]}")
            p = perms(user)
            if "tv_admin" not in p and not (existing.get("created_by") == user["id"] and existing.get("status") != "approved"):
                raise HTTPException(status_code=403, detail="Solo el Administrador puede eliminar contenidos aprobados")
            await db[coll].delete_one({"id": item_id})
            await audit(user, "eliminar", kind, item_id, existing.get("title") or existing.get("name", ""))
            return {"ok": True}

        @router.post(f"/admin/tv/{kind}/{{item_id}}/submit", name=f"tv_submit_{kind}")
        async def submit_item(item_id: str, user: dict = Depends(need("tv_prepare"))):
            existing = await db[coll].find_one({"id": item_id})
            if not existing:
                raise HTTPException(status_code=404, detail=f"No se encontró el {LABELS[kind]}")
            if existing.get("status") == "approved":
                return {"ok": True, "status": "approved"}
            if "tv_manage" not in perms(user) and existing.get("created_by") != user["id"]:
                raise HTTPException(status_code=403, detail="Solo podés enviar tus propias propuestas")
            await db[coll].update_one({"id": item_id}, {"$set": {"status": "pending", "updated_at": iso(now_utc())}})
            await audit(user, "enviar a aprobación", kind, item_id)
            return {"ok": True, "status": "pending"}

        @router.post(f"/admin/tv/{kind}/{{item_id}}/approve", name=f"tv_approve_{kind}")
        async def approve_item(item_id: str, user: dict = Depends(need("tv_admin"))):
            res = await db[coll].update_one({"id": item_id}, {"$set": {
                "status": "approved", "approved_by": user.get("name", ""), "review_note": "", "updated_at": iso(now_utc())}})
            if not res.matched_count:
                raise HTTPException(status_code=404, detail=f"No se encontró el {LABELS[kind]}")
            await audit(user, "aprobar", kind, item_id)
            return {"ok": True, "status": "approved"}

        @router.post(f"/admin/tv/{kind}/{{item_id}}/reject", name=f"tv_reject_{kind}")
        async def reject_item(item_id: str, body: dict = None, user: dict = Depends(need("tv_admin"))):
            note = (body or {}).get("note", "")
            res = await db[coll].update_one({"id": item_id}, {"$set": {
                "status": "rejected", "review_note": note, "updated_at": iso(now_utc())}})
            if not res.matched_count:
                raise HTTPException(status_code=404, detail=f"No se encontró el {LABELS[kind]}")
            await audit(user, "rechazar", kind, item_id, note)
            return {"ok": True, "status": "rejected"}

    make_crud("programs", ProgramIn)
    make_crud("videos", VideoIn)
    make_crud("slots", SlotIn)

    @router.get("/admin/tv/pending")
    async def pending(user: dict = Depends(need("tv_manage"))):
        out = {}
        for k, c in COLLECTIONS.items():
            out[k] = await db[c].find({"status": "pending"}, {"_id": 0}).sort("updated_at", -1).to_list(500)
        return out

    @router.get("/admin/tv/audit")
    async def audit_log(user: dict = Depends(need("tv_manage"))):
        items = await db.tv_audit.find({}, {"_id": 0}).sort("at", -1).to_list(300)
        return {"items": items}

    @router.get("/admin/tv/assignees")
    async def assignees(user: dict = Depends(need("tv_prepare"))):
        users = await db.users.find({"active": {"$ne": False}}, {"_id": 0, "id": 1, "name": 1, "role": 1}).to_list(500)
        return {"items": users}

    # -------- live signal + breaking (admin only) --------
    async def set_signal(field, active, payload: Optional[SignalIn], user):
        if active:
            if payload.source_type not in ("youtube", "hls", "playout"):
                raise HTTPException(status_code=400, detail="Fuente inválida (YouTube Live, HLS o servidor de emisión)")
            if payload.source_type != "playout" and not payload.url.strip():
                raise HTTPException(status_code=400, detail="Indicá la URL de la señal")
            value = {**payload.model_dump(), "active": True, "started_at": iso(now_utc()), "by": user.get("name", "")}
        else:
            value = {"active": False, "ended_at": iso(now_utc()), "by": user.get("name", "")}
        await get_settings()
        await db.tv_settings.update_one({"key": "channel"}, {"$set": {field: value}})
        label = {"live": "señal en directo", "breaking": "interrupción por último momento"}[field]
        await audit(user, ("iniciar " if active else "finalizar ") + label, "signal", field,
                    (payload.title if payload else ""))
        return {"ok": True, field: value}

    @router.post("/admin/tv/live/start")
    async def live_start(payload: SignalIn, user: dict = Depends(need("tv_admin"))):
        return await set_signal("live", True, payload, user)

    @router.post("/admin/tv/live/stop")
    async def live_stop(user: dict = Depends(need("tv_admin"))):
        return await set_signal("live", False, None, user)

    @router.post("/admin/tv/breaking/start")
    async def breaking_start(payload: SignalIn, user: dict = Depends(need("tv_admin"))):
        return await set_signal("breaking", True, payload, user)

    @router.post("/admin/tv/breaking/stop")
    async def breaking_stop(user: dict = Depends(need("tv_admin"))):
        return await set_signal("breaking", False, None, user)

    # -------- technical settings (admin only) --------
    def mask(key: str) -> str:
        return ("•" * 8 + key[-4:]) if key else ""

    @router.get("/admin/tv/settings")
    async def read_settings(user: dict = Depends(need("tv_admin"))):
        s = await get_settings()
        out = {k: v for k, v in s.items() if k != "playout_token_hash"}
        return {**out, "stream_key": mask(s.get("stream_key", "")), "has_stream_key": bool(s.get("stream_key"))}

    @router.post("/admin/tv/settings/reveal-key")
    async def reveal_key(user: dict = Depends(need("tv_admin"))):
        s = await get_settings()
        await audit(user, "ver clave de emisión", "settings")
        return {"stream_key": s.get("stream_key", "")}

    @router.put("/admin/tv/settings")
    async def update_settings(payload: SettingsIn, user: dict = Depends(need("tv_admin"))):
        await get_settings()
        data = payload.model_dump()
        if data["stream_key"] is None or data["stream_key"].startswith("••"):
            data.pop("stream_key")
        await db.tv_settings.update_one({"key": "channel"}, {"$set": data})
        await audit(user, "modificar configuración técnica", "settings")
        return await read_settings(user)

    # -------- public: channel state --------
    async def playout_online(s=None):
        """Último latido del servidor de emisión si está activo y reportó hace menos de 60 s."""
        s = s or await get_settings()
        if not s.get("playout_enabled"):
            return None
        hb = await db.tv_playout.find_one({"key": "heartbeat"}, {"_id": 0})
        if not hb or not hb.get("output_ok"):
            return None
        if (now_utc() - datetime.fromisoformat(hb["at"])).total_seconds() > 60:
            return None
        return hb

    async def playout_auth(request: Request):
        token = request.headers.get("X-Playout-Token", "")
        s = await get_settings()
        expected = s.get("playout_token_hash", "")
        if not token or not expected or not hmac.compare_digest(hashlib.sha256(token.encode()).hexdigest(), expected):
            raise HTTPException(status_code=401, detail="Token de emisión inválido")
        return s

    async def approved_map(coll):
        items = await db[coll].find({"status": "approved"}, {"_id": 0}).to_list(5000)
        return {i["id"]: i for i in items}

    def video_public(v):
        keys = ["id", "title", "description", "program_id", "genre", "source_type", "url", "duration_sec",
                "thumbnail", "origin", "language", "subtitles_url", "created_at"]
        return {k: v.get(k) for k in keys}

    def signal_public(sig):
        return {k: sig.get(k) for k in ("source_type", "url", "title", "message", "origin", "started_at")}

    async def compute_now(playout: bool = False, exclude=()):
        """Estado del canal. playout=True: vista del servidor de emisión (solo archivos propios)."""
        now = now_utc().astimezone(TZ)
        s = await get_settings()
        programs = await approved_map("tv_programs")
        videos = await approved_map("tv_videos")
        if playout:
            videos = {k: v for k, v in videos.items() if v.get("source_type") == "file" and k not in exclude}
        online = await playout_online(s)
        slots = list((await approved_map("tv_slots")).values())

        def slot_view(slot, st, en):
            p = programs.get(slot.get("program_id"), {})
            return {"slot_id": slot["id"], "title": slot.get("title") or p.get("name") or "Programa NEXODUM",
                    "program": {k: p.get(k) for k in ("id", "name", "genre", "host", "image", "description")} if p else None,
                    "kind": slot["kind"], "starts_at": iso(st), "ends_at": iso(en)}

        occ = []
        for sl in slots:
            if sl["kind"] == "vod" and sl.get("video_id") not in videos:
                continue
            for st, en in slot_occurrences(sl, now - timedelta(days=1), now + timedelta(days=8)):
                occ.append((st, en, sl))
        occ.sort(key=lambda x: x[0])
        current = next(((st, en, sl) for st, en, sl in occ if st <= now < en), None)
        upcoming = [slot_view(sl, st, en) for st, en, sl in occ if st > now][:6]
        nxt = upcoming[0] if upcoming else None
        base = {"server_now": iso(now), "timezone": "America/Argentina/Buenos_Aires", "next": nxt, "upcoming": upcoming,
                "live_active": bool(s.get("live", {}).get("active"))}

        web_override = any(s.get(f, {}).get("active") and s[f].get("source_type") in ("youtube", "hls") for f in ("breaking", "live"))
        base["breaking_active"] = bool(s.get("breaking", {}).get("active"))
        if not playout and online and s.get("youtube_channel_id") and not web_override:
            hb = online
            mode = hb.get("mode", "recorded")
            labels = {"live": "EN DIRECTO", "breaking": "ÚLTIMO MOMENTO · EN DIRECTO", "recorded": "PROGRAMACIÓN GRABADA", "slate": "NEXODUM TV"}
            sig = {"source_type": "youtube", "url": f"https://www.youtube.com/embed/live_stream?channel={s['youtube_channel_id']}",
                   "title": hb.get("title") or "NEXODUM TV", "origin": hb.get("origin", ""), "started_at": hb.get("since"),
                   "message": s.get("breaking", {}).get("message", "") if mode == "breaking" else ""}
            state = mode if mode in ("live", "breaking") else ("recorded" if mode == "recorded" else "off_air")
            return {**base, "state": state, "label": labels.get(mode, "NEXODUM TV"), "signal": sig, "channel": True,
                    "ends_at": None, "offset_sec": 0}

        def usable(sig):
            if not sig.get("active"):
                return False
            if sig.get("source_type") == "playout":
                return playout
            return not playout or sig.get("source_type") == "hls"

        for field, state, label in (("breaking", "breaking", "ÚLTIMO MOMENTO · EN DIRECTO"), ("live", "live", "EN DIRECTO")):
            sig = s.get(field, {})
            if usable(sig):
                return {**base, "state": state, "label": label, "signal": signal_public(sig), "ends_at": None, "offset_sec": 0}
        if current:
            st, en, sl = current
            view = slot_view(sl, st, en)
            if sl["kind"] == "live":
                src_type = sl.get("live_source_type", "youtube")
                if src_type == "playout" and playout:
                    sig = {"source_type": "playout", "url": "", "title": view["title"], "origin": sl.get("origin", ""), "started_at": iso(st)}
                    return {**base, "state": "live", "label": "EN DIRECTO", "signal": sig, "slot": view,
                            "ends_at": iso(en), "offset_sec": 0}
                if src_type != "playout" and sl.get("live_url") and (not playout or src_type == "hls"):
                    sig = {"source_type": sl.get("live_source_type", "youtube"), "url": sl["live_url"],
                           "title": view["title"], "origin": sl.get("origin", ""), "started_at": iso(st)}
                    return {**base, "state": "live", "label": "EN DIRECTO", "signal": sig, "slot": view,
                            "ends_at": iso(en), "offset_sec": 0}
            else:
                v = videos[sl["video_id"]]
                offset = int((now - st).total_seconds())
                if not v.get("duration_sec") or offset < v["duration_sec"]:
                    end = min(en, st + timedelta(seconds=v["duration_sec"])) if v.get("duration_sec") else en
                    return {**base, "state": "recorded", "label": "PROGRAMACIÓN GRABADA", "video": video_public(v),
                            "slot": view, "offset_sec": offset, "ends_at": iso(end)}
        # Continuidad automática sincronizada para todos los espectadores
        playlist = sorted([v for v in videos.values() if v.get("in_continuity") and v.get("duration_sec", 0) > 0],
                          key=lambda v: (v.get("continuity_order", 0), v.get("created_at", "")))
        if playlist:
            total = sum(v["duration_sec"] for v in playlist)
            pos = int((now - CONTINUITY_ANCHOR).total_seconds()) % total
            for v in playlist:
                if pos < v["duration_sec"]:
                    end = now + timedelta(seconds=v["duration_sec"] - pos)
                    if current and current[2]["kind"] == "live":
                        end = min(end, current[1])
                    if nxt:
                        end = min(end, datetime.fromisoformat(nxt["starts_at"]).astimezone(TZ))
                    return {**base, "state": "recorded", "label": "PROGRAMACIÓN GRABADA", "continuity": True,
                            "video": video_public(v), "offset_sec": pos, "ends_at": iso(end)}
                pos -= v["duration_sec"]
        return {**base, "state": "off_air", "label": "FUERA DEL AIRE", "offset_sec": 0,
                "ends_at": nxt["starts_at"] if nxt else None}

    @router.get("/tv/now")
    async def tv_now():
        return await compute_now()

    # -------- servidor de emisión 24/7 (playout) --------
    @router.get("/tv/playout/plan")
    async def playout_plan(exclude: str = "", s: dict = Depends(playout_auth)):
        excl = {x for x in exclude.split(",") if x}
        now_state = await compute_now(playout=True, exclude=excl)
        videos = await db.tv_videos.find({"status": "approved", "source_type": "file"}, {"_id": 0}).to_list(2000)
        continuity = sorted([v for v in videos if v.get("in_continuity") and v.get("duration_sec", 0) > 0],
                            key=lambda v: (v.get("continuity_order", 0), v.get("created_at", "")))
        slots = await db.tv_slots.find({"status": "approved", "kind": "vod"}, {"_id": 0}).to_list(2000)
        now = now_utc().astimezone(TZ)
        soon = {sl["video_id"] for sl in slots if any(True for _ in slot_occurrences(sl, now, now + timedelta(hours=12)))}
        by_id = {v["id"]: v for v in videos}
        prefetch = [video_public(by_id[i]) for i in soon if i in by_id] + [video_public(v) for v in continuity]
        return {
            "now": now_state,
            "continuity": [video_public(v) for v in continuity if v["id"] not in excl],
            "continuity_anchor": iso(CONTINUITY_ANCHOR),
            "prefetch": list({v["id"]: v for v in prefetch}.values()),
            "output": {"rtmp_url": s.get("rtmp_server", ""), "stream_key": s.get("stream_key", "")},
            "enabled": bool(s.get("playout_enabled")),
        }

    @router.post("/tv/playout/heartbeat")
    async def playout_heartbeat(body: HeartbeatIn, s: dict = Depends(playout_auth)):
        hb = body.model_dump()
        hb.update({"key": "heartbeat", "at": iso(now_utc())})
        prev = await db.tv_playout.find_one({"key": "heartbeat"}, {"_id": 0})
        await db.tv_playout.update_one({"key": "heartbeat"}, {"$set": hb}, upsert=True)
        if not prev or prev.get("mode") != hb["mode"] or prev.get("video_id") != hb["video_id"]:
            await db.tv_playout_log.insert_one({**{k: hb[k] for k in ("at", "mode", "title", "video_id", "last_error")},
                                                "created": now_utc()})
        return {"ok": True}

    @router.post("/admin/tv/playout/token")
    async def playout_new_token(user: dict = Depends(need("tv_admin"))):
        token = secrets.token_urlsafe(32)
        await get_settings()
        await db.tv_settings.update_one({"key": "channel"}, {"$set": {
            "playout_token_hash": hashlib.sha256(token.encode()).hexdigest(), "playout_token_at": iso(now_utc())}})
        await audit(user, "generar token del servidor de emisión", "settings")
        return {"token": token}

    @router.post("/admin/tv/playout/kit")
    async def playout_kit(request: Request, user: dict = Depends(need("tv_admin"))):
        """Paquete listo para instalar en la computadora de emisión (incluye un token nuevo)."""
        root = Path(__file__).resolve().parent.parent / "playout"
        if not (root / "engine.py").exists():
            raise HTTPException(status_code=404, detail="Los archivos del servidor de emisión no están disponibles en este entorno")
        token = secrets.token_urlsafe(32)
        await get_settings()
        await db.tv_settings.update_one({"key": "channel"}, {"$set": {
            "playout_token_hash": hashlib.sha256(token.encode()).hexdigest(), "playout_token_at": iso(now_utc())}})
        proto = request.headers.get("x-forwarded-proto", "https").split(",")[0].strip()
        host = request.headers.get("x-forwarded-host") or request.headers.get("host")
        env = (f"NEXODUM_API={proto}://{host}/api\nPLAYOUT_TOKEN={token}\nOUTPUT_URL=\nOBS_PASSWORD=\n"
               "VIDEO_BITRATE=3000k\nX264_PRESET=veryfast\nCACHE_MAX_GB=15\n")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for name in ("engine.py", "Dockerfile", "mediamtx.yml.template"):
                z.write(root / name, f"NEXODUM-TV/{name}")
            for f in (root / "desktop").iterdir():
                data = f.read_bytes()
                if f.suffix in (".bat", ".ps1", ".txt"):
                    data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
                z.writestr(f"NEXODUM-TV/{f.name}", data)
            z.writestr("NEXODUM-TV/.env", env)
        await audit(user, "descargar kit del servidor de emisión (token renovado)", "settings")
        return Response(buf.getvalue(), media_type="application/zip",
                        headers={"Content-Disposition": 'attachment; filename="NEXODUM-TV-emision.zip"'})

    @router.get("/admin/tv/playout/status")
    async def playout_status(user: dict = Depends(need("tv_manage"))):
        s = await get_settings()
        hb = await db.tv_playout.find_one({"key": "heartbeat"}, {"_id": 0})
        online = await playout_online(s)
        log = await db.tv_playout_log.find({}, {"_id": 0, "created": 0}).sort("at", -1).to_list(30)
        return {"enabled": bool(s.get("playout_enabled")), "online": bool(online), "heartbeat": hb, "log": log,
                "has_token": bool(s.get("playout_token_hash")), "token_at": s.get("playout_token_at")}

    @router.get("/tv/schedule")
    async def tv_schedule():
        programs = await approved_map("tv_programs")
        slots = await db.tv_slots.find({"status": "approved"}, {"_id": 0}).to_list(2000)
        now = now_utc().astimezone(TZ)
        monday = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        out = []
        for sl in slots:
            p = programs.get(sl.get("program_id"), {})
            for st, en in slot_occurrences(sl, monday, monday + timedelta(days=7)):
                out.append({"slot_id": sl["id"], "title": sl.get("title") or p.get("name") or "Programa NEXODUM",
                            "genre": p.get("genre", ""), "host": p.get("host", ""), "kind": sl["kind"],
                            "origin": sl.get("origin", ""), "weekday": st.weekday(), "start": st.strftime("%H:%M"),
                            "end": en.strftime("%H:%M"), "starts_at": iso(st), "ends_at": iso(en)})
        out.sort(key=lambda x: x["starts_at"])
        return {"week_start": iso(monday), "server_now": iso(now), "items": out}

    @router.get("/tv/videos")
    async def tv_videos(genre: Optional[str] = None, program_id: Optional[str] = None, limit: int = 60):
        q = {"status": "approved", "in_library": True}
        if genre:
            q["genre"] = genre
        if program_id:
            q["program_id"] = program_id
        items = await db.tv_videos.find(q, {"_id": 0}).sort("created_at", -1).limit(limit).to_list(limit)
        return {"items": [video_public(v) for v in items]}

    @router.get("/tv/programs")
    async def tv_programs():
        items = await db.tv_programs.find({"status": "approved"}, {"_id": 0}).sort("name", 1).to_list(500)
        keys = ("id", "name", "description", "genre", "host", "image", "language")
        return {"items": [{k: p.get(k) for k in keys} for p in items]}

    # -------- chunked video upload + range streaming --------
    @router.post("/admin/tv/upload/init")
    async def upload_init(body: dict, user: dict = Depends(need_any("tv_prepare", "upload"))):
        name = str(body.get("filename", ""))
        size = int(body.get("size", 0))
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if ext not in VIDEO_MIME:
            raise HTTPException(status_code=400, detail="Formato no permitido. Usá MP4 o WEBM.")
        if size <= 0 or size > MAX_VIDEO_BYTES:
            raise HTTPException(status_code=400, detail="El video supera el máximo de 300 MB.")
        upload_id = str(uuid.uuid4())
        await db.tv_uploads.insert_one({"id": upload_id, "user_id": user["id"], "filename": name, "ext": ext,
                                        "size": size, "received": 0, "next_index": 0, "created_at": iso(now_utc())})
        return {"upload_id": upload_id}

    @router.post("/admin/tv/upload/chunk")
    async def upload_chunk(upload_id: str = Form(...), index: int = Form(...), file: UploadFile = File(...),
                           user: dict = Depends(need_any("tv_prepare", "upload"))):
        up = await db.tv_uploads.find_one({"id": upload_id, "user_id": user["id"]})
        if not up:
            raise HTTPException(status_code=404, detail="Subida no encontrada")
        if index != up["next_index"]:
            return {"ok": True, "next_index": up["next_index"]}
        data = await file.read()
        if up["received"] + len(data) > up["size"]:
            raise HTTPException(status_code=400, detail="El archivo excede el tamaño declarado")
        await db.tv_upload_chunks.insert_one({"upload_id": upload_id, "index": index, "data": data})
        await db.tv_uploads.update_one({"id": upload_id}, {"$inc": {"received": len(data), "next_index": 1}})
        return {"ok": True, "next_index": index + 1}

    @router.post("/admin/tv/upload/complete")
    async def upload_complete(body: dict, user: dict = Depends(need_any("tv_prepare", "upload"))):
        upload_id = str(body.get("upload_id", ""))
        up = await db.tv_uploads.find_one({"id": upload_id, "user_id": user["id"]})
        if not up:
            raise HTTPException(status_code=404, detail="Subida no encontrada")
        if up["received"] != up["size"]:
            raise HTTPException(status_code=400, detail="La subida está incompleta")
        path = f"nexodum/tv/{user['id']}/{uuid.uuid4()}.{up['ext']}"
        ctype = VIDEO_MIME[up["ext"]]
        try:
            chunks = await db.tv_upload_chunks.find({"upload_id": upload_id}).sort("index", 1).to_list(1000)
            data = b"".join(c["data"] for c in chunks)
            result = await asyncio.to_thread(put_object, path, data, ctype)
        except Exception as e:
            logger.error("TV upload failed: %s", e)
            raise HTTPException(status_code=502, detail="No se pudo guardar el video. Intentá nuevamente.")
        await db.tv_upload_chunks.delete_many({"upload_id": upload_id})
        await db.files.insert_one({"id": str(uuid.uuid4()), "storage_path": result["path"], "original_filename": up["filename"],
                                   "content_type": ctype, "size": up["size"], "is_deleted": False, "kind": "tv_video",
                                   "uploaded_by": user["id"], "created_at": iso(now_utc())})
        await db.tv_uploads.delete_one({"id": upload_id})
        await audit(user, "subir video", "file", result["path"], up["filename"])
        return {"url": f"/api/tv/media/{result['path']}", "path": result["path"]}

    @router.get("/tv/media/{path:path}")
    async def tv_media(path: str, request: Request):
        record = await db.files.find_one({"storage_path": path, "is_deleted": False, "kind": "tv_video"})
        if not record:
            raise HTTPException(status_code=404, detail="Video no encontrado")
        cache = CACHE_DIR / path.replace("/", "__")
        if not cache.exists():
            try:
                data, _ = await asyncio.to_thread(get_object, path)
            except Exception:
                raise HTTPException(status_code=404, detail="Video no encontrado")
            cache.write_bytes(data)
        size = cache.stat().st_size
        ctype = record.get("content_type", "video/mp4")
        rng = request.headers.get("range")
        start, end = 0, size - 1
        status = 200
        if rng:
            m = re.match(r"bytes=(\d*)-(\d*)", rng)
            if m:
                if m.group(1):
                    start = int(m.group(1))
                    end = int(m.group(2)) if m.group(2) else size - 1
                elif m.group(2):
                    start = max(0, size - int(m.group(2)))
                end = min(end, size - 1)
                if start > end:
                    return Response(status_code=416, headers={"Content-Range": f"bytes */{size}"})
                status = 206

        def iterator():
            with open(cache, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(1024 * 1024, left))
                    if not chunk:
                        break
                    left -= len(chunk)
                    yield chunk

        headers = {"Accept-Ranges": "bytes", "Content-Length": str(end - start + 1), "Cache-Control": "public, max-age=86400"}
        if status == 206:
            headers["Content-Range"] = f"bytes {start}-{end}/{size}"
        return StreamingResponse(iterator(), status_code=status, media_type=ctype, headers=headers)

    return router


async def seed_tv(db):
    """Crea programas base (demo) solo si no existe ninguno."""
    if await db.tv_programs.count_documents({}) > 0:
        return
    now = iso(now_utc())
    base = [
        ("NEXODUM Noticias — Edición Central", "noticiero", "El resumen informativo del día: Argentina y el mundo."),
        ("Voces de la Región", "local", "Coberturas locales de Zárate, Lima y Campana."),
        ("Conversaciones NEXODUM", "entrevista", "Entrevistas en profundidad con protagonistas de la actualidad."),
        ("NEXODUM Investiga", "informe", "Informes especiales y periodismo de investigación."),
        ("Culturas", "cultural", "Arte, música, identidades y patrimonio."),
        ("Mundo Conectado", "internacional", "Noticias internacionales con contexto y fuentes verificadas."),
    ]
    docs = [{"id": str(uuid.uuid4()), "name": n, "genre": g, "description": d, "host": "", "image": "", "language": "es",
             "assigned_to": [], "status": "approved", "created_by": "system", "created_by_name": "Sistema",
             "approved_by": "Sistema", "review_note": "", "is_demo": True, "created_at": now, "updated_at": now}
            for n, g, d in base]
    await db.tv_programs.insert_many(docs)
