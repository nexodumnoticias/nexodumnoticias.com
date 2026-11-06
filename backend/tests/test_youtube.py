# YouTube — Publicación automática (iteration 9): admin endpoints, article video_file, perms, regression
import os
import uuid
import xml.etree.ElementTree as ET

import pytest
import requests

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

_tok = requests.post(f"{API}/auth/login", json=ADMIN, timeout=20).json().get("token", "")
_st = requests.get(f"{API}/admin/youtube/status", headers={"Authorization": f"Bearer {_tok}"}, timeout=20).json()
# Con el canal real conectado esta suite subiría videos reales y cambiaría la configuración: se omite.
pytestmark = pytest.mark.skipif((_st.get("auth") or {}).get("state") == "connected",
                                reason="YouTube real conectado: usar tests/yt_mock_pipeline.py")


def login(creds):
    r = requests.post(f"{API}/auth/login", json=creds, timeout=20)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module")
def admin():
    return login(ADMIN)


@pytest.fixture(scope="module")
def editor():
    return login(EDITOR)


@pytest.fixture(scope="module")
def journalist(admin):
    email = f"test_journ_{uuid.uuid4().hex[:6]}@nexodum.com"
    r = requests.post(f"{API}/admin/users", headers=admin,
                      json={"email": email, "password": "Test12345!", "name": "TEST journalist", "role": "journalist"})
    assert r.status_code in (200, 201), r.text
    u = r.json().get("user", r.json())
    CREATED_USERS.append(u["id"])
    return login({"email": email, "password": "Test12345!"})


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    a = login(ADMIN)
    for aid in CREATED_ARTICLES:
        requests.delete(f"{API}/admin/articles/{aid}", headers=a)
    for uid in CREATED_USERS:
        requests.delete(f"{API}/admin/users/{uid}", headers=a)


def upload_small(h):
    data = os.urandom(50_000)
    r = requests.post(f"{API}/admin/tv/upload/init", headers=h, json={"filename": "TEST_clip.mp4", "size": len(data)})
    assert r.status_code == 200, r.text
    up = r.json()["upload_id"]
    r = requests.post(f"{API}/admin/tv/upload/chunk", headers=h, data={"upload_id": up, "index": "0"},
                      files={"file": ("chunk", data, "application/octet-stream")})
    assert r.status_code == 200, r.text
    c = requests.post(f"{API}/admin/tv/upload/complete", headers=h, json={"upload_id": up})
    assert c.status_code == 200, c.text
    return c.json()


@pytest.fixture(scope="module")
def video(admin):
    return upload_small(admin)


def art_payload(**kw):
    p = {"title": f"TEST_YT nota {uuid.uuid4().hex[:6]}", "category": "actualidad", "excerpt": "TEST", "content": [
        {"type": "p", "text": "TEST body"}], "status": "draft"}
    p.update(kw)
    return p


class TestStatusSettings:
    def test_status_auth(self, editor, journalist):
        assert requests.get(f"{API}/admin/youtube/status").status_code == 401
        assert requests.get(f"{API}/admin/youtube/status", headers=editor).status_code == 403
        assert requests.get(f"{API}/admin/youtube/status", headers=journalist).status_code == 403

    def test_status_admin(self, admin):
        r = requests.get(f"{API}/admin/youtube/status", headers=admin)
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["configured"] is False
        assert d["redirect_uri"].endswith("/api/admin/youtube/oauth/callback")
        assert d["redirect_uri"].startswith("https://")
        assert d["settings"]["auto_publish"] is False
        assert d["settings"]["default_privacy"] == "unlisted"
        assert set(d["counts"].keys()) >= {"pending", "processing", "published", "error", "review"}
        assert "refresh_token_enc" not in str(d)

    def test_auto_publish_rejected(self, admin):
        s = requests.get(f"{API}/admin/youtube/status", headers=admin).json()["settings"]
        body = {**{k: s[k] for k in ("default_privacy", "shorts_auto", "add_to_tv", "expected_channel_id")}, "auto_publish": True}
        r = requests.put(f"{API}/admin/youtube/settings", headers=admin, json=body)
        assert r.status_code == 400
        assert requests.get(f"{API}/admin/youtube/status", headers=admin).json()["settings"]["auto_publish"] is False

    def test_other_settings_save_and_restore(self, admin):
        s = requests.get(f"{API}/admin/youtube/status", headers=admin).json()["settings"]
        orig = {k: s[k] for k in ("default_privacy", "shorts_auto", "add_to_tv", "expected_channel_id")}
        r = requests.put(f"{API}/admin/youtube/settings", headers=admin,
                         json={**orig, "auto_publish": False, "default_privacy": "private", "shorts_auto": False, "add_to_tv": False})
        assert r.status_code == 200, r.text
        g = requests.get(f"{API}/admin/youtube/status", headers=admin).json()["settings"]
        assert g["default_privacy"] == "private" and g["shorts_auto"] is False and g["add_to_tv"] is False
        r = requests.put(f"{API}/admin/youtube/settings", headers=admin, json={**orig, "auto_publish": False})
        assert r.status_code == 200
        assert requests.get(f"{API}/admin/youtube/status", headers=admin).json()["settings"]["default_privacy"] == orig["default_privacy"]

    def test_bad_privacy_422(self, admin):
        r = requests.put(f"{API}/admin/youtube/settings", headers=admin, json={"default_privacy": "everyone"})
        assert r.status_code == 422

    def test_settings_editor_forbidden(self, editor):
        assert requests.put(f"{API}/admin/youtube/settings", headers=editor, json={}).status_code == 403


class TestOAuth:
    def test_connect_missing_creds(self, admin):
        r = requests.post(f"{API}/admin/youtube/connect", headers=admin)
        assert r.status_code == 400
        assert "Faltan el ID de cliente" in r.json()["detail"]

    def test_callback_bad_state(self):
        r = requests.get(f"{API}/admin/youtube/oauth/callback?state=bad", allow_redirects=False)
        assert r.status_code == 302
        assert "/redaccion-nexodum/youtube?yt=error" in r.headers["location"]

    def test_test_connection_not_connected(self, admin):
        assert requests.post(f"{API}/admin/youtube/test-connection", headers=admin).status_code == 400


class TestArticleVideoFile:
    def test_invalid_path_create(self, admin):
        r = requests.post(f"{API}/admin/articles", headers=admin, json=art_payload(video_file={"path": "invalid"}))
        assert r.status_code == 400

    def test_valid_create_update(self, admin, video):
        vf = {"path": video["path"], "url": "javascript:alert(1)", "duration": "45.7", "width": 1080, "height": 1920,
              "size": 50000, "filename": "TEST_clip.mp4", "evil": "x"}
        r = requests.post(f"{API}/admin/articles", headers=admin,
                          json=art_payload(video_file=vf, video_rights=True, video_rights_holder="TEST", video_credit="TEST cam"))
        assert r.status_code == 200, r.text
        a = r.json()
        CREATED_ARTICLES.append(a["id"])
        assert a["video_file"]["url"] == f"/api/tv/media/{video['path']}"
        assert a["video_file"]["duration"] == 45 and a["video_file"]["height"] == 1920
        assert "evil" not in a["video_file"]
        assert a["video_rights"] is True and a["video_credit"] == "TEST cam"
        # PUT invalid -> 400
        r = requests.put(f"{API}/admin/articles/{a['id']}", headers=admin, json=art_payload(title=a["title"], video_file={"path": "invalid"}))
        assert r.status_code == 400
        # PUT clear
        r = requests.put(f"{API}/admin/articles/{a['id']}", headers=admin, json=art_payload(title=a["title"], video_file={}))
        assert r.status_code == 200 and r.json()["video_file"] == {}

    def test_published_eligible(self, admin, video):
        vf = {"path": video["path"], "duration": 60, "width": 1080, "height": 1920, "size": 50000}
        r = requests.post(f"{API}/admin/articles", headers=admin, json=art_payload(video_file=vf, video_rights=True, status="published"))
        assert r.status_code == 200, r.text
        aid = r.json()["id"]
        CREATED_ARTICLES.append(aid)
        # not-rights article
        r2 = requests.post(f"{API}/admin/articles", headers=admin, json=art_payload(video_file=vf, video_rights=False, status="published"))
        CREATED_ARTICLES.append(r2.json()["id"])
        items = requests.get(f"{API}/admin/youtube/eligible", headers=admin).json()["items"]
        ids = {i["id"]: i for i in items}
        assert aid in ids and ids[aid]["is_short"] is True
        assert r2.json()["id"] not in ids
        for i in items:
            assert i["video_file"].get("path")
        # no job created because auto_publish is off
        jobs = requests.get(f"{API}/admin/youtube/jobs", headers=admin).json()["items"]
        assert not any(j["article_id"] == aid for j in jobs)
        assert requests.post(f"{API}/admin/youtube/test-upload/{aid}", headers=admin).status_code == 400
        assert requests.post(f"{API}/admin/youtube/publish/{aid}", headers=admin).status_code == 400
        assert requests.post(f"{API}/admin/youtube/test-upload/nonexistent", headers=admin).status_code == 404

    def test_demo_article_eligible(self, admin):
        items = requests.get(f"{API}/admin/youtube/eligible", headers=admin).json()["items"]
        demo = [i for i in items if i["title"].startswith("PRUEBA YT")]
        assert demo, "demo article not in eligible"
        assert demo[0]["is_short"] is True


class TestPerms:
    def test_journalist_upload_ok_but_not_tv_prepare(self, journalist):
        v = upload_small(journalist)
        assert v["url"].startswith("/api/tv/media/")
        r = requests.post(f"{API}/admin/tv/videos", headers=journalist, json={"title": "TEST x", "source_type": "file", "url": v["url"]})
        assert r.status_code == 403
        assert requests.get(f"{API}/admin/youtube/eligible", headers=journalist).status_code == 403


class TestRegression:
    def test_public_articles(self):
        r = requests.get(f"{API}/articles")
        assert r.status_code == 200
        d = r.json()
        items = d if isinstance(d, list) else d.get("items", d.get("articles", []))
        assert len(items) > 0

    def test_rss(self):
        r = requests.get(f"{API}/rss.xml")
        assert r.status_code == 200
        root = ET.fromstring(r.content)
        assert root.tag == "rss" and len(root.findall("./channel/item")) > 0

    def test_tv_now(self):
        r = requests.get(f"{API}/tv/now")
        assert r.status_code == 200 and isinstance(r.json(), dict)
