from dotenv import load_dotenv
from pathlib import Path
import os

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

from fastapi import FastAPI, APIRouter, HTTPException, Request, Depends, Response, Query
from fastapi.responses import PlainTextResponse
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import logging
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import List, Optional, Any
import uuid
import jwt
import bcrypt
from datetime import datetime, timezone, timedelta

from seed_data import generate_articles, AUTHORS, OPINION_AUTHORS, slugify

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

JWT_SECRET = os.environ['JWT_SECRET']
JWT_ALGORITHM = "HS256"
ADMIN_EMAIL = os.environ.get('ADMIN_EMAIL', 'admin@nexodum.com')
ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD', 'Nexodum2026!')

# Role -> permissions architecture (prepared for future roles)
ROLE_PERMISSIONS = {
    "admin": {"create", "edit", "review", "publish", "unpublish", "delete", "manage_users", "manage_sections"},
    "editor": {"create", "edit", "review", "publish", "unpublish"},
    "journalist": {"create", "edit"},          # drafts, publication subject to editorial approval
    "contributor": {"create"},                  # submit drafts only
}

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
            "role": u.get("role"), "permissions": sorted(ROLE_PERMISSIONS.get(u.get("role", ""), set()))}


async def get_current_user(request: Request) -> dict:
    token = request.cookies.get("access_token")
    if not token:
        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            token = auth[7:]
    if not token:
        raise HTTPException(status_code=401, detail="No autenticado")
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Token inválido")
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password_hash": 0})
        if not user:
            raise HTTPException(status_code=401, detail="Usuario no encontrado")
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
    gallery: List[str] = Field(default_factory=list)
    video: str = ""
    sources: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    featured: bool = False
    breaking: bool = False
    status: str = "draft"
    type: str = "noticia"
    is_demo: bool = False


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


def article_out(a: dict) -> dict:
    a.pop("_id", None)
    return a


# ---------------- Auth routes ----------------
@api_router.post("/auth/login")
async def login(payload: LoginRequest, response: Response):
    email = payload.email.lower().strip()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(status_code=401, detail="Email o contraseña incorrectos")
    token = create_access_token(user["id"], user["email"], user["role"])
    response.set_cookie("access_token", token, httponly=True, secure=True, samesite="none", max_age=43200, path="/")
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
    all_pub = await db.articles.find(pub, {"_id": 0}).sort("date", -1).to_list(500)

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
        query["$or"] = [{"title": {"$regex": q, "$options": "i"}},
                        {"subtitle": {"$regex": q, "$options": "i"}},
                        {"tags": {"$regex": q, "$options": "i"}}]
    total = await db.articles.count_documents(query)
    items = await db.articles.find(query, {"_id": 0}).sort("date", -1).skip(skip).limit(limit).to_list(limit)
    return {"total": total, "items": items}


@api_router.get("/articles/{slug}")
async def get_article(slug: str):
    a = await db.articles.find_one({"slug": slug, "status": "published"}, {"_id": 0})
    if not a:
        raise HTTPException(status_code=404, detail="Nota no encontrada")
    related = await db.articles.find(
        {"category": a["category"], "slug": {"$ne": slug}, "status": "published"},
        {"_id": 0}).sort("date", -1).limit(3).to_list(3)
    latest = await db.articles.find(
        {"slug": {"$ne": slug}, "status": "published"}, {"_id": 0}).sort("date", -1).limit(5).to_list(5)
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
    return a


@api_router.post("/admin/articles")
async def admin_create(payload: ArticleIn, user: dict = Depends(require_permission("create"))):
    # journalists/contributors cannot publish directly
    status = payload.status
    if status == "published" and "publish" not in ROLE_PERMISSIONS.get(user["role"], set()):
        status = "draft"
    now = datetime.now(timezone.utc).isoformat()
    doc = payload.model_dump()
    doc.update({
        "id": str(uuid.uuid4()),
        "slug": slugify(payload.title) or str(uuid.uuid4())[:8],
        "status": status,
        "date": now,
        "created_at": now,
        "updated_at": now,
        "reading_time": compute_reading_time(payload.content),
        "author": payload.author or user.get("name", ""),
        "voces": False,
        "investiga": payload.category == "especiales",
    })
    # ensure unique slug
    if await db.articles.find_one({"slug": doc["slug"]}):
        doc["slug"] = f"{doc['slug']}-{str(uuid.uuid4())[:5]}"
    await db.articles.insert_one(doc)
    doc.pop("_id", None)
    return doc


@api_router.put("/admin/articles/{article_id}")
async def admin_update(article_id: str, payload: ArticleIn, user: dict = Depends(require_permission("edit"))):
    existing = await db.articles.find_one({"id": article_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Nota no encontrada")
    status = payload.status
    if status == "published" and existing.get("status") != "published" \
            and "publish" not in ROLE_PERMISSIONS.get(user["role"], set()):
        status = "draft"
    update = payload.model_dump()
    update.update({
        "status": status,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "reading_time": compute_reading_time(payload.content),
    })
    await db.articles.update_one({"id": article_id}, {"$set": update})
    a = await db.articles.find_one({"id": article_id}, {"_id": 0})
    return a


@api_router.post("/admin/articles/{article_id}/publish")
async def admin_publish(article_id: str, user: dict = Depends(require_permission("publish"))):
    await db.articles.update_one({"id": article_id}, {"$set": {"status": "published", "updated_at": datetime.now(timezone.utc).isoformat()}})
    return {"ok": True}


@api_router.post("/admin/articles/{article_id}/unpublish")
async def admin_unpublish(article_id: str, user: dict = Depends(require_permission("unpublish"))):
    await db.articles.update_one({"id": article_id}, {"$set": {"status": "draft", "updated_at": datetime.now(timezone.utc).isoformat()}})
    return {"ok": True}


@api_router.delete("/admin/articles/{article_id}")
async def admin_delete(article_id: str, user: dict = Depends(require_permission("delete"))):
    res = await db.articles.delete_one({"id": article_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Nota no encontrada")
    return {"ok": True}


@api_router.get("/admin/contacts")
async def admin_contacts(user: dict = Depends(get_current_user)):
    items = await db.contacts.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return {"items": items}


@api_router.get("/admin/stats")
async def admin_stats(user: dict = Depends(get_current_user)):
    total = await db.articles.count_documents({})
    published = await db.articles.count_documents({"status": "published"})
    drafts = await db.articles.count_documents({"status": "draft"})
    contacts = await db.contacts.count_documents({})
    return {"total": total, "published": published, "drafts": drafts, "contacts": contacts}


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------- Startup: indexes + seed ----------------
@app.on_event("startup")
async def startup():
    await db.users.create_index("email", unique=True)
    await db.users.create_index("id", unique=True)
    await db.articles.create_index("slug", unique=True)
    await db.articles.create_index("id", unique=True)
    await db.articles.create_index("category")

    # Seed admin (idempotent)
    email = ADMIN_EMAIL.lower().strip()
    existing = await db.users.find_one({"email": email})
    if not existing:
        await db.users.insert_one({
            "id": str(uuid.uuid4()), "email": email, "password_hash": hash_password(ADMIN_PASSWORD),
            "name": "Administrador NEXODUM", "role": "admin",
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        logger.info("Admin seeded")
    elif not verify_password(ADMIN_PASSWORD, existing.get("password_hash", "")):
        await db.users.update_one({"email": email}, {"$set": {"password_hash": hash_password(ADMIN_PASSWORD)}})
        logger.info("Admin password updated")

    # Seed demo articles (only if empty)
    count = await db.articles.count_documents({})
    if count == 0:
        arts = generate_articles()
        await db.articles.insert_many(arts)
        logger.info("Seeded %d demo articles", len(arts))


@app.on_event("shutdown")
async def shutdown():
    client.close()
