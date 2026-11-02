# NEXODUM TV backend regression tests (iteration 7)
import os
import time
import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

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
TZ = ZoneInfo("America/Argentina/Buenos_Aires")
ADMIN = {"email": "admin@nexodum.com", "password": "Martina2013"}
EDITOR = {"email": "editor@nexodum.com", "password": "editor123"}
CREATED = {"programs": [], "videos": [], "slots": []}
CREATED_USERS = []


def login(creds):
    r = requests.post(f"{API}/auth/login", json=creds, timeout=20)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="session")
def admin():
    return login(ADMIN)


@pytest.fixture(scope="session")
def editor(admin):
    try:
        return login(EDITOR)
    except AssertionError:
        r = requests.post(f"{API}/admin/users", headers=admin,
                          json={"email": EDITOR["email"], "password": EDITOR["password"], "name": "Editor", "role": "editor"})
        assert r.status_code in (200, 201), r.text
        return login(EDITOR)


def _mk_user(admin, role):
    email = f"test_{role}_{uuid.uuid4().hex[:6]}@nexodum.com"
    r = requests.post(f"{API}/admin/users", headers=admin,
                      json={"email": email, "password": "Test12345!", "name": f"TEST {role}", "role": role})
    assert r.status_code in (200, 201), r.text
    u = r.json().get("user", r.json())
    CREATED_USERS.append(u["id"])
    return u, login({"email": email, "password": "Test12345!"})


@pytest.fixture(scope="session")
def producer(admin):
    return _mk_user(admin, "producer")


@pytest.fixture(scope="session")
def contributor(admin):
    return _mk_user(admin, "contributor")


@pytest.fixture(scope="session", autouse=True)
def cleanup():
    yield
    a = login(ADMIN)
    for kind in ("slots", "videos", "programs"):
        for i in CREATED[kind]:
            requests.delete(f"{API}/admin/tv/{kind}/{i}", headers=a)
    requests.post(f"{API}/admin/tv/live/stop", headers=a)
    requests.post(f"{API}/admin/tv/breaking/stop", headers=a)
    for uid in CREATED_USERS:
        requests.delete(f"{API}/admin/users/{uid}", headers=a)


def create(h, kind, payload, submit=False):
    r = requests.post(f"{API}/admin/tv/{kind}" + ("?submit=1" if submit else ""), headers=h, json=payload)
    if r.status_code == 200:
        CREATED[kind].append(r.json()["id"])
    return r


# ---- public endpoints ----
class TestPublic:
    def test_now_shape(self):
        d = requests.get(f"{API}/tv/now").json()
        assert d["state"] in ("off_air", "recorded", "live", "breaking")
        assert d["timezone"] == "America/Argentina/Buenos_Aires"
        assert d["label"]

    def test_continuity_synchronized(self):
        d1 = requests.get(f"{API}/tv/now").json()
        if not d1.get("continuity"):
            pytest.skip("not in continuity")
        assert d1["label"] == "PROGRAMACIÓN GRABADA"
        time.sleep(4)
        d2 = requests.get(f"{API}/tv/now").json()
        if d2["video"]["id"] == d1["video"]["id"]:
            diff = d2["offset_sec"] - d1["offset_sec"]
            assert 3 <= diff <= 6, diff

    def test_programs_seeded(self):
        items = requests.get(f"{API}/tv/programs").json()["items"]
        assert len(items) >= 6
        assert all("_id" not in p for p in items)

    def test_schedule_and_videos(self):
        s = requests.get(f"{API}/tv/schedule").json()
        assert "week_start" in s and isinstance(s["items"], list)
        v = requests.get(f"{API}/tv/videos").json()["items"]
        assert any("Big Buck Bunny" in x["title"] for x in v)


# ---- approval workflow ----
class TestWorkflow:
    def test_admin_created_is_approved(self, admin):
        r = create(admin, "programs", {"name": "TEST_Prog admin", "genre": "informe"})
        assert r.status_code == 200 and r.json()["status"] == "approved"

    def test_editor_draft_pending_and_approve(self, admin, editor):
        r = create(editor, "programs", {"name": "TEST_Prog editor"})
        assert r.status_code == 200 and r.json()["status"] == "draft"
        pid = r.json()["id"]
        r2 = create(editor, "programs", {"name": "TEST_Prog editor sub"}, submit=True)
        assert r2.json()["status"] == "pending"
        # editor cannot approve
        assert requests.post(f"{API}/admin/tv/programs/{pid}/approve", headers=editor).status_code == 403
        assert requests.post(f"{API}/admin/tv/programs/{pid}/submit", headers=editor).json()["status"] == "pending"
        pend = requests.get(f"{API}/admin/tv/pending", headers=admin).json()
        assert pid in [p["id"] for p in pend["programs"]]
        assert requests.post(f"{API}/admin/tv/programs/{pid}/approve", headers=admin).status_code == 200
        names = [p["name"] for p in requests.get(f"{API}/tv/programs").json()["items"]]
        assert "TEST_Prog editor" in names
        # editor edit of approved -> pending
        u = requests.put(f"{API}/admin/tv/programs/{pid}", headers=editor, json={"name": "TEST_Prog editor v2"})
        assert u.status_code == 200 and u.json()["status"] == "pending"
        # reject with note
        rj = requests.post(f"{API}/admin/tv/programs/{pid}/reject", headers=admin, json={"note": "Falta info"})
        assert rj.status_code == 200
        items = requests.get(f"{API}/admin/tv/programs", headers=admin).json()["items"]
        it = next(i for i in items if i["id"] == pid)
        assert it["status"] == "rejected" and it["review_note"] == "Falta info"

    def test_audit_logged(self, admin, editor):
        items = requests.get(f"{API}/admin/tv/audit", headers=editor).json()["items"]
        actions = {i["action"] for i in items[:50]}
        assert {"crear", "aprobar", "rechazar"} <= actions

    def test_producer_permissions(self, admin, producer):
        u, h = producer
        r = create(h, "programs", {"name": "TEST_Prog producer"})
        assert r.status_code == 200 and r.json()["status"] == "draft"
        pid = r.json()["id"]
        assert requests.post(f"{API}/admin/tv/programs/{pid}/approve", headers=h).status_code == 403
        assert requests.post(f"{API}/admin/tv/live/start", headers=h,
                             json={"url": "https://youtu.be/aqz-KE-bpKQ"}).status_code == 403
        assert requests.get(f"{API}/admin/tv/settings", headers=h).status_code == 403
        assert requests.get(f"{API}/admin/tv/pending", headers=h).status_code == 403

    def test_contributor_scoped_view(self, admin, contributor):
        u, h = contributor
        r = create(admin, "programs", {"name": "TEST_Prog assigned", "assigned_to": [u["id"]]})
        items = requests.get(f"{API}/admin/tv/programs", headers=h).json()["items"]
        assert [i["id"] for i in items] == [r.json()["id"]]
        assert create(h, "programs", {"name": "TEST_x"}).status_code == 403


# ---- slots & state priority ----
class TestSlotsAndSignals:
    def test_slot_validation(self, admin):
        assert create(admin, "slots", {"kind": "vod", "start": "25:00", "video_id": "x"}).status_code == 400
        assert create(admin, "slots", {"kind": "vod", "start": "10:00"}).status_code == 400
        assert create(admin, "slots", {"kind": "vod", "start": "10:00", "weekday": 9, "video_id": "x"}).status_code == 400

    def test_video_validation(self, admin):
        assert create(admin, "videos", {"title": "TEST_v", "url": "u", "in_continuity": True}).status_code == 400
        assert create(admin, "videos", {"title": "TEST_v", "url": "u", "origin": "TN"}).status_code == 400

    def test_vod_slot_now_recorded(self, admin):
        v = create(admin, "videos", {"title": "TEST_Video slot", "url": "https://youtu.be/aqz-KE-bpKQ",
                                      "duration_sec": 7200, "in_library": False})
        assert v.status_code == 200
        now = datetime.now(TZ)
        st = now - timedelta(minutes=3)
        if st.date() != now.date():
            pytest.skip("midnight boundary")
        s = create(admin, "slots", {"kind": "vod", "weekday": st.weekday(), "start": st.strftime("%H:%M"),
                                    "duration_min": 30, "video_id": v.json()["id"], "title": "TEST_Slot"})
        assert s.status_code == 200, s.text
        d = requests.get(f"{API}/tv/now").json()
        assert d["state"] == "recorded" and d["label"] == "PROGRAMACIÓN GRABADA"
        assert d["slot"]["slot_id"] == s.json()["id"] and not d.get("continuity")
        expected = int((datetime.now(TZ) - st.replace(second=0, microsecond=0)).total_seconds())
        assert abs(d["offset_sec"] - expected) <= 5
        sch = requests.get(f"{API}/tv/schedule").json()["items"]
        assert s.json()["id"] in [i["slot_id"] for i in sch]
        # live > slot
        r = requests.post(f"{API}/admin/tv/live/start", headers=admin,
                          json={"source_type": "youtube", "url": "https://youtu.be/aqz-KE-bpKQ", "title": "TEST live", "origin": ""})
        assert r.status_code == 200
        d = requests.get(f"{API}/tv/now").json()
        assert d["state"] == "live" and d["label"] == "EN DIRECTO" and d["signal"]["title"] == "TEST live"
        # breaking > live
        requests.post(f"{API}/admin/tv/breaking/start", headers=admin,
                      json={"source_type": "youtube", "url": "https://youtu.be/aqz-KE-bpKQ", "title": "TEST breaking"})
        assert requests.get(f"{API}/tv/now").json()["state"] == "breaking"
        requests.post(f"{API}/admin/tv/breaking/stop", headers=admin)
        assert requests.get(f"{API}/tv/now").json()["state"] == "live"
        requests.post(f"{API}/admin/tv/live/stop", headers=admin)
        assert requests.get(f"{API}/tv/now").json()["slot"]["slot_id"] == s.json()["id"]

    def test_live_validation_and_editor_forbidden(self, admin, editor):
        assert requests.post(f"{API}/admin/tv/live/start", headers=editor,
                             json={"url": "https://youtu.be/x"}).status_code == 403
        assert requests.post(f"{API}/admin/tv/breaking/start", headers=editor,
                             json={"url": "https://youtu.be/x"}).status_code == 403
        assert requests.post(f"{API}/admin/tv/live/start", headers=admin, json={"url": ""}).status_code == 400
        assert requests.post(f"{API}/admin/tv/live/start", headers=admin,
                             json={"source_type": "rtmp", "url": "x"}).status_code == 400


# ---- technical settings ----
class TestSettings:
    def test_stream_key_masking(self, admin, editor):
        assert requests.get(f"{API}/admin/tv/settings", headers=editor).status_code == 403
        orig = requests.post(f"{API}/admin/tv/settings/reveal-key", headers=admin).json()["stream_key"]
        cur = requests.get(f"{API}/admin/tv/settings", headers=admin).json()
        base = {k: cur[k] for k in ("rtmp_server", "youtube_channel_url", "default_hls_url", "languages", "subtitles_enabled")}
        r = requests.put(f"{API}/admin/tv/settings", headers=admin, json={**base, "stream_key": "TEST-abcd-1234"})
        assert r.status_code == 200 and r.json()["stream_key"].endswith("1234") and "TEST" not in r.json()["stream_key"]
        requests.put(f"{API}/admin/tv/settings", headers=admin, json={**base, "stream_key": r.json()["stream_key"]})
        assert requests.post(f"{API}/admin/tv/settings/reveal-key", headers=admin).json()["stream_key"] == "TEST-abcd-1234"
        # restore
        requests.put(f"{API}/admin/tv/settings", headers=admin, json={**base, "stream_key": orig})
        assert requests.post(f"{API}/admin/tv/settings/reveal-key", headers=admin).json()["stream_key"] == orig


# ---- chunked upload + range ----
class TestUpload:
    def test_reject_bad_format(self, admin):
        r = requests.post(f"{API}/admin/tv/upload/init", headers=admin, json={"filename": "a.avi", "size": 10})
        assert r.status_code == 400

    def test_chunked_upload_and_range(self, admin):
        data = os.urandom(300_000)
        up = requests.post(f"{API}/admin/tv/upload/init", headers=admin,
                           json={"filename": "TEST_clip.mp4", "size": len(data)}).json()["upload_id"]
        for i, off in enumerate(range(0, len(data), 150_000)):
            r = requests.post(f"{API}/admin/tv/upload/chunk", headers=admin,
                              data={"upload_id": up, "index": str(i)},
                              files={"file": ("chunk", data[off:off + 150_000], "application/octet-stream")})
            assert r.status_code == 200 and r.json()["next_index"] == i + 1
        c = requests.post(f"{API}/admin/tv/upload/complete", headers=admin, json={"upload_id": up})
        assert c.status_code == 200, c.text
        url = c.json()["url"]
        assert url.startswith("/api/tv/media/")
        full = requests.get(f"{BASE_URL}{url}")
        assert full.status_code == 200 and full.content == data
        rg = requests.get(f"{BASE_URL}{url}", headers={"Range": "bytes=100-199"})
        assert rg.status_code == 206 and rg.content == data[100:200]
        assert rg.headers["Content-Range"] == f"bytes 100-199/{len(data)}"
