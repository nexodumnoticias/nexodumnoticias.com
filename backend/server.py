from dotenv import load_dotenv
from pathlib import Path
import os

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

from fastapi import FastAPI, APIRouter, HTTPException, Request, Depends, Response, Query, UploadFile, File, Header
from fastapi.responses import PlainTextResponse
from xml.sax.saxutils import escape as xml_escape
from email.utils import format_datetime
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import logging
import requests
import asyncio
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import List, Optional, Any
import re
import uuid
import jwt
import bcrypt
from datetime import datetime, timezone, timedelta

from tv import build_tv_router, seed_tv
from youtube import build_youtube_router
from site_extras import build_site_router
from reader import build_reader_router
from seed_data import generate_articles, AUTHORS, OPINION_AUTHORS, slugify

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

JWT_SECRET = os.environ['JWT_SECRET']
JWT_ALGORITHM = "HS256"
ADMIN_EMAIL = os.environ.get('ADMIN_EMAIL', 'admin@nexodum.com')
ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD', 'Nexodum2026!')

# ---------------- Object storage ----------------
STORAGE_BASE = (os.environ.get("INTEGRATION_PROXY_URL") or "").strip() or "https://integrations.emergentagent.com"
STORAGE_URL = STORAGE_BASE.rstrip("/") + "/objstore/api/v1/storage"
EMERGENT_KEY = os.environ.get("EMERGENT_LLM_KEY")
APP_NAME = "nexodum"
_storage_key = None
MIME_TYPES = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "gif": "image/gif", "webp": "image/webp"}


def init_storage(force: bool = False):
    global _storage_key
    if _storage_key and not force:
        return _storage_key
    resp = requests.post(f"{STORAGE_URL}/init", json={"emergent_key": EMERGENT_KEY}, timeout=30)
    resp.raise_for_status()
    _storage_key = resp.json()["storage_key"]
    return _storage_key


def put_object(path: str, data: bytes, content_type: str) -> dict:
    key = init_storage()
    resp = requests.put(f"{STORAGE_URL}/objects/{path}",
                        headers={"X-Storage-Key": key, "Content-Type": content_type}, data=data, timeout=120)
    if resp.status_code == 404:
        key = init_storage(force=True)
        resp = requests.put(f"{STORAGE_URL}/objects/{path}",
                            headers={"X-Storage-Key": key, "Content-Type": content_type}, data=data, timeout=120)
    resp.raise_for_status()
    return resp.json()


def get_object(path: str):
    key = init_storage()
    resp = requests.get(f"{STORAGE_URL}/objects/{path}", headers={"X-Storage-Key": key}, timeout=60)
    if resp.status_code == 404:
        key = init_storage(force=True)
        resp = requests.get(f"{STORAGE_URL}/objects/{path}", headers={"X-Storage-Key": key}, timeout=60)
    resp.raise_for_status()
    return resp.content, resp.headers.get("Content-Type", "application/octet-stream")


# Role -> permissions architecture
ROLE_PERMISSIONS = {
    "admin": {"create", "edit", "review", "approve", "publish", "unpublish", "delete", "archive", "submit", "upload", "manage_users", "manage_sections", "read_contacts",
              "tv_admin", "tv_manage", "tv_prepare", "tv_view", "youtube_admin", "ads_manage", "ads_admin"},
    "editor": {"create", "edit", "review", "approve", "publish", "unpublish", "archive", "submit", "upload", "read_contacts",
               "tv_manage", "tv_prepare", "tv_view", "ads_manage"},
    "producer": {"create", "submit", "upload", "tv_prepare", "tv_view"},
    "journalist": {"create", "edit", "submit", "upload", "tv_view"},
    "contributor": {"create", "submit", "tv_view"},
}

ROLE_LABELS = {"admin": "Administrador", "editor": "Editor", "producer": "Productor audiovisual",
               "journalist": "Periodista/Redactor", "contributor": "Colaborador"}
ARTICLE_STATES = ["draft", "in_review", "approved", "published", "rejected", "archived"]

app = FastAPI(title="NEXODUM API")
api_router = APIRouter(prefix="/api")

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("nexodum")


# ---------------- Auth helpers ----------------
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def create_access_token(user_id: str, email: str, role: str) -> str:
    payload = {"sub": user_id, "email": email, "role": role,
               "exp": datetime.now(timezone.utc) + timedelta(hours=12), "type": "access"}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def public_user(u: dict) -> dict:
    return {"id": u.get("id"), "email": u.get("email"), "name": u.get("name"),
            "role": u.get("role"), "role_label": ROLE_LABELS.get(u.get("role", ""), u.get("role")),
            "active": u.get("active", True),
            "permissions": sorted(ROLE_PERMISSIONS.get(u.get("role", ""), set()))}


async def get_current_user(request: Request) -> dict:
    auth = request.headers.get("Authorization", "")
    token = auth[7:] if auth.startswith("Bearer ") else None
    # Anti-CSRF: la cookie solo se acepta en lecturas; las acciones exigen el header Bearer
    if not token and request.method in ("GET", "HEAD"):
        token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401, detail="No autenticado")
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Token inválido")
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password_hash": 0})
        if not user:
            raise HTTPException(status_code=401, detail="Usuario no encontrado")
        if user.get("active") is False:
            raise HTTPException(status_code=401, detail="Cuenta desactivada")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Sesión expirada")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token inválido")


def require_permission(perm: str):
    async def checker(user: dict = Depends(get_current_user)) -> dict:
        if perm not in ROLE_PERMISSIONS.get(user.get("role", ""), set()):
            raise HTTPException(status_code=403, detail="No tenés permisos para esta acción")
        return user
    return checker


yt_router, yt_on_published, yt_startup = build_youtube_router(db, get_current_user, ROLE_PERMISSIONS, get_object, logger)


# ---------------- Models ----------------
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ContentBlock(BaseModel):
    type: str
    text: str


class ArticleIn(BaseModel):
    model_config = ConfigDict(extra="ignore")
    title: str
    subtitle: str = ""
    excerpt: str = ""
    content: List[dict] = Field(default_factory=list)
    category: str
    subcategory: str = ""
    author: str = ""
    author_id: str = ""
    author_role: str = ""
    author_avatar: str = ""
    author_bio: str = ""
    image: str = ""
    image_caption: str = ""
    image_alt: str = ""
    image_credit: str = ""
    gallery: List[Any] = Field(default_factory=list)
    video: str = ""
    video_file: dict = Field(default_factory=dict)
    video_rights: bool = False
    video_rights_holder: str = ""
    video_credit: str = ""
    sources: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    featured: bool = False
    breaking: bool = False
    status: str = "draft"
    type: str = "noticia"
    is_demo: bool = False


class UserIn(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str
    email: EmailStr
    password: str = ""
    role: str = "journalist"
    active: bool = True


class ContactIn(BaseModel):
    model_config = ConfigDict(extra="ignore")
    nombre: str
    apellido: str = ""
    email: EmailStr
    telefono: str = ""
    organizacion: str = ""
    asunto: str
    motivo: str
    mensaje: str
    acepta_privacidad: bool = False


def compute_reading_time(content: List[dict]) -> int:
    words = sum(len(b.get("text", "").split()) for b in content)
    return max(2, round(words / 180) + 2)


async def clean_video_file(vf: dict, user: dict, existing: Optional[dict] = None) -> dict:
    """Video propio de la nota: solo archivos subidos al almacenamiento del sitio."""
    path = str((vf or {}).get("path") or "").strip()
    if not path:
        return {}
    prev = (existing or {}).get("video_file") or {}
    if path == prev.get("path"):
        return prev
    f = await db.files.find_one({"storage_path": path, "is_deleted": False, "kind": "tv_video"})
    if not f:
        raise HTTPException(status_code=400, detail="El archivo de video no existe en el almacenamiento del sitio")
    if f.get("uploaded_by") != user["id"] and "publish" not in ROLE_PERMISSIONS.get(user["role"], set()):
        raise HTTPException(status_code=403, detail="Solo podés adjuntar videos que subiste vos")

    def num(k):
        try:
            return max(0, int(float(vf.get(k) or 0)))
        except (TypeError, ValueError):
            return 0
    return {"path": path, "url": f"/api/tv/media/{path}", "duration": num("duration"), "width": num("width"),
            "height": num("height"), "size": num("size"), "filename": str(vf.get("filename") or "")[:200]}


def article_out(a: dict) -> dict:
    a.pop("_id", None)
    return a


# ---------------- Auth routes ----------------
LOGIN_MAX_FAILS = 8
LOGIN_MAX_FAILS_EMAIL = 20
LOGIN_WINDOW_MIN = 15


@api_router.post("/auth/login")
async def login(payload: LoginRequest, request: Request, response: Response):
    email = payload.email.lower().strip()
    ip = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "")).split(",")[0].strip()
    key = f"{email}|{ip}"
    since = (datetime.now(timezone.utc) - timedelta(minutes=LOGIN_WINDOW_MIN)).isoformat()
    per_ip = await db.login_attempts.count_documents({"key": key, "at": {"$gte": since}})
    per_email = await db.login_attempts.count_documents({"email": email, "at": {"$gte": since}})
    if per_ip >= LOGIN_MAX_FAILS or per_email >= LOGIN_MAX_FAILS_EMAIL:
        raise HTTPException(status_code=429, detail=f"Demasiados intentos fallidos. Esperá {LOGIN_WINDOW_MIN} minutos e intentá de nuevo.")
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        await db.login_attempts.insert_one({"key": key, "email": email, "at": datetime.now(timezone.utc).isoformat(), "created": datetime.now(timezone.utc)})
        logger.warning("Login fallido para %s desde %s", email, ip)
        raise HTTPException(status_code=401, detail="Email o contraseña incorrectos")
    await db.login_attempts.delete_many({"email": email})
    if user.get("active") is False:
        raise HTTPException(status_code=401, detail="Tu usuario está inactivo. Contactá al administrador.")
    token = create_access_token(user["id"], user["email"], user["role"])
    response.set_cookie("access_token", token, httponly=True, secure=True, samesite="strict", max_age=43200, path="/")
    return {"token": token, "user": public_user(user)}


@api_router.get("/auth/me")
async def me(user: dict = Depends(get_current_user)):
    return public_user(user)


@api_router.post("/auth/logout")
async def logout(response: Response, user: dict = Depends(get_current_user)):
    response.delete_cookie("access_token", path="/")
    return {"ok": True}


# ---------------- Public content routes ----------------
@api_router.get("/home")
async def home():
    pub = {"status": "published"}
    all_pub = await db.articles.find(pub, {"_id": 0, "content": 0}).sort("date", -1).to_list(500)

    def by_cat(cat, n):
        return [a for a in all_pub if a["category"] == cat][:n]

    featured = [a for a in all_pub if a.get("featured")]
    hero = featured[0] if featured else (all_pub[0] if all_pub else None)
    secondary = [a for a in all_pub if a is not hero][:5]
    latest = all_pub[:6]

    return {
        "hero": hero,
        "secondary": secondary,
        "latest": latest,
        "breaking": [a for a in all_pub if a.get("breaking")][:8],
        "argentina": by_cat("argentina", 7),
        "actualidad": by_cat("actualidad", 4),
        "culturas": by_cat("culturas", 4),
        "historias": by_cat("historias", 4),
        "sociedad": by_cat("sociedad", 4),
        "mundo": by_cat("mundo", 4),
        "especiales": by_cat("especiales", 3),
        "multimedia": by_cat("multimedia", 4),
        "opinion": by_cat("opinion", 4),
        "voces": [a for a in all_pub if a.get("voces")][:3],
        "investiga": [a for a in all_pub if a.get("investiga")][:4],
    }


@api_router.get("/articles")
async def list_articles(category: Optional[str] = None, type: Optional[str] = None,
                        q: Optional[str] = None, featured: Optional[bool] = None,
                        limit: int = 50, skip: int = 0):
    query: dict = {"status": "published"}
    if category:
        query["category"] = category
    if type:
        query["type"] = type
    if featured is not None:
        query["featured"] = featured
    if q:
        qs = re.escape(q[:100])
        query["$or"] = [{"title": {"$regex": qs, "$options": "i"}},
                        {"subtitle": {"$regex": qs, "$options": "i"}},
                        {"tags": {"$regex": qs, "$options": "i"}}]
    total = await db.articles.count_documents(query)
    items = await db.articles.find(query, {"_id": 0, "content": 0}).sort("date", -1).skip(skip).limit(limit).to_list(limit)
    return {"total": total, "items": items}


@api_router.get("/articles/{slug}")
async def get_article(slug: str):
    a = await db.articles.find_one({"slug": slug, "status": "published"}, {"_id": 0})
    if not a:
        raise HTTPException(status_code=404, detail="Nota no encontrada")
    related = await db.articles.find(
        {"category": a["category"], "slug": {"$ne": slug}, "status": "published"},
        {"_id": 0, "content": 0}).sort("date", -1).limit(3).to_list(3)
    latest = await db.articles.find(
        {"slug": {"$ne": slug}, "status": "published"}, {"_id": 0, "content": 0}).sort("date", -1).limit(5).to_list(5)
    return {"article": a, "related": related, "latest": latest}


@api_router.post("/contact")
async def create_contact(payload: ContactIn):
    if not payload.acepta_privacidad:
        raise HTTPException(status_code=400, detail="Debés aceptar la política de privacidad")
    doc = payload.model_dump()
    doc["id"] = str(uuid.uuid4())
    doc["created_at"] = datetime.now(timezone.utc).isoformat()
    doc["read"] = False
    await db.contacts.insert_one(doc)
    return {"ok": True, "message": "Tu mensaje fue recibido. Gracias por escribir a NEXODUM."}


@api_router.get("/authors")
async def get_authors():
    return {"authors": AUTHORS, "columnists": OPINION_AUTHORS}


# ---------------- Admin routes ----------------
@api_router.get("/admin/articles")
async def admin_list(user: dict = Depends(get_current_user),
                     status: Optional[str] = None, category: Optional[str] = None):
    query: dict = {}
    if "review" not in ROLE_PERMISSIONS.get(user.get("role", ""), set()):
        query["author_id"] = user["id"]
    if status:
        query["status"] = status
    if category:
        query["category"] = category
    items = await db.articles.find(query, {"_id": 0}).sort("updated_at", -1).to_list(1000)
    return {"items": items}


@api_router.get("/admin/articles/{article_id}")
async def admin_get(article_id: str, user: dict = Depends(get_current_user)):
    a = await db.articles.find_one({"id": article_id}, {"_id": 0})
    if not a:
        raise HTTPException(status_code=404, detail="Nota no encontrada")
    if "review" not in ROLE_PERMISSIONS.get(user.get("role", ""), set()) and a.get("author_id") != user["id"]:
        raise HTTPException(status_code=403, detail="No tenés permisos para ver esta nota")
    return a


@api_router.post("/admin/articles")
async def admin_create(payload: ArticleIn, user: dict = Depends(require_permission("create"))):
    perms = ROLE_PERMISSIONS.get(user["role"], set())
    status = payload.status if payload.status in ARTICLE_STATES else "draft"
    if status == "published" and "publish" not in perms:
        status = "in_review" if "submit" in perms else "draft"
    if status == "approved" and "approve" not in perms:
        status = "in_review" if "submit" in perms else "draft"
    now = datetime.now(timezone.utc).isoformat()
    doc = payload.model_dump()
    doc["video_file"] = await clean_video_file(payload.video_file, user)
    doc.update({
        "id": str(uuid.uuid4()),
        "slug": slugify(payload.title) or str(uuid.uuid4())[:8],
        "status": status,
        "date": now,
        "created_at": now,
        "updated_at": now,
        "published_at": now if status == "published" else None,
        "reading_time": compute_reading_time(payload.content),
        "author": payload.author or user.get("name", ""),
        "author_id": user["id"],
        "editor_responsable": "",
        "editor_id": "",
        "review_note": "",
        "voces": False,
        "investiga": payload.category == "especiales",
    })
    if await db.articles.find_one({"slug": doc["slug"]}):
        doc["slug"] = f"{doc['slug']}-{str(uuid.uuid4())[:5]}"
    await db.articles.insert_one(doc)
    doc.pop("_id", None)
    if status == "published":
        await yt_on_published(doc["id"])
    return doc


@api_router.put("/admin/articles/{article_id}")
async def admin_update(article_id: str, payload: ArticleIn, user: dict = Depends(get_current_user)):
    existing = await db.articles.find_one({"id": article_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Nota no encontrada")
    perms = ROLE_PERMISSIONS.get(user["role"], set())
    if "edit" not in perms:
        # Colaboradores y productores: solo sus propios borradores o notas devueltas
        if "submit" not in perms or existing.get("author_id") != user["id"] or existing.get("status") not in ("draft", "rejected"):
            raise HTTPException(status_code=403, detail="Solo podés editar tus propios borradores")
    if "review" not in perms and existing.get("author_id") != user["id"]:
        raise HTTPException(status_code=403, detail="Solo podés editar tus propias notas")
    status = payload.status if payload.status in ARTICLE_STATES else existing.get("status", "draft")
    was_published = existing.get("status") == "published"
    if status == "published" and not was_published and "publish" not in perms:
        status = existing.get("status", "draft")
    if status == "approved" and existing.get("status") != "approved" and "approve" not in perms:
        status = existing.get("status", "draft")
    if was_published and status != "published" and "unpublish" not in perms:
        status = "published"
    update = payload.model_dump()
    if "review" not in perms:
        update["author_id"] = existing.get("author_id")
    update["video_file"] = await clean_video_file(payload.video_file, user, existing)
    update.update({
        "status": status,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "reading_time": compute_reading_time(payload.content),
    })
    if status == "published" and not existing.get("published_at"):
        update["published_at"] = datetime.now(timezone.utc).isoformat()
    await db.articles.update_one({"id": article_id}, {"$set": update})
    a = await db.articles.find_one({"id": article_id}, {"_id": 0})
    if status == "published":
        await yt_on_published(article_id)
    return a


async def _transition(article_id: str, new_status: str, user: dict, note: str = "", set_editor: bool = False):
    existing = await db.articles.find_one({"id": article_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Nota no encontrada")
    upd = {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat(), "review_note": note}
    if set_editor:
        upd["editor_responsable"] = user.get("name", "")
        upd["editor_id"] = user["id"]
    if new_status == "published":
        upd["published_at"] = existing.get("published_at") or datetime.now(timezone.utc).isoformat()
    await db.articles.update_one({"id": article_id}, {"$set": upd})
    if new_status == "published":
        await yt_on_published(article_id)
    return {"ok": True, "status": new_status}


@api_router.post("/admin/articles/{article_id}/submit")
async def admin_submit(article_id: str, user: dict = Depends(require_permission("submit"))):
    existing = await db.articles.find_one({"id": article_id}, {"_id": 0, "author_id": 1, "status": 1})
    if not existing:
        raise HTTPException(status_code=404, detail="Nota no encontrada")
    if "review" not in ROLE_PERMISSIONS.get(user["role"], set()):
        if existing.get("author_id") != user["id"]:
            raise HTTPException(status_code=403, detail="Solo podés enviar a revisión tus propias notas")
        if existing.get("status") not in ("draft", "rejected", "in_review"):
            raise HTTPException(status_code=400, detail="Esta nota ya fue aprobada o publicada")
    return await _transition(article_id, "in_review", user)


@api_router.post("/admin/articles/{article_id}/approve")
async def admin_approve(article_id: str, user: dict = Depends(require_permission("approve"))):
    return await _transition(article_id, "approved", user, set_editor=True)


@api_router.post("/admin/articles/{article_id}/reject")
async def admin_reject(article_id: str, body: dict = None, user: dict = Depends(require_permission("review"))):
    note = (body or {}).get("note", "")
    return await _transition(article_id, "rejected", user, note=note, set_editor=True)


@api_router.post("/admin/articles/{article_id}/return")
async def admin_return(article_id: str, body: dict = None, user: dict = Depends(require_permission("review"))):
    note = (body or {}).get("note", "")
    return await _transition(article_id, "draft", user, note=note, set_editor=True)


@api_router.post("/admin/articles/{article_id}/archive")
async def admin_archive(article_id: str, user: dict = Depends(require_permission("archive"))):
    return await _transition(article_id, "archived", user)


@api_router.post("/admin/articles/{article_id}/publish")
async def admin_publish(article_id: str, user: dict = Depends(require_permission("publish"))):
    res = await _transition(article_id, "published", user, set_editor=True)
    await regenerate_rss_file()
    return res


@api_router.post("/admin/articles/{article_id}/unpublish")
async def admin_unpublish(article_id: str, user: dict = Depends(require_permission("unpublish"))):
    res = await _transition(article_id, "draft", user)
    await regenerate_rss_file()
    return res


@api_router.delete("/admin/articles/{article_id}")
async def admin_delete(article_id: str, user: dict = Depends(require_permission("delete"))):
    res = await db.articles.delete_one({"id": article_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Nota no encontrada")
    return {"ok": True}


@api_router.get("/admin/contacts")
async def admin_contacts(user: dict = Depends(require_permission("read_contacts"))):
    items = await db.contacts.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return {"items": items}


@api_router.get("/admin/stats")
async def admin_stats(user: dict = Depends(get_current_user)):
    total = await db.articles.count_documents({})
    published = await db.articles.count_documents({"status": "published"})
    drafts = await db.articles.count_documents({"status": "draft"})
    in_review = await db.articles.count_documents({"status": "in_review"})
    contacts = await db.contacts.count_documents({}) if "read_contacts" in ROLE_PERMISSIONS.get(user.get("role", ""), set()) else 0
    return {"total": total, "published": published, "drafts": drafts, "in_review": in_review, "contacts": contacts}


# ---------------- Media upload ----------------
@api_router.post("/admin/upload")
async def upload_media(file: UploadFile = File(...), user: dict = Depends(require_permission("upload"))):
    ext = (file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else "bin")
    if ext not in MIME_TYPES:
        raise HTTPException(status_code=400, detail="Formato no permitido. Usá JPG, PNG, WEBP o GIF.")
    data = await file.read()
    if len(data) > 8 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="La imagen supera el máximo de 8MB.")
    content_type = MIME_TYPES[ext]
    path = f"{APP_NAME}/uploads/{user['id']}/{uuid.uuid4()}.{ext}"
    try:
        result = put_object(path, data, content_type)
    except Exception as e:
        logger.error("Upload failed: %s", e)
        raise HTTPException(status_code=502, detail="No se pudo subir la imagen. Intentá nuevamente.")
    await db.files.insert_one({
        "id": str(uuid.uuid4()), "storage_path": result["path"], "original_filename": file.filename,
        "content_type": content_type, "size": result.get("size", len(data)), "is_deleted": False,
        "uploaded_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(),
    })
    backend_url = os.environ.get("REACT_APP_BACKEND_URL", "")
    return {"url": f"/api/media/{result['path']}", "path": result["path"]}


@app.get("/api/media/{path:path}")
async def serve_media(path: str):
    record = await db.files.find_one({"storage_path": path, "is_deleted": False})
    if not record:
        raise HTTPException(status_code=404, detail="Archivo no encontrado")
    try:
        data, content_type = get_object(path)
    except Exception:
        raise HTTPException(status_code=404, detail="Archivo no encontrado")
    return Response(content=data, media_type=record.get("content_type", content_type),
                    headers={"Cache-Control": "public, max-age=31536000"})


# ---------------- User management (admin) ----------------
@api_router.get("/admin/roles")
async def list_roles(user: dict = Depends(get_current_user)):
    return {"roles": [{"key": k, "label": ROLE_LABELS[k], "permissions": sorted(v)} for k, v in ROLE_PERMISSIONS.items()]}


@api_router.get("/admin/users")
async def list_users(user: dict = Depends(require_permission("manage_users"))):
    users = await db.users.find({}, {"_id": 0, "password_hash": 0}).sort("created_at", 1).to_list(500)
    return {"items": [{**u, "role_label": ROLE_LABELS.get(u.get("role"), u.get("role")),
                       "permissions": sorted(ROLE_PERMISSIONS.get(u.get("role", ""), set()))} for u in users]}


@api_router.post("/admin/users")
async def create_user(payload: UserIn, user: dict = Depends(require_permission("manage_users"))):
    if payload.role not in ROLE_PERMISSIONS:
        raise HTTPException(status_code=400, detail="Rol inválido")
    if not payload.password or len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="La contraseña debe tener al menos 6 caracteres")
    email = payload.email.lower().strip()
    if await db.users.find_one({"email": email}):
        raise HTTPException(status_code=400, detail="Ya existe un usuario con ese email")
    doc = {"id": str(uuid.uuid4()), "email": email, "name": payload.name,
           "password_hash": hash_password(payload.password), "role": payload.role,
           "active": payload.active, "created_at": datetime.now(timezone.utc).isoformat()}
    await db.users.insert_one(doc)
    return public_user(doc)


@api_router.put("/admin/users/{user_id}")
async def update_user(user_id: str, payload: UserIn, user: dict = Depends(require_permission("manage_users"))):
    existing = await db.users.find_one({"id": user_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    if payload.role not in ROLE_PERMISSIONS:
        raise HTTPException(status_code=400, detail="Rol inválido")
    upd = {"name": payload.name, "role": payload.role, "active": payload.active}
    if payload.password:
        if len(payload.password) < 6:
            raise HTTPException(status_code=400, detail="La contraseña debe tener al menos 6 caracteres")
        upd["password_hash"] = hash_password(payload.password)
    await db.users.update_one({"id": user_id}, {"$set": upd})
    u = await db.users.find_one({"id": user_id})
    return public_user(u)


@api_router.delete("/admin/users/{user_id}")
async def delete_user(user_id: str, user: dict = Depends(require_permission("manage_users"))):
    if user_id == user["id"]:
        raise HTTPException(status_code=400, detail="No podés eliminar tu propio usuario")
    target = await db.users.find_one({"id": user_id})
    if target and target.get("role") == "admin":
        admins = await db.users.count_documents({"role": "admin"})
        if admins <= 1:
            raise HTTPException(status_code=400, detail="Debe existir al menos un administrador")
    res = await db.users.delete_one({"id": user_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return {"ok": True}


@api_router.get("/rss.xml")
async def rss_feed_api():
    xml = await _rss_xml()
    return Response(content=xml, media_type="application/rss+xml", headers={"Cache-Control": "public, max-age=300"})


app.include_router(api_router)
app.include_router(build_tv_router(db, get_current_user, ROLE_PERMISSIONS, put_object, get_object, logger))
app.include_router(yt_router)
SITE_CATEGORIES = ["argentina", "actualidad", "culturas", "historias", "sociedad", "mundo", "especiales", "multimedia", "opinion"]
site_router, site_startup = build_site_router(db, get_current_user, ROLE_PERMISSIONS, put_object, get_object, logger,
                                              "https://nexodumnoticias.com", SITE_CATEGORIES)
app.include_router(site_router)
reader_router, reader_startup = build_reader_router(db, get_current_user, ROLE_PERMISSIONS, logger)
app.include_router(reader_router)

_cors_origins = [o.strip() for o in os.environ['CORS_ORIGINS'].split(',') if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_credentials="*" not in _cors_origins,
    allow_origins=_cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------- Startup: indexes + seed ----------------
SITE_BASE = "https://nexodumnoticias.com"
RSS_PUBLIC_FILE = "/app/frontend/public/rss.xml"


async def regenerate_rss_file():
    try:
        xml = await _rss_xml()
        with open(RSS_PUBLIC_FILE, "w", encoding="utf-8") as f:
            f.write(xml)
    except Exception as e:
        logger.error("RSS regenerate failed: %s", e)


async def _rss_xml() -> str:
    base = SITE_BASE
    items = await db.articles.find({"status": "published"}, {"_id": 0}).sort("date", -1).limit(50).to_list(50)
    items.sort(key=lambda a: (a.get("published_at") or a.get("date") or ""), reverse=True)

    def dt(iso):
        try:
            return format_datetime(datetime.fromisoformat(iso.replace("Z", "+00:00")))
        except Exception:
            return ""

    body = [f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>NEXODUM Noticias</title>
    <link>https://nexodumnoticias.com</link>
    <atom:link href="{base}/api/rss.xml" rel="self" type="application/rss+xml" />
    <description>Historias que nos conectan. Medio de comunicación independiente.</description>
    <language>es-AR</language>
    <lastBuildDate>{dt(datetime.now(timezone.utc).isoformat())}</lastBuildDate>"""]
    for a in items:
        link = f"{base}/{a.get('category','')}/{a.get('slug','')}"
        author = a.get("author") or "Redacción NEXODUM"
        desc = a.get("excerpt") or a.get("subtitle") or ""
        body.append(f"""    <item>
      <title>{xml_escape(a.get('title',''))}</title>
      <link>{xml_escape(link)}</link>
      <guid isPermaLink="true">{xml_escape(link)}</guid>
      <pubDate>{dt(a.get('published_at') or a.get('date',''))}</pubDate>
      <description>{xml_escape(desc)}</description>
      <author>{xml_escape(author)}</author>
      <category>{xml_escape(a.get('category',''))}</category>
    </item>""")
    body.append("  </channel>\n</rss>")
    return "\n".join(body)


@app.get("/rss.xml")
async def rss_feed_root():
    xml = await _rss_xml()
    return Response(content=xml, media_type="application/rss+xml", headers={"Cache-Control": "public, max-age=300"})


@app.on_event("startup")
async def startup():
    try:
        init_storage()
        logger.info("Storage initialized")
    except Exception as e:
        logger.error("Storage init failed: %s", e)
    await db.users.create_index("email", unique=True)
    await db.login_attempts.create_index("key")
    await db.login_attempts.create_index("created", expireAfterSeconds=3600)
    await db.users.create_index("id", unique=True)
    await db.articles.create_index("slug", unique=True)
    await db.articles.create_index("id", unique=True)
    await db.articles.create_index("category")

    # Seed admin (create-only; NEVER overwrite an existing admin's password on startup)
    email = ADMIN_EMAIL.lower().strip()
    existing = await db.users.find_one({"email": email})
    if not existing:
        await db.users.insert_one({
            "id": str(uuid.uuid4()), "email": email, "password_hash": hash_password(ADMIN_PASSWORD),
            "name": "Administrador NEXODUM", "role": "admin", "active": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        logger.info("Admin created")
    elif existing.get("active") is None:
        await db.users.update_one({"email": email}, {"$set": {"active": True}})

    # Secure one-time admin password reset via env flag (server-side only, nothing in frontend).
    # Applies once per distinct value; a later UI password change is NOT clobbered on reboot.
    reset_pw = os.environ.get("ADMIN_RESET_PASSWORD", "").strip()
    if reset_pw:
        marker = await db.settings.find_one({"key": "admin_reset_marker"})
        if not marker or marker.get("value") != reset_pw:
            await db.users.update_one({"email": email},
                                      {"$set": {"password_hash": hash_password(reset_pw), "active": True}})
            await db.settings.update_one({"key": "admin_reset_marker"},
                                         {"$set": {"key": "admin_reset_marker", "value": reset_pw}}, upsert=True)
            logger.info("Admin password reset applied via ADMIN_RESET_PASSWORD")

    # Keep the public static RSS fresh (served at domain root by the frontend)
    await regenerate_rss_file()

    async def rss_loop():
        while True:
            await asyncio.sleep(600)
            await regenerate_rss_file()
    asyncio.create_task(rss_loop())

    await db.tv_slots.create_index("id", unique=True)
    await db.tv_videos.create_index("id", unique=True)
    await db.tv_programs.create_index("id", unique=True)
    await db.tv_upload_chunks.create_index([("upload_id", 1), ("index", 1)])
    await db.tv_playout_log.create_index("created", expireAfterSeconds=30 * 86400)
    await seed_tv(db)
    await yt_startup()
    await site_startup()
    await reader_startup()

    # Seed demo articles (only if empty)
    count = await db.articles.count_documents({})
    if count == 0:
        arts = generate_articles()
        await db.articles.insert_many(arts)
        logger.info("Seeded %d demo articles", len(arts))


@app.on_event("shutdown")
async def shutdown():
    client.close()
