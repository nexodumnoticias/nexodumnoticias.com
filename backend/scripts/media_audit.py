"""Auditoría multimedia de solo lectura: python3 scripts/media_audit.py https://nexodumnoticias.com out.json"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

import requests

BASE = sys.argv[1].rstrip("/")
OUT = sys.argv[2]
UA = {"User-Agent": "Mozilla/5.0 (NEXODUM media audit)"}
YT_RE = re.compile(r"(?:youtube\.com/(?:watch\?v=|embed/|shorts/|live/)|youtu\.be/)([\w-]{11})")
cache = {}


def check_url(url):
    if url in cache:
        return cache[url]
    full = BASE + url if url.startswith("/") else url
    res = {"ok": False, "status": None, "type": ""}
    m = YT_RE.search(url)
    try:
        if m:
            r = requests.get("https://www.youtube.com/oembed?format=json&url=" + quote(f"https://www.youtube.com/watch?v={m.group(1)}"), headers=UA, timeout=20)
            res = {"ok": r.status_code == 200, "status": r.status_code, "type": "youtube",
                   "detail": {401: "inserción deshabilitada por el propietario", 403: "privado o restringido", 404: "eliminado o inexistente", 400: "ID inválido"}.get(r.status_code, "")}
        elif not full.startswith("http"):
            res["detail"] = "URL no válida"
        else:
            r = requests.get(full, headers={**UA, "Range": "bytes=0-2047"}, timeout=25, stream=True, allow_redirects=True)
            ct = r.headers.get("content-type", "")
            res = {"ok": r.status_code in (200, 206), "status": r.status_code, "type": ct.split(";")[0]}
            if res["ok"] and "text/html" in ct:
                res["ok"] = False
                res["detail"] = "devuelve una página web, no un archivo"
            r.close()
    except Exception as e:  # noqa: BLE001
        res["detail"] = type(e).__name__
    cache[url] = res
    return res


def media_of(a):
    out = []
    if a.get("image"):
        out.append(("imagen destacada", a["image"]))
    for g in a.get("gallery") or []:
        u = g.get("url") if isinstance(g, dict) else g
        if u:
            out.append(("galería", u))
    if a.get("video"):
        out.append(("video", a["video"]))
    if (a.get("video_file") or {}).get("url"):
        out.append(("video propio", a["video_file"]["url"]))
    if a.get("author_avatar"):
        out.append(("foto de autor", a["author_avatar"]))
    for b in a.get("content") or []:
        for k in ("url", "src", "image", "video"):
            v = b.get(k) if isinstance(b, dict) else None
            if isinstance(v, str) and v:
                out.append((f"bloque {b.get('type', '')}", v))
        txt = b.get("text", "") if isinstance(b, dict) else ""
        for u in re.findall(r'src="([^"]+)"', txt or ""):
            out.append((f"bloque {b.get('type', '')}", u))
    return out


def main():
    arts, page = [], 0
    while True:
        d = requests.get(f"{BASE}/api/articles", params={"limit": 100, "skip": page * 100}, headers=UA, timeout=30).json()
        items = d.get("items", [])
        new = [a for a in items if a["id"] not in {x["id"] for x in arts}]
        if not new:
            break
        arts += new
        if len(arts) >= d.get("total", 0):
            break
        page += 1
    full = []
    for a in arts:
        if not a.get("content"):
            r = requests.get(f"{BASE}/api/articles/{a['slug']}", headers=UA, timeout=30)
            a = r.json() if r.status_code == 200 else a
        full.append(a)
    tasks = [(a, kind, u) for a in full for kind, u in media_of(a)]
    tv = []
    for path, key in (("/api/tv/videos", "url"), ("/api/tv/programs", "image")):
        try:
            r = requests.get(BASE + path, headers=UA, timeout=30)
            data = r.json() if r.status_code == 200 else []
            for v in (data if isinstance(data, list) else data.get("items", [])):
                if v.get(key):
                    tv.append((v.get("title") or v.get("name"), path, v[key]))
        except Exception:  # noqa: BLE001
            pass
    with ThreadPoolExecutor(12) as ex:
        list(ex.map(check_url, {u for _, _, u in tasks} | {u for _, _, u in tv}))
    problems = [{"slug": a["slug"], "title": a["title"], "category": a.get("category"), "kind": k, "url": u, **cache[u]}
                for a, k, u in tasks if not cache[u]["ok"]]
    tvp = [{"title": t, "where": w, "url": u, **cache[u]} for t, w, u in tv if not cache[u]["ok"]]
    rep = {"base": BASE, "articles": len(full), "media_checked": len(tasks), "unique_urls": len(cache),
           "problems": problems, "tv_problems": tvp,
           "empty_image": [a["slug"] for a in full if not a.get("image")]}
    json.dump(rep, open(OUT, "w"), ensure_ascii=False, indent=1)
    print(f"artículos {len(full)} · elementos {len(tasks)} · problemas {len(problems)} · TV {len(tvp)} · sin imagen {len(rep['empty_image'])}")


main()
