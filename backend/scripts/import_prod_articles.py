"""Copia de solo lectura de las notas publicadas del sitio oficial al Preview: python3 scripts/import_prod_articles.py"""
import asyncio
import os

import requests
from motor.motor_asyncio import AsyncIOMotorClient

BASE = "https://nexodumnoticias.com"


async def main():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    items, skip = [], 0
    while True:
        d = requests.get(f"{BASE}/api/articles", params={"limit": 100, "skip": skip}, timeout=30).json()
        items += d["items"]
        skip += 100
        if skip >= d["total"] or not d["items"]:
            break
    added = 0
    for a in items:
        if await db.articles.find_one({"$or": [{"id": a["id"]}, {"slug": a["slug"]}]}):
            continue
        r = requests.get(f"{BASE}/api/articles/{a['slug']}", timeout=30)
        full = r.json().get("article", a) if r.status_code == 200 else a
        full.pop("_id", None)
        full.pop("video_file", None)
        full["imported_from_prod"] = True
        for k, v in list(full.items()):
            if isinstance(v, str) and "/api/media/" in v:
                full[k] = v.replace('"/api/media/', f'"{BASE}/api/media/') if k == "content" else (f"{BASE}{v}" if v.startswith("/api/media/") else v)
        await db.articles.insert_one(full)
        added += 1
    print(f"oficial {len(items)} · agregadas {added}")


asyncio.run(main())
