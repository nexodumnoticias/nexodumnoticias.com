"""Prueba sin conexión de la cola de YouTube contra un Google simulado (OAuth, subida reanudable, verificación)."""
import asyncio
import os
import sys
import threading
import time

import uvicorn
from cryptography.fernet import Fernet
from fastapi import FastAPI, Request, Response
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import youtube  # noqa: E402

PORT = 8765
BASE = f"http://127.0.0.1:{PORT}"
VIDEO = os.urandom(20 * 1024 * 1024 + 123)
state = {"received": 0, "fail_once": True, "inits": 0, "videos": {}, "processed_after": 0}
mock = FastAPI()


@mock.post("/token")
async def token():
    return {"access_token": "AT", "expires_in": 3600}


@mock.get("/v3/channels")
async def channels():
    return {"items": [{"id": "UC_NEXODUM", "snippet": {"title": "NEXODUM Noticias", "customUrl": "@nexodum"}}]}


@mock.post("/upload")
async def init(request: Request):
    state["inits"] += 1
    state["meta"] = await request.json()
    state["received"] = 0
    return Response(status_code=200, headers={"Location": f"{BASE}/session/1"})


@mock.put("/session/1")
async def chunk(request: Request):
    body = await request.body()
    cr = request.headers.get("content-range", "")
    if cr.startswith("bytes */"):
        return Response(status_code=308, headers={"Range": f"bytes=0-{state['received'] - 1}"} if state["received"] else {})
    start = int(cr.split(" ")[1].split("-")[0])
    total = int(cr.split("/")[1])
    assert start == state["received"], (start, state["received"])
    if state["fail_once"] and state["received"] >= 8 * 1024 * 1024:
        state["fail_once"] = False
        return Response(status_code=503)
    state["received"] += len(body)
    if state["received"] >= total:
        state["videos"]["VID123"] = True
        return {"id": "VID123"}
    return Response(status_code=308, headers={"Range": f"bytes=0-{state['received'] - 1}"})


@mock.get("/v3/videos")
async def videos():
    state["processed_after"] += 1
    up = "processed" if state["processed_after"] > 1 else "uploaded"
    return {"items": [{"id": "VID123", "status": {"uploadStatus": up, "privacyStatus": "private"}}]}


def run_mock():
    uvicorn.run(mock, host="127.0.0.1", port=PORT, log_level="warning")


async def main():
    threading.Thread(target=run_mock, daemon=True).start()
    time.sleep(1.5)
    youtube.TOKEN_URL = f"{BASE}/token"
    youtube.API = f"{BASE}/v3"
    youtube.UPLOAD_URL = f"{BASE}/upload"
    os.environ.update({"YOUTUBE_CLIENT_ID": "cid", "YOUTUBE_CLIENT_SECRET": "sec", "YOUTUBE_TOKEN_KEY": Fernet.generate_key().decode()})
    client = AsyncIOMotorClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))
    db = client["yt_mock_test"]
    await client.drop_database("yt_mock_test")
    import logging
    async def fake_user():
        return {"role": "admin"}
    router, on_pub, startup = youtube.build_youtube_router(db, fake_user, {"admin": {"youtube_admin"}}, lambda p: (VIDEO, "video/mp4"), logging.getLogger("t"))
    await db.yt_jobs.create_index("dedupe_key", unique=True)
    await db.yt_auth.insert_one({"key": "auth", "state": "connected", "channel_id": "UC_NEXODUM",
                                 "refresh_token_enc": Fernet(os.environ["YOUTUBE_TOKEN_KEY"].encode()).encrypt(b"RT").decode()})
    art = {"id": "a1", "title": "Inauguran el nuevo puerto de Zárate", "slug": "puerto-zarate", "category": "actualidad",
           "excerpt": "La obra amplía la capacidad logística.", "author": "Martina Pérez", "tags": ["Zárate", "Puerto"],
           "status": "published", "video_rights": True,
           "video_file": {"path": "p/v.mp4", "url": "/api/tv/media/p/v.mp4", "duration": 45, "width": 1080, "height": 1920, "size": len(VIDEO)}}
    await db.articles.insert_one(dict(art))
    # auto desactivado: no se encola
    await on_pub("a1")
    assert await db.yt_jobs.count_documents({}) == 0, "no debe encolar sin publicación automática"
    await db.yt_settings.update_one({"key": "main"}, {"$set": {"key": "main", "auto_publish": True, "default_privacy": "unlisted",
                                                               "shorts_auto": True, "add_to_tv": True, "test_ok": False}}, upsert=True)
    await on_pub("a1")
    await on_pub("a1")
    assert await db.yt_jobs.count_documents({}) == 1, "duplicado"
    job = await db.yt_jobs.find_one({}, {"_id": 0})
    assert job["is_short"] and job["title"].endswith("#Shorts") and job["privacy"] == "private" and job["first_validation"], job
    assert "Martina Pérez" in job["description"] and "nexodumnoticias.com/actualidad/puerto-zarate" in job["description"]
    # Acceder al worker interno: process via closure del router no expuesta -> usar endpoint lógico duplicando el ciclo
    process = None
    for r in router.routes:
        pass
    # el worker corre con asyncio: lanzarlo y esperar
    await db.yt_jobs.update_one({"id": job["id"]}, {"$set": {"next_attempt_at": "2000-01-01T00:00:00+00:00"}})
    task = asyncio.create_task(_worker_from(startup))
    for _ in range(60):
        j = await db.yt_jobs.find_one({"id": job["id"]}, {"_id": 0})
        if j["status"] == "pending" and j.get("attempts") == 1:
            await db.yt_jobs.update_one({"id": job["id"]}, {"$set": {"next_attempt_at": "2000-01-01T00:00:00+00:00"}})
        if j["status"] == "published" and j.get("verified"):
            break
        if j["status"] == "published":
            await db.yt_jobs.update_one({"id": job["id"]}, {"$set": {"next_attempt_at": "2000-01-01T00:00:00+00:00"}})
        await asyncio.sleep(1)
    task.cancel()
    j = await db.yt_jobs.find_one({"id": job["id"]}, {"_id": 0})
    print("estado:", j["status"], "verificado:", j["verified"], "url:", j["youtube_url"], "inits:", state["inits"])
    for line in j["log"]:
        print("  ", line["msg"])
    assert j["status"] == "published" and j["verified"], j
    assert state["inits"] == 1, "debe reanudar la misma sesión, no reiniciar"
    assert j["youtube_url"] == "https://www.youtube.com/shorts/VID123"
    a = await db.articles.find_one({"id": "a1"})
    assert a["youtube"]["video_id"] == "VID123"
    tv = await db.tv_videos.find_one({"id": j["tv_video_id"]})
    assert tv and tv["status"] == "pending" and not tv["in_continuity"], tv
    assert state["meta"]["status"]["privacyStatus"] == "private"
    s = await db.yt_settings.find_one({"key": "main"})
    assert s["test_ok"], "la primera publicación verificada debe validar el entorno"
    await db.articles.insert_one({**art, "id": "a2", "slug": "otra", "video_file": {**art["video_file"], "path": "p/v2.mp4"}})
    await on_pub("a2")
    j2 = await db.yt_jobs.find_one({"article_id": "a2"})
    assert j2["privacy"] == "unlisted" and not j2["first_validation"], j2
    print("OK: cola, reanudación tras corte, verificación, enlace en la noticia y videoteca TV pendiente")
    await client.drop_database("yt_mock_test")


async def _worker_from(startup):
    # startup crea índices y lanza el worker; lo esperamos indefinidamente
    await startup()
    while True:
        await asyncio.sleep(3600)


if __name__ == "__main__":
    asyncio.run(main())
