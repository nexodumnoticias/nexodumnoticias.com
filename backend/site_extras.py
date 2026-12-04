"""Portada renovada: proxy de imágenes, sitemaps, publicidad y consultas comerciales."""
import asyncio
import hashlib
import io
import ipaddress
import re
import socket
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional
from xml.sax.saxutils import escape as xml_escape

import requests
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse, Response
from PIL import Image, ImageOps
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from urllib.parse import urlparse

UA = "NEXODUMNoticias/1.0 (https://nexodumnoticias.com; nexodumnoticias@gmail.com)"
WIDTHS = (320, 480, 640, 960, 1280, 1600)
MAX_BYTES = 25 * 1024 * 1024
AD_SLOTS = {
    "leaderboard_top": "Leaderboard superior (970x90 · móvil 320x100)",
    "sidebar_top": "Robapáginas lateral (300x250 / 300x600)",
    "mid_billboard": "Billboard central (970x250 · móvil 320x100)",
    "in_feed": "Banner entre noticias (728x90 / 300x250)",
    "in_article": "Dentro de la nota (300x250)",
}
WIKI_RE = re.compile(r"^/wikipedia/(commons|[a-z]{2,3})/([0-9a-f])/([0-9a-f]{2})/([^/]+)$")


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def safe_public_url(u: str) -> str:
    p = urlparse(u)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise HTTPException(status_code=400, detail="URL no válida")
    try:
        infos = socket.getaddrinfo(p.hostname, None)
    except socket.gaierror:
        raise HTTPException(status_code=400, detail="Dominio inexistente")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global:
            raise HTTPException(status_code=400, detail="Dirección no permitida")
    return u


def wiki_thumb(u: str, w: int) -> Optional[str]:
    p = urlparse(u)
    if p.hostname != "upload.wikimedia.org":
        return None
    m = WIKI_RE.match(p.path)
    if not m:
        return None
    proj, a, ab, name = m.groups()
    if name.lower().endswith(".svg"):
        return f"https://upload.wikimedia.org/wikipedia/{proj}/thumb/{a}/{ab}/{name}/{w}px-{name}.png"
    return f"https://upload.wikimedia.org/wikipedia/{proj}/thumb/{a}/{ab}/{name}/{w}px-{name}"


def fetch_bytes(url: str) -> bytes:
    for _ in range(4):
        safe_public_url(url)
        r = requests.get(url, headers={"User-Agent": UA, "Accept": "image/*"}, timeout=25, stream=True, allow_redirects=False)
        if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("location"):
            url = requests.compat.urljoin(url, r.headers["location"])
            r.close()
            continue
        break
    else:
        raise ValueError("demasiadas redirecciones")
    if r.status_code != 200:
        raise ValueError(f"HTTP {r.status_code}")
    if not r.headers.get("content-type", "").startswith("image/"):
        raise ValueError("no es una imagen")
    data = b""
    for chunk in r.iter_content(65536):
        data += chunk
        if len(data) > MAX_BYTES:
            raise ValueError("imagen demasiado grande")
    return data


def to_webp(data: bytes, w: int, fmt: str = "webp") -> bytes:
    im = Image.open(io.BytesIO(data))
    im = ImageOps.exif_transpose(im)
    if im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGBA" if "A" in im.getbands() or im.mode == "P" else "RGB")
    if im.width > w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    out = io.BytesIO()
    if fmt == "jpg":
        im.convert("RGB").save(out, "JPEG", quality=82, optimize=True, progressive=True)
    else:
        im.save(out, "WEBP", quality=80, method=4)
    return out.getvalue()


class BannerIn(BaseModel):
    model_config = ConfigDict(extra="ignore")
    slot: str
    advertiser: str = Field(min_length=1, max_length=120)
    image: str = Field(min_length=1, max_length=1000)
    image_mobile: str = ""
    link: str = ""
    alt: str = ""
    starts_at: str = ""
    ends_at: str = ""
    active: bool = True
    weight: int = Field(default=1, ge=1, le=10)


class AdSettingsIn(BaseModel):
    model_config = ConfigDict(extra="ignore")
    adsense_enabled: bool = False
    adsense_client: str = ""
    adsense_slots: dict = Field(default_factory=dict)
    house_ads: bool = True


class AdvertiseIn(BaseModel):
    model_config = ConfigDict(extra="ignore")
    nombre: str = Field(min_length=2, max_length=120)
    empresa: str = Field(default="", max_length=160)
    email: EmailStr
    telefono: str = Field(default="", max_length=40)
    formato: str = Field(default="", max_length=120)
    mensaje: str = Field(min_length=5, max_length=4000)
    acepta_privacidad: bool = False


def build_site_router(db, get_current_user, ROLE_PERMISSIONS, put_object, get_object, logger, SITE_BASE, CATEGORIES):
    router = APIRouter(prefix="/api")
    locks: dict = {}
    mem: dict = {}

    def need(perm):
        async def dep(user: dict = Depends(get_current_user)):
            if perm not in ROLE_PERMISSIONS.get(user["role"], set()):
                raise HTTPException(status_code=403, detail="No tenés permiso para esta acción")
            return user
        return dep

    # ---------- Proxy de imágenes (optimiza y evita bloqueos por hotlink) ----------
    @router.get("/img")
    async def image_proxy(u: str, w: int = 960, f: str = "webp"):
        fmt = "jpg" if f == "jpg" else "webp"
        mime = "image/jpeg" if fmt == "jpg" else "image/webp"
        u = u.strip()
        w = min(WIDTHS, key=lambda x: abs(x - w))
        key = hashlib.sha256(u.encode()).hexdigest()[:40] + f"_{w}" + ("_jpg" if fmt == "jpg" else "")
        headers = {"Cache-Control": "public, max-age=2592000, immutable"}
        if key in mem:
            return Response(content=mem[key], media_type=mime, headers=headers)
        rec = await db.img_cache.find_one({"key": key})
        if rec and rec.get("status") == "ok":
            try:
                data, _ = await asyncio.to_thread(get_object, rec["path"])
                if len(mem) > 300:
                    mem.clear()
                mem[key] = data
                return Response(content=data, media_type=mime, headers=headers)
            except Exception as e:  # noqa: BLE001
                logger.warning("img cache read failed %s: %s", key, e)
        if rec and rec.get("status") == "fail" and rec.get("retry_at", "") > now_iso():
            return RedirectResponse(u, status_code=302)
        safe_public_url(u)
        lock = locks.setdefault(key, asyncio.Lock())
        async with lock:
            if key in mem:
                return Response(content=mem[key], media_type=mime, headers=headers)
            try:
                raw = None
                thumb = wiki_thumb(u, 1280 if w > 960 else 960)
                for src in ([thumb] if thumb else []) + [u]:
                    try:
                        raw = await asyncio.to_thread(fetch_bytes, src)
                        break
                    except Exception as e:  # noqa: BLE001
                        err = str(e)
                if raw is None:
                    raise ValueError(err)
                data = await asyncio.to_thread(to_webp, raw, w, fmt)
                path = f"nexodum/imgcache/{key}.{fmt}"
                await asyncio.to_thread(put_object, path, data, mime)
                await db.img_cache.update_one({"key": key}, {"$set": {"key": key, "url": u, "w": w, "path": path, "status": "ok",
                                                                       "size": len(data), "updated_at": now_iso()}}, upsert=True)
                mem[key] = data
                return Response(content=data, media_type=mime, headers=headers)
            except Exception as e:  # noqa: BLE001
                retry = (datetime.now(timezone.utc) + timedelta(hours=6)).isoformat()
                await db.img_cache.update_one({"key": key}, {"$set": {"key": key, "url": u, "w": w, "status": "fail", "error": str(e)[:200],
                                                                       "retry_at": retry, "updated_at": now_iso()}}, upsert=True)
                logger.info("img proxy fail %s: %s", u[:120], e)
                return RedirectResponse(u, status_code=302)
            finally:
                locks.pop(key, None)

    # ---------- Sitemaps ----------
    def art_url(a):
        return f"{SITE_BASE}/{a.get('category', '')}/{a.get('slug', '')}"

    @router.get("/sitemap.xml")
    async def sitemap():
        arts = await db.articles.find({"status": "published"}, {"_id": 0, "category": 1, "slug": 1, "updated_at": 1, "date": 1}) \
            .sort("date", -1).limit(5000).to_list(5000)
        rows = [f"<url><loc>{SITE_BASE}/</loc><changefreq>hourly</changefreq><priority>1.0</priority></url>"]
        for p in list(CATEGORIES) + ["en-vivo", "anuncia", "quienes-somos", "contacto"]:
            rows.append(f"<url><loc>{SITE_BASE}/{p}</loc><changefreq>daily</changefreq><priority>0.7</priority></url>")
        for a in arts:
            lm = (a.get("updated_at") or a.get("date") or "")[:10]
            rows.append(f"<url><loc>{xml_escape(art_url(a))}</loc>{f'<lastmod>{lm}</lastmod>' if lm else ''}</url>")
        xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(rows) + "\n</urlset>"
        return Response(content=xml, media_type="application/xml", headers={"Cache-Control": "public, max-age=900"})

    @router.get("/news-sitemap.xml")
    async def news_sitemap():
        since = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
        arts = await db.articles.find({"status": "published", "$or": [{"published_at": {"$gte": since}}, {"date": {"$gte": since}}]},
                                      {"_id": 0, "category": 1, "slug": 1, "title": 1, "published_at": 1, "date": 1}).sort("date", -1).limit(1000).to_list(1000)
        rows = []
        for a in arts:
            rows.append(f"<url><loc>{xml_escape(art_url(a))}</loc><news:news><news:publication><news:name>NEXODUM Noticias</news:name>"
                        f"<news:language>es</news:language></news:publication><news:publication_date>{a.get('published_at') or a.get('date')}</news:publication_date>"
                        f"<news:title>{xml_escape(a.get('title', ''))}</news:title></news:news></url>")
        xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
               'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n' + "\n".join(rows) + "\n</urlset>")
        return Response(content=xml, media_type="application/xml", headers={"Cache-Control": "public, max-age=600"})

    # ---------- Publicidad ----------
    async def ad_settings():
        s = await db.ad_settings.find_one({"key": "main"}, {"_id": 0})
        if not s:
            s = {"key": "main", **AdSettingsIn().model_dump()}
            await db.ad_settings.insert_one(dict(s))
            s.pop("_id", None)
        return s

    def clean_banner(b: BannerIn) -> dict:
        if b.slot not in AD_SLOTS:
            raise HTTPException(status_code=400, detail="Espacio publicitario inexistente")
        for f in ("image", "image_mobile", "link"):
            v = getattr(b, f)
            if v and not (v.startswith("https://") or v.startswith("http://") or v.startswith("/api/media/")):
                raise HTTPException(status_code=400, detail=f"El campo {f} debe ser una URL válida")
        return b.model_dump()

    @router.get("/ads")
    async def public_ads():
        s = await ad_settings()
        now = now_iso()
        banners = await db.ad_banners.find({"active": True}, {"_id": 0, "clicks": 0, "created_by": 0}).to_list(500)
        live = [b for b in banners if (not b.get("starts_at") or b["starts_at"] <= now) and (not b.get("ends_at") or b["ends_at"] >= now)]
        by_slot = {k: [b for b in live if b["slot"] == k] for k in AD_SLOTS}
        adsense = {"enabled": bool(s.get("adsense_enabled") and s.get("adsense_client")), "client": s.get("adsense_client", ""),
                   "slots": s.get("adsense_slots", {})} if s.get("adsense_enabled") else {"enabled": False}
        return {"slots": by_slot, "adsense": adsense, "house_ads": s.get("house_ads", True)}

    @router.get("/ads/click/{banner_id}")
    async def ad_click(banner_id: str):
        b = await db.ad_banners.find_one({"id": banner_id}, {"_id": 0, "link": 1})
        if not b or not b.get("link"):
            raise HTTPException(status_code=404, detail="Aviso no encontrado")
        await db.ad_banners.update_one({"id": banner_id}, {"$inc": {"clicks": 1}})
        return RedirectResponse(b["link"], status_code=302)

    @router.get("/admin/ads")
    async def admin_ads(user: dict = Depends(need("ads_manage"))):
        banners = await db.ad_banners.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
        return {"slots": AD_SLOTS, "banners": banners, "settings": await ad_settings()}

    @router.post("/admin/ads/banners")
    async def create_banner(payload: BannerIn, user: dict = Depends(need("ads_manage"))):
        doc = {**clean_banner(payload), "id": str(uuid.uuid4()), "clicks": 0, "created_at": now_iso(), "updated_at": now_iso(),
               "created_by": user.get("name") or user["email"]}
        await db.ad_banners.insert_one(dict(doc))
        doc.pop("_id", None)
        return doc

    @router.put("/admin/ads/banners/{banner_id}")
    async def update_banner(banner_id: str, payload: BannerIn, user: dict = Depends(need("ads_manage"))):
        res = await db.ad_banners.update_one({"id": banner_id}, {"$set": {**clean_banner(payload), "updated_at": now_iso()}})
        if not res.matched_count:
            raise HTTPException(status_code=404, detail="Aviso no encontrado")
        return await db.ad_banners.find_one({"id": banner_id}, {"_id": 0})

    @router.delete("/admin/ads/banners/{banner_id}")
    async def delete_banner(banner_id: str, user: dict = Depends(need("ads_manage"))):
        res = await db.ad_banners.delete_one({"id": banner_id})
        if not res.deleted_count:
            raise HTTPException(status_code=404, detail="Aviso no encontrado")
        return {"ok": True}

    @router.put("/admin/ads/settings")
    async def save_ad_settings(payload: AdSettingsIn, user: dict = Depends(need("ads_admin"))):
        data = payload.model_dump()
        client = data["adsense_client"].strip()
        if client and not re.fullmatch(r"ca-pub-\d{10,20}", client):
            raise HTTPException(status_code=400, detail="El ID de AdSense debe tener el formato ca-pub-XXXXXXXXXXXXXXXX")
        if data["adsense_enabled"] and not client:
            raise HTTPException(status_code=400, detail="Cargá el ID de AdSense antes de activarlo")
        data["adsense_client"] = client
        data["adsense_slots"] = {k: str(v).strip() for k, v in data["adsense_slots"].items() if k in AD_SLOTS and re.fullmatch(r"\d{0,20}", str(v).strip())}
        await db.ad_settings.update_one({"key": "main"}, {"$set": data}, upsert=True)
        return await ad_settings()

    @router.post("/advertise")
    async def advertise(payload: AdvertiseIn):
        if not payload.acepta_privacidad:
            raise HTTPException(status_code=400, detail="Debés aceptar la política de privacidad")
        doc = {"id": str(uuid.uuid4()), "nombre": payload.nombre, "apellido": "", "email": payload.email, "telefono": payload.telefono,
               "organizacion": payload.empresa, "asunto": f"Publicidad: {payload.formato or 'consulta comercial'}", "motivo": "publicidad",
               "mensaje": payload.mensaje, "acepta_privacidad": True, "created_at": now_iso(), "read": False}
        await db.contacts.insert_one(doc)
        return {"ok": True, "message": "Recibimos tu consulta. El equipo comercial de NEXODUM te va a contactar a la brevedad."}

    async def startup():
        await db.img_cache.create_index("key", unique=True)
        await db.ad_banners.create_index("id", unique=True)

    return router, startup
