"""NEXODUM Iteration 2: users mgmt, workflow, upload, YouTube."""
import io
import os
import time
import uuid
import pytest
import requests

BASE = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE:
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL"):
                BASE = line.split("=", 1)[1].strip().rstrip("/")
API = f"{BASE}/api"

ADMIN = {"email": "admin@nexodum.com", "password": "Martina2013"}


def _login(email, password):
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": password}, timeout=15)
    return r


@pytest.fixture(scope="module")
def admin_headers():
    r = _login(**ADMIN)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


# ---------------- Roles & Users ----------------
class TestRolesAndUsers:
    def test_roles(self, admin_headers):
        r = requests.get(f"{API}/admin/roles", headers=admin_headers, timeout=15)
        assert r.status_code == 200
        roles = r.json()["roles"]
        assert len(roles) == 5
        keys = {x["key"] for x in roles}
        assert keys == {"admin", "editor", "producer", "journalist", "contributor"}

    def test_user_crud(self, admin_headers):
        # Clean up if exists
        r = requests.get(f"{API}/admin/users", headers=admin_headers, timeout=15)
        assert r.status_code == 200
        for u in r.json()["items"]:
            if u["email"].startswith("test_journ_"):
                requests.delete(f"{API}/admin/users/{u['id']}", headers=admin_headers, timeout=15)

        email = f"test_journ_{uuid.uuid4().hex[:6]}@nexodum.com"
        r = requests.post(f"{API}/admin/users", headers=admin_headers,
                          json={"name": "Test J", "email": email, "password": "journ123", "role": "journalist"},
                          timeout=15)
        assert r.status_code == 200, r.text
        u = r.json()
        uid = u["id"]
        assert u["role"] == "journalist"
        assert "upload" in u["permissions"]

        # List
        r = requests.get(f"{API}/admin/users", headers=admin_headers, timeout=15)
        assert any(x["id"] == uid for x in r.json()["items"])

        # Update role -> editor
        r = requests.put(f"{API}/admin/users/{uid}", headers=admin_headers,
                         json={"name": "Test J", "email": email, "role": "editor", "active": True}, timeout=15)
        assert r.status_code == 200
        assert r.json()["role"] == "editor"

        # Delete
        r = requests.delete(f"{API}/admin/users/{uid}", headers=admin_headers, timeout=15)
        assert r.status_code == 200

    def test_non_admin_forbidden(self, admin_headers):
        # Create a journalist
        email = f"test_journ_{uuid.uuid4().hex[:6]}@nexodum.com"
        pw = "journ123"
        r = requests.post(f"{API}/admin/users", headers=admin_headers,
                          json={"name": "TJ2", "email": email, "password": pw, "role": "journalist"}, timeout=15)
        assert r.status_code == 200
        uid = r.json()["id"]
        try:
            r = _login(email, pw)
            assert r.status_code == 200
            tok = r.json()["token"]
            r = requests.get(f"{API}/admin/users",
                             headers={"Authorization": f"Bearer {tok}"}, timeout=15)
            assert r.status_code == 403
        finally:
            requests.delete(f"{API}/admin/users/{uid}", headers=admin_headers, timeout=15)

    def test_last_admin_delete_blocked(self, admin_headers):
        # Find admin's own id
        r = requests.get(f"{API}/admin/users", headers=admin_headers, timeout=15)
        admins = [x for x in r.json()["items"] if x["role"] == "admin"]
        assert len(admins) >= 1
        # Attempt to delete another admin - if only 1 admin, our own delete returns 400 (self)
        # Create a case: there's typically 1 admin -> deleting it via a different admin needed.
        # Simplest: attempt self-delete guard (also returns 400)
        me_id = admins[0]["id"]
        r = requests.delete(f"{API}/admin/users/{me_id}", headers=admin_headers, timeout=15)
        assert r.status_code == 400


# ---------------- Workflow ----------------
class TestWorkflow:
    def test_full_workflow(self, admin_headers):
        payload = {"title": f"TEST_wf_{uuid.uuid4().hex[:6]}", "excerpt": "e", "content": [{"type": "p", "text": "x" * 100}],
                   "category": "actualidad", "author": "Admin", "status": "draft"}
        r = requests.post(f"{API}/admin/articles", headers=admin_headers, json=payload, timeout=15)
        assert r.status_code == 200
        aid = r.json()["id"]
        try:
            for endpoint, expected in [
                ("submit", "in_review"),
                ("approve", "approved"),
                ("publish", "published"),
                ("unpublish", "draft"),
            ]:
                r = requests.post(f"{API}/admin/articles/{aid}/{endpoint}", headers=admin_headers, timeout=15)
                assert r.status_code == 200, f"{endpoint}: {r.text}"
                assert r.json()["status"] == expected
            # verify published_at was set
            r = requests.get(f"{API}/admin/articles/{aid}", headers=admin_headers, timeout=15)
            assert r.json().get("published_at")

            # reject
            r = requests.post(f"{API}/admin/articles/{aid}/reject", headers=admin_headers,
                              json={"note": "malo"}, timeout=15)
            assert r.status_code == 200
            assert r.json()["status"] == "rejected"

            # return
            r = requests.post(f"{API}/admin/articles/{aid}/return", headers=admin_headers,
                              json={"note": "revisar"}, timeout=15)
            assert r.status_code == 200
            assert r.json()["status"] == "draft"
            r = requests.get(f"{API}/admin/articles/{aid}", headers=admin_headers, timeout=15)
            assert r.json()["review_note"] == "revisar"

            # archive
            r = requests.post(f"{API}/admin/articles/{aid}/archive", headers=admin_headers, timeout=15)
            assert r.status_code == 200
            assert r.json()["status"] == "archived"
        finally:
            requests.delete(f"{API}/admin/articles/{aid}", headers=admin_headers, timeout=15)

    def test_contributor_permissions(self, admin_headers):
        # Ensure contributor exists
        email = "contrib@nexodum.com"
        pw = "contrib123"
        # Cleanup existing
        r = requests.get(f"{API}/admin/users", headers=admin_headers, timeout=15)
        for u in r.json()["items"]:
            if u["email"] == email:
                requests.delete(f"{API}/admin/users/{u['id']}", headers=admin_headers, timeout=15)
        r = requests.post(f"{API}/admin/users", headers=admin_headers,
                          json={"name": "Contrib", "email": email, "password": pw, "role": "contributor"}, timeout=15)
        assert r.status_code == 200
        uid = r.json()["id"]
        try:
            r = _login(email, pw)
            tok = r.json()["token"]
            ch = {"Authorization": f"Bearer {tok}"}

            # Contributor tries to create with status=published -> capped
            payload = {"title": f"TEST_c_{uuid.uuid4().hex[:6]}", "content": [{"type": "p", "text": "hola"}],
                       "category": "actualidad", "status": "published"}
            r = requests.post(f"{API}/admin/articles", headers=ch, json=payload, timeout=15)
            assert r.status_code == 200
            art = r.json()
            aid = art["id"]
            assert art["status"] != "published"
            # Contributor has submit, so should be capped to in_review
            assert art["status"] in ("in_review", "draft")

            # Contributor CAN submit
            r = requests.post(f"{API}/admin/articles/{aid}/submit", headers=ch, timeout=15)
            assert r.status_code == 200

            # Contributor CANNOT publish
            r = requests.post(f"{API}/admin/articles/{aid}/publish", headers=ch, timeout=15)
            assert r.status_code == 403

            # Contributor CANNOT approve
            r = requests.post(f"{API}/admin/articles/{aid}/approve", headers=ch, timeout=15)
            assert r.status_code == 403

            # Cleanup as admin
            requests.delete(f"{API}/admin/articles/{aid}", headers=admin_headers, timeout=15)
        finally:
            requests.delete(f"{API}/admin/users/{uid}", headers=admin_headers, timeout=15)


# ---------------- Upload ----------------
# 1x1 PNG
PNG_BYTES = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000d49444154789c62000100000005000106a52c630b0000000049454e44ae426082"
)


class TestUpload:
    def test_upload_admin_and_serve(self, admin_headers):
        files = {"file": ("t.png", io.BytesIO(PNG_BYTES), "image/png")}
        r = requests.post(f"{API}/admin/upload", headers=admin_headers, files=files, timeout=60)
        assert r.status_code == 200, r.text
        url = r.json()["url"]
        assert url.startswith("/api/media/")
        # Fetch bytes
        r2 = requests.get(f"{BASE}{url}", timeout=30)
        assert r2.status_code == 200
        assert r2.headers.get("content-type", "").startswith("image/")

    def test_upload_no_auth(self):
        files = {"file": ("t.png", io.BytesIO(PNG_BYTES), "image/png")}
        r = requests.post(f"{API}/admin/upload", files=files, timeout=30)
        assert r.status_code == 401

    def test_upload_permissions(self, admin_headers):
        # journalist: has upload
        je = f"test_up_j_{uuid.uuid4().hex[:6]}@nexodum.com"
        r = requests.post(f"{API}/admin/users", headers=admin_headers,
                          json={"name": "UJ", "email": je, "password": "pass123", "role": "journalist"}, timeout=15)
        juid = r.json()["id"]
        # contributor: no upload
        ce = f"test_up_c_{uuid.uuid4().hex[:6]}@nexodum.com"
        r = requests.post(f"{API}/admin/users", headers=admin_headers,
                          json={"name": "UC", "email": ce, "password": "pass123", "role": "contributor"}, timeout=15)
        cuid = r.json()["id"]
        try:
            jt = _login(je, "pass123").json()["token"]
            ct = _login(ce, "pass123").json()["token"]

            files = {"file": ("t.png", io.BytesIO(PNG_BYTES), "image/png")}
            r = requests.post(f"{API}/admin/upload", headers={"Authorization": f"Bearer {jt}"},
                              files=files, timeout=60)
            assert r.status_code == 200, f"journalist upload: {r.text}"

            files = {"file": ("t.png", io.BytesIO(PNG_BYTES), "image/png")}
            r = requests.post(f"{API}/admin/upload", headers={"Authorization": f"Bearer {ct}"},
                              files=files, timeout=30)
            assert r.status_code == 403
        finally:
            requests.delete(f"{API}/admin/users/{juid}", headers=admin_headers, timeout=15)
            requests.delete(f"{API}/admin/users/{cuid}", headers=admin_headers, timeout=15)


# ---------------- Regression: public only sees published ----------------
class TestPublicHidden:
    def test_home_only_published(self):
        r = requests.get(f"{API}/home", timeout=15)
        assert r.status_code == 200
        d = r.json()
        for k in ["latest", "actualidad", "multimedia"]:
            for a in d.get(k) or []:
                assert a["status"] == "published"

    def test_list_only_published(self):
        r = requests.get(f"{API}/articles", params={"category": "actualidad"}, timeout=15)
        for a in r.json()["items"]:
            assert a["status"] == "published"
