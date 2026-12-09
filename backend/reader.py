"""Lectores: vista previa social, redes oficiales, lo más leído y revisión de imágenes."""
import asyncio
import html
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import requests
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict

from site_extras import safe_public_url

SOCIAL_KEYS = ("youtube", "instagram", "facebook", "tiktok", "x")
SOCIAL_HOSTS = {"youtube": ("youtube.com", "youtu.be"), "instagram": ("instagram.com",), "facebook": ("facebook.com", "fb.com"),
                "tiktok": ("tiktok.com",), "x": ("x.com", "twitter.com")}
DEFAULT_SOCIALS = {"youtube": "https://www.youtube.com/@NexodumNoticias", "instagram": "https://www.instagram.com/nexodumnoticias/",
                   "facebook": "https://www.facebook.com/profile.php?id=61594591084284"}
BOT_RE = re.compile(r"bot|crawl|spider|facebookexternalhit|whatsapp|telegram|slack|preview", re.I)
UA = "NEXODUMNoticias/1.0 (https://nexodumnoticias.com; nexodumnoticias@gmail.com)"


class SocialsIn(BaseModel):
    model_config = ConfigDict(extra="ignore")
    youtube: str = ""
    instagram: str = ""
    facebook: str = ""
    tiktok: str = ""
    x: str = ""


def check_url(url: str, base: str) -> dict:
    full = base + url if url.startswith("/") else url
    if not full.startswith("http"):
        return {"ok": False, "detail": "Enlace no válido"}
    m = re.search(r"(?:youtube\.com/(?:watch\?v=|embed/|shorts/|live/)|youtu\.be/)([\w-]{11})", full)
    try:
        if m:
            r = requests.get("https://www.youtube.com/oembed?format=json&url=" + quote(f"https://www.youtube.com/watch?v={m.group(1)}"), timeout=15)
            msg = {401: "El propietario no permite insertarlo", 403: "Video privado o restringido", 404: "Video eliminado o inexistente"}
            return {"ok": r.status_code == 200, "detail": msg.get(r.status_code, f"YouTube respondió {r.status_code}")}
        r = None
        for _ in range(4):
            safe_public_url(full)
            r = requests.get(full, headers={"User-Agent": UA, "Range": "bytes=0-1023"}, timeout=20, stream=True, allow_redirects=False)
            if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("location"):
                full = requests.compat.urljoin(full, r.headers["location"])
                r.close()
                continue
            break
        ct = r.headers.get("content-type", "")
        r.close()
        if r.status_code == 429:
            return {"ok": True, "detail": "Servida por el optimizador"}
        if r.status_code not in (200, 206):
            return {"ok": False, "detail": {404: "El archivo ya no existe (404)", 403: "El sitio de origen bloquea el acceso (403)", 410: "Archivo retirado (410)"}.get(r.status_code, f"Error {r.status_code}")}
        if "text/html" in ct:
            return {"ok": False, "detail": "El enlace lleva a una página web, no a una imagen"}
        return {"ok": True, "detail": ""}
    except requests.RequestException as e:
        return {"ok": False, "detail": f"No responde ({type(e).__name__})"}
    except HTTPException:
        return {"ok": False, "detail": "Dirección no permitida (interna o inexistente)"}


def build_reader_router(db, get_current_user, ROLE_PERMISSIONS, logger):
    router = APIRouter(prefix="/api")
    scan = {"running": False}

    def need(perm):
        async def dep(user: dict = Depends(get_current_user)):
            if perm not in ROLE_PERMISSIONS.get(user["role"], set()):
                raise HTTPException(status_code=403, detail="No tenés permiso para esta acción")
            return user
        return dep

    def site_base(request: Request) -> str:
        host = request.headers.get("x-forwarded-host") or request.headers.get("host") or "nexodumnoticias.com"
        return f"https://{host.split(',')[0].strip()}"

    # ---------- Redes oficiales ----------
    async def get_socials() -> dict:
        s = await db.site_settings.find_one({"key": "socials"}, {"_id": 0})
        return {**{k: "" for k in SOCIAL_KEYS}, **DEFAULT_SOCIALS, **((s or {}).get("values") or {})}

    @router.get("/site-settings")
    async def public_settings():
        return {"socials": await get_socials()}

    @router.put("/admin/site-settings/socials")
    async def save_socials(payload: SocialsIn, user: dict = Depends(need("manage_sections"))):
        vals = {}
        for k, v in payload.model_dump().items():
            v = v.strip()
            if v:
                if not v.startswith("https://") or not any(h in v.split("/")[2] for h in SOCIAL_HOSTS[k]):
                    raise HTTPException(status_code=400, detail=f"El enlace de {k} debe ser una dirección https de {SOCIAL_HOSTS[k][0]}")
            vals[k] = v
        await db.site_settings.update_one({"key": "socials"}, {"$set": {"key": "socials", "values": vals}}, upsert=True)
        return {"socials": await get_socials()}

    # ---------- Vista previa social (Facebook, WhatsApp, X, LinkedIn) ----------
    @router.get("/share/{category}/{slug}", response_class=HTMLResponse)
    async def share_page(category: str, slug: str, request: Request):
        base = site_base(request)
        a = await db.articles.find_one({"slug": slug, "status": "published"}, {"_id": 0, "content": 0})
        target = f"{base}/{category}/{slug}" if a is None else f"{base}/{a['category']}/{a['slug']}"
        share_url = f"{base}/api/share/{category}/{slug}"
        if not a:
            return HTMLResponse(f'<!doctype html><meta http-equiv="refresh" content="0;url={html.escape(base)}/">', status_code=404)
        img = a.get("image") or ""
        if img.startswith("/api/"):
            img = base + img
        elif img.startswith("http"):
            img = f"{base}/api/img?u={quote(img, safe='')}&w=1280&f=jpg"
        e = html.escape
        title, desc = e(a.get("title", "")), e(a.get("subtitle") or a.get("excerpt") or "NEXODUM Noticias · Historias que nos conectan")
        tags = [
            f"<title>{title} · NEXODUM Noticias</title>", '<meta name="robots" content="noindex, follow">',
            '<meta property="og:type" content="article">', '<meta property="og:site_name" content="NEXODUM Noticias">',
            '<meta property="og:locale" content="es_AR">', f'<meta property="og:title" content="{title}">',
            f'<meta property="og:description" content="{desc}">', f'<meta property="og:url" content="{e(share_url)}">',
            f'<meta name="description" content="{desc}">', f'<meta name="twitter:card" content="{"summary_large_image" if img else "summary"}">',
            f'<meta name="twitter:title" content="{title}">', f'<meta name="twitter:description" content="{desc}">',
            f'<meta property="article:published_time" content="{e(a.get("published_at") or a.get("date") or "")}">',
        ]
        if img:
            tags += [f'<meta property="og:image" content="{e(img)}">', '<meta property="og:image:width" content="1280">',
                     f'<meta property="og:image:alt" content="{e(a.get("image_alt") or a.get("title", ""))}">', f'<meta name="twitter:image" content="{e(img)}">']
        is_bot = bool(BOT_RE.search(request.headers.get("user-agent", "")))
        redirect = "" if is_bot else f'<meta http-equiv="refresh" content="0;url={e(target)}"><script>location.replace({target!r})</script>'
        body = f'<!doctype html><html lang="es"><head><meta charset="utf-8">{"".join(tags)}{redirect}</head><body><a href="{e(target)}">{title}</a></body></html>'
        return HTMLResponse(body, headers={"Cache-Control": "public, max-age=600"})

    # ---------- Lo más leído ----------
    @router.post("/articles/{slug}/view")
    async def count_view(slug: str, request: Request):
        if BOT_RE.search(request.headers.get("user-agent", "")):
            return {"ok": True}
        a = await db.articles.find_one({"slug": slug, "status": "published"}, {"_id": 0, "id": 1})
        if not a:
            raise HTTPException(status_code=404, detail="Nota no encontrada")
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        await db.article_views.update_one({"article_id": a["id"], "day": day}, {"$inc": {"n": 1}}, upsert=True)
        return {"ok": True}

    @router.get("/most-read")
    async def most_read(days: int = 7, limit: int = 5):
        days, limit = max(1, min(days, 30)), max(1, min(limit, 10))
        since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
        rows = await db.article_views.aggregate([
            {"$match": {"day": {"$gte": since}}}, {"$group": {"_id": "$article_id", "views": {"$sum": "$n"}}},
            {"$sort": {"views": -1}}, {"$limit": limit * 3}]).to_list(limit * 3)
        ids = [r["_id"] for r in rows]
        arts = {a["id"]: a for a in await db.articles.find({"id": {"$in": ids}, "status": "published"},
                                                            {"_id": 0, "content": 0}).to_list(len(ids) or 1)}
        items = [{**arts[r["_id"]], "views": r["views"]} for r in rows if r["_id"] in arts][:limit]
        return {"days": days, "items": items}

    # ---------- Revisión de imágenes y videos ----------
    async def run_scan(base: str):
        scan.update({"running": True, "done": 0, "total": 0, "started_at": datetime.now(timezone.utc).isoformat()})
        try:
            arts = await db.articles.find({"status": "published"}, {"_id": 0, "id": 1, "slug": 1, "title": 1, "category": 1, "image": 1,
                                                                   "video": 1, "content": 1, "gallery": 1, "author": 1}).to_list(5000)
            scan["total"] = len(arts)
            sem = asyncio.Semaphore(8)
            issues = []

            async def one(a):
                media = []
                if not a.get("image"):
                    issues.append({"article_id": a["id"], "slug": a["slug"], "title": a["title"], "category": a["category"],
                                   "kind": "Sin imagen destacada", "url": "", "detail": "La nota no tiene foto principal"})
                else:
                    media.append(("Imagen destacada", a["image"]))
                if a.get("video"):
                    media.append(("Video de la nota", a["video"]))
                for g in a.get("gallery") or []:
                    if isinstance(g, dict) and g.get("url"):
                        media.append(("Galería", g["url"]))
                for b in a.get("content") or []:
                    if isinstance(b, dict) and b.get("url") and b.get("type") in ("image", "video", "embed"):
                        media.append((f"Bloque {b['type']}", b["url"]))
                for kind, url in media:
                    async with sem:
                        res = await asyncio.to_thread(check_url, url, base)
                    if not res["ok"]:
                        issues.append({"article_id": a["id"], "slug": a["slug"], "title": a["title"], "category": a["category"],
                                       "kind": kind, "url": url, "detail": res["detail"]})
                scan["done"] += 1

            await asyncio.gather(*(one(a) for a in arts))
            await db.media_review.update_one({"key": "last"}, {"$set": {"key": "last", "issues": issues, "checked": len(arts),
                                                                         "finished_at": datetime.now(timezone.utc).isoformat()}}, upsert=True)
        except Exception as e:  # noqa: BLE001
            logger.exception("media review failed: %s", e)
        finally:
            scan["running"] = False

    @router.post("/admin/media-review/run")
    async def start_scan(request: Request, user: dict = Depends(need("review"))):
        if not scan["running"]:
            asyncio.create_task(run_scan(site_base(request)))
        return {"running": True}

    @router.get("/admin/media-review")
    async def get_scan(user: dict = Depends(need("review"))):
        last = await db.media_review.find_one({"key": "last"}, {"_id": 0}) or {}
        return {"running": scan["running"], "done": scan.get("done", 0), "total": scan.get("total", 0), **last}

    async def startup():
        await db.article_views.create_index([("article_id", 1), ("day", 1)], unique=True)
        await db.article_views.create_index("day")

    return router, startup
