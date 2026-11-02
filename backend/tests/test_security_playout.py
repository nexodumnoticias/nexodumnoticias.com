# Iteration 8: security hardening (CSRF cookie, lockout, CORS, contacts perm, article scoping, regex)
# + NEXODUM TV 24/7 playout API (token, plan, heartbeat, status, channel mode, 'playout' live source)
import os
import time
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import requests
from pymongo import MongoClient

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL="):
                BASE_URL = line.split("=", 1)[1].strip()
BASE_URL = BASE_URL.rstrip("/")
API = f"{BASE_URL}/api"
ADMIN = {"email": "admin@nexodum.com", "password": "Martina2013"}
EDITOR = {"email": "editor@nexodum.com", "password": "editor123"}
CREATED_USERS, CREATED_ARTICLES = [], []
FILE_DEMO = "2c83807b-2e8a-44b6-8cd5-8e526ef04443"
YT_DEMO = "4d813f3e-bf90-468b-bfcb-a73a9a09b0e7"


def _env(key):
    with open("/app/backend/.env") as f:
        for line in f:
            if line.startswith(key + "="):
                return line.split("=", 1)[1].strip().strip('"')


mdb = MongoClient(_env("MONGO_URL"))[_env("DB_NAME")]


def login_raw(creds):
    return requests.post(f"{API}/auth/login", json=creds, timeout=20)


def login(creds):
    r = login_raw(creds)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module")
def admin():
    return login(ADMIN)


@pytest.fixture(scope="module")
def editor():
    return login(EDITOR)


def _mk(admin, role):
    email = f"test_{role}_{uuid.uuid4().hex[:6]}@nexodum.com"
    r = requests.post(f"{API}/admin/users", headers=admin,
                      json={"email": email, "password": "Test12345!", "name": f"TEST {role}", "role": role})
    assert r.status_code in (200, 201), r.text
    u = r.json().get("user", r.json())
    CREATED_USERS.append(u["id"])
    return u, login({"email": email, "password": "Test12345!"})


@pytest.fixture(scope="module")
def roles(admin):
    return {r: _mk(admin, r) for r in ("journalist", "contributor", "producer")}


@pytest.fixture(scope="module")
def token(admin):
    r = requests.post(f"{API}/admin/tv/playout/token", headers=admin)
    assert r.status_code == 200, r.text
    t = r.json()["token"]
    assert isinstance(t, str) and len(t) >= 32
    return t


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    a = login(ADMIN)
    s = requests.get(f"{API}/admin/tv/settings", headers=a).json()
    requests.put(f"{API}/admin/tv/settings", headers=a, json={
        "rtmp_server": s.get("rtmp_server", ""), "stream_key": None,
        "youtube_channel_url": s.get("youtube_channel_url", ""), "default_hls_url": s.get("default_hls_url", ""),
        "youtube_channel_id": "", "playout_enabled": False, "languages": s.get("languages", ["es"]),
        "subtitles_enabled": s.get("subtitles_enabled", False)})
    requests.post(f"{API}/admin/tv/live/stop", headers=a)
    requests.post(f"{API}/admin/tv/breaking/stop", headers=a)
    for aid in CREATED_ARTICLES:
        requests.delete(f"{API}/admin/articles/{aid}", headers=a)
    for uid in CREATED_USERS:
        requests.delete(f"{API}/admin/users/{uid}", headers=a)
    mdb.login_attempts.delete_many({"key": {"$regex": "^lockout-test"}})


# ---------------- security ----------------
class TestSecurity:
    def test_login_admin_editor(self):
        r = login_raw(ADMIN)
        assert r.status_code == 200 and r.json()["user"]["role"] == "admin"
        sc = r.headers.get("set-cookie", "").lower()
        assert "httponly" in sc and "secure" in sc  # preview ingress rewrites SameSite to None
        assert login_raw(EDITOR).json()["user"]["role"] == "editor"
        doc = mdb.users.find_one({"email": ADMIN["email"]})
        assert doc["password_hash"].startswith("$2b$")

    def test_lockout_throwaway_email(self):
        creds = {"email": "lockout-test@nexodum.com", "password": "nope"}
        # fixed XFF: preview egress IP rotates between requests; app keys lockout on first XFF entry
        hdr = {"X-Forwarded-For": "203.0.113.77"}
        codes = [requests.post(f"{API}/auth/login", json=creds, headers=hdr, timeout=20).status_code for _ in range(9)]
        assert codes[:8] == [401] * 8, codes
        assert codes[8] == 429, codes
        # correct password-less check: different email unaffected
        assert requests.post(f"{API}/auth/login", json={"email": "lockout-test-other@nexodum.com", "password": "x"},
                             headers=hdr).status_code == 401

    def test_cookie_only_mutation_rejected(self):
        tok = login_raw(ADMIN).json()["token"]
        ck = {"access_token": tok}
        assert requests.get(f"{API}/auth/me", cookies=ck).status_code == 200
        r = requests.post(f"{API}/admin/articles", cookies=ck, json={"title": "TEST_csrf", "category": "actualidad"})
        assert r.status_code == 401, r.text
        assert requests.post(f"{API}/admin/tv/live/stop", cookies=ck).status_code == 401
        assert requests.put(f"{API}/admin/tv/settings", cookies=ck, json={}).status_code == 401
        assert requests.delete(f"{API}/admin/users/xyz", cookies=ck).status_code == 401
        assert requests.post(f"{API}/auth/logout", cookies=ck).status_code == 401

    def test_cors_evil_origin(self):
        r = requests.get(f"{API}/home", headers={"Origin": "https://evil.com"})
        assert r.headers.get("access-control-allow-credentials", "").lower() != "true"
        p = requests.options(f"{API}/auth/login", headers={"Origin": "https://evil.com",
                                                            "Access-Control-Request-Method": "POST"})
        assert p.headers.get("access-control-allow-credentials", "").lower() != "true"

    def test_contacts_permission(self, admin, editor, roles):
        assert requests.get(f"{API}/admin/contacts", headers=admin).status_code == 200
        assert requests.get(f"{API}/admin/contacts", headers=editor).status_code == 200
        for r in ("journalist", "contributor", "producer"):
            assert requests.get(f"{API}/admin/contacts", headers=roles[r][1]).status_code == 403, r

    def test_article_scoping(self, admin, editor, roles):
        cu, ch = roles["contributor"]
        r = requests.post(f"{API}/admin/articles", headers=ch, json={"title": "TEST_contrib note", "category": "actualidad"})
        assert r.status_code in (200, 201), r.text
        own = r.json()["id"]
        CREATED_ARTICLES.append(own)
        items = requests.get(f"{API}/admin/articles", headers=ch).json()["items"]
        assert items and all(i.get("author_id") == cu["id"] for i in items)
        assert own in [i["id"] for i in items]
        ju, jh = roles["journalist"]
        jitems = requests.get(f"{API}/admin/articles", headers=jh).json()["items"]
        assert all(i.get("author_id") == ju["id"] for i in jitems)
        assert own not in [i["id"] for i in jitems]
        all_admin = requests.get(f"{API}/admin/articles", headers=admin).json()["items"]
        all_editor = requests.get(f"{API}/admin/articles", headers=editor).json()["items"]
        assert len(all_admin) > len(items) and len(all_editor) == len(all_admin)
        other = next(i["id"] for i in all_admin if i.get("author_id") != cu["id"])
        assert requests.get(f"{API}/admin/articles/{other}", headers=ch).status_code == 403
        assert requests.get(f"{API}/admin/articles/{own}", headers=ch).status_code == 200
        assert requests.get(f"{API}/admin/articles/{other}", headers=editor).status_code == 200

    def test_regex_search_escaped(self):
        t = time.time()
        r = requests.get(f"{API}/articles", params={"q": "(a+)+$"}, timeout=10)
        assert r.status_code == 200 and time.time() - t < 5
        assert r.json()["total"] == 0


# ---------------- playout ----------------
def put_settings(admin, **kw):
    s = requests.get(f"{API}/admin/tv/settings", headers=admin).json()
    body = {"rtmp_server": s.get("rtmp_server", ""), "stream_key": None,
            "youtube_channel_url": s.get("youtube_channel_url", ""), "default_hls_url": s.get("default_hls_url", ""),
            "youtube_channel_id": s.get("youtube_channel_id", ""), "playout_enabled": s.get("playout_enabled", False),
            "languages": s.get("languages", ["es"]), "subtitles_enabled": s.get("subtitles_enabled", False)}
    body.update(kw)
    r = requests.put(f"{API}/admin/tv/settings", headers=admin, json=body)
    assert r.status_code == 200, r.text
    return r.json()


def hb(token, **kw):
    body = {"mode": "recorded", "title": "TEST hb", "video_id": FILE_DEMO, "output_ok": True, "since": None}
    body.update(kw)
    return requests.post(f"{API}/tv/playout/heartbeat", headers={"X-Playout-Token": token}, json=body)


class TestPlayout:
    def test_token_admin_only(self, editor, token):
        assert requests.post(f"{API}/admin/tv/playout/token", headers=editor).status_code == 403

    def test_plan_auth(self, token):
        assert requests.get(f"{API}/tv/playout/plan").status_code == 401
        assert requests.get(f"{API}/tv/playout/plan", headers={"X-Playout-Token": "bad"}).status_code == 401
        r = requests.get(f"{API}/tv/playout/plan", headers={"X-Playout-Token": token})
        assert r.status_code == 200
        d = r.json()
        for k in ("now", "continuity", "continuity_anchor", "prefetch", "output", "enabled"):
            assert k in d, k
        assert all(v["source_type"] == "file" for v in d["continuity"] + d["prefetch"])
        ids = [v["id"] for v in d["continuity"]]
        assert FILE_DEMO in ids and YT_DEMO not in ids
        if d["now"].get("video"):
            assert d["now"]["video"]["source_type"] == "file"

    def test_plan_exclude(self, token):
        d = requests.get(f"{API}/tv/playout/plan", params={"exclude": FILE_DEMO},
                         headers={"X-Playout-Token": token}).json()
        assert FILE_DEMO not in [v["id"] for v in d["continuity"]]
        assert (d["now"].get("video") or {}).get("id") != FILE_DEMO

    def test_settings_hide_hash(self, admin, token):
        s = requests.get(f"{API}/admin/tv/settings", headers=admin).json()
        assert "playout_token_hash" not in s

    def test_heartbeat_and_status(self, admin, editor, token):
        assert requests.post(f"{API}/tv/playout/heartbeat", json={"mode": "x"}).status_code == 401
        assert hb(token).status_code == 200
        st = requests.get(f"{API}/admin/tv/playout/status", headers=editor)
        assert st.status_code == 200
        d = st.json()
        assert d["heartbeat"]["title"] == "TEST hb" and d["has_token"] is True
        assert isinstance(d["log"], list) and "online" in d
        assert requests.get(f"{API}/admin/tv/playout/status").status_code == 401

    def test_channel_mode(self, admin, token):
        put_settings(admin, playout_enabled=True, youtube_channel_id="UCtest123")
        assert hb(token, mode="live", title="TEST live hb").status_code == 200
        d = requests.get(f"{API}/tv/now").json()
        assert d.get("channel") is True and d["state"] == "live" and d["label"] == "EN DIRECTO"
        assert d["signal"]["url"] == "https://www.youtube.com/embed/live_stream?channel=UCtest123"
        assert requests.get(f"{API}/admin/tv/playout/status", headers=admin).json()["online"] is True
        hb(token, mode="recorded")
        d = requests.get(f"{API}/tv/now").json()
        assert d.get("channel") is True and d["state"] == "recorded"
        # stale heartbeat -> fallback
        old = (datetime.now(timezone.utc) - timedelta(seconds=120)).isoformat()
        mdb.tv_playout.update_one({"key": "heartbeat"}, {"$set": {"at": old}})
        d = requests.get(f"{API}/tv/now").json()
        assert not d.get("channel") and d["state"] in ("recorded", "live", "off_air", "breaking")
        # output_ok false -> fallback
        hb(token, output_ok=False)
        assert not requests.get(f"{API}/tv/now").json().get("channel")
        # disabled -> fallback
        hb(token)
        assert requests.get(f"{API}/tv/now").json().get("channel") is True
        put_settings(admin, playout_enabled=False)
        assert not requests.get(f"{API}/tv/now").json().get("channel")
        put_settings(admin, youtube_channel_id="")

    def test_live_source_playout(self, admin, editor, token):
        body = {"source_type": "playout", "title": "TEST OBS live"}
        assert requests.post(f"{API}/admin/tv/live/start", headers=editor, json=body).status_code == 403
        r = requests.post(f"{API}/admin/tv/live/start", headers=admin, json=body)
        assert r.status_code == 200, r.text
        pub = requests.get(f"{API}/tv/now").json()
        assert pub["state"] != "live" and not pub.get("channel")
        plan = requests.get(f"{API}/tv/playout/plan", headers={"X-Playout-Token": token}).json()
        assert plan["now"]["state"] == "live" and plan["now"]["signal"]["source_type"] == "playout"
        assert requests.post(f"{API}/admin/tv/live/stop", headers=admin).status_code == 200
        plan = requests.get(f"{API}/tv/playout/plan", headers={"X-Playout-Token": token}).json()
        assert plan["now"]["state"] != "live" or plan["now"].get("slot")
        # url still required for youtube
        assert requests.post(f"{API}/admin/tv/live/start", headers=admin,
                             json={"source_type": "youtube", "title": "x"}).status_code == 400
