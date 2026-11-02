"""NEXODUM backend API tests (pytest)."""
import os
import pytest
import requests

BASE = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE:
    # Read frontend/.env
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL"):
                BASE = line.split("=", 1)[1].strip().rstrip("/")

API = f"{BASE}/api"
ADMIN_EMAIL = "admin@nexodum.com"
ADMIN_PASSWORD = "Martina2013"


# ---------- Fixtures ----------
@pytest.fixture(scope="session")
def s():
    return requests.Session()


@pytest.fixture(scope="session")
def token(s):
    r = s.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}, timeout=15)
    assert r.status_code == 200, r.text
    data = r.json()
    assert "token" in data and "user" in data
    assert data["user"]["role"] == "admin"
    assert len(data["user"]["permissions"]) == 17  # +read_contacts (iteration 8)
    for p in ["manage_users", "upload", "approve", "archive"]:
        assert p in data["user"]["permissions"]
    return data["token"]


@pytest.fixture(scope="session")
def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


# ---------- Public content ----------
class TestHome:
    def test_home_structure(self, s):
        r = s.get(f"{API}/home", timeout=15)
        assert r.status_code == 200
        d = r.json()
        for k in ["hero", "secondary", "latest", "actualidad", "culturas", "historias",
                  "sociedad", "mundo", "especiales", "multimedia", "opinion"]:
            assert k in d, f"missing {k}"
        assert d["hero"] is not None
        assert len(d["latest"]) >= 1


class TestArticles:
    @pytest.mark.parametrize("cat,min_count", [
        ("actualidad", 6), ("culturas", 6), ("historias", 6),
        ("sociedad", 6), ("mundo", 6), ("especiales", 6),
        ("multimedia", 6), ("opinion", 6),
    ])
    def test_category(self, s, cat, min_count):
        r = s.get(f"{API}/articles", params={"category": cat}, timeout=15)
        assert r.status_code == 200
        d = r.json()
        assert d["total"] >= min_count, f"{cat} has only {d['total']}"
        for it in d["items"]:
            assert it["category"] == cat

    def test_search(self, s):
        r = s.get(f"{API}/articles", params={"q": "comunidad"}, timeout=15)
        assert r.status_code == 200
        d = r.json()
        assert d["total"] >= 1
        assert len(d["items"]) >= 1

    def test_article_detail(self, s):
        # Get any slug from culturas
        r = s.get(f"{API}/articles", params={"category": "culturas"}, timeout=15)
        slug = r.json()["items"][0]["slug"]
        r2 = s.get(f"{API}/articles/{slug}", timeout=15)
        assert r2.status_code == 200
        d = r2.json()
        assert d["article"]["slug"] == slug
        assert "related" in d and "latest" in d
        assert isinstance(d["related"], list)

    def test_article_404(self, s):
        r = s.get(f"{API}/articles/does-not-exist-slug-xyz", timeout=15)
        assert r.status_code == 404


# ---------- Auth ----------
class TestAuth:
    def test_login_bad_password(self, s):
        r = s.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": "wrong"}, timeout=15)
        assert r.status_code == 401

    def test_me_no_token(self, s):
        # Use a raw session (no cookies from login)
        rs = requests.Session()
        r = rs.get(f"{API}/auth/me", timeout=15)
        assert r.status_code == 401

    def test_me_with_token(self, auth_headers):
        r = requests.get(f"{API}/auth/me", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        d = r.json()
        assert d["email"] == ADMIN_EMAIL
        assert d["role"] == "admin"
        assert len(d["permissions"]) == 17


# ---------- Admin protected ----------
class TestAdminProtection:
    def test_admin_articles_unauth(self):
        r = requests.get(f"{API}/admin/articles", timeout=15)
        assert r.status_code == 401

    def test_admin_stats_unauth(self):
        r = requests.get(f"{API}/admin/stats", timeout=15)
        assert r.status_code == 401

    def test_admin_articles_auth(self, auth_headers):
        r = requests.get(f"{API}/admin/articles", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        assert "items" in r.json()

    def test_admin_stats_auth(self, auth_headers):
        r = requests.get(f"{API}/admin/stats", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        d = r.json()
        for k in ["total", "published", "drafts", "contacts"]:
            assert k in d


# ---------- CMS CRUD ----------
class TestCMSCrud:
    def test_full_lifecycle(self, auth_headers):
        # Create draft
        payload = {
            "title": "TEST_ Nota automatizada NEXODUM",
            "subtitle": "sub",
            "excerpt": "ex",
            "content": [{"type": "p", "text": "Contenido de prueba " * 20}],
            "category": "actualidad",
            "author": "Test",
            "tags": ["test"],
            "status": "draft",
        }
        r = requests.post(f"{API}/admin/articles", headers=auth_headers, json=payload, timeout=15)
        assert r.status_code == 200, r.text
        art = r.json()
        aid = art["id"]
        assert art["status"] == "draft"
        assert art["slug"]

        # Update
        payload["subtitle"] = "sub updated"
        r = requests.put(f"{API}/admin/articles/{aid}", headers=auth_headers, json=payload, timeout=15)
        assert r.status_code == 200
        assert r.json()["subtitle"] == "sub updated"

        # Publish
        r = requests.post(f"{API}/admin/articles/{aid}/publish", headers=auth_headers, timeout=15)
        assert r.status_code == 200

        # Verify via public GET (published)
        r = requests.get(f"{API}/articles/{art['slug']}", timeout=15)
        assert r.status_code == 200

        # Unpublish
        r = requests.post(f"{API}/admin/articles/{aid}/unpublish", headers=auth_headers, timeout=15)
        assert r.status_code == 200

        # Delete
        r = requests.delete(f"{API}/admin/articles/{aid}", headers=auth_headers, timeout=15)
        assert r.status_code == 200

        # Verify deleted
        r = requests.get(f"{API}/admin/articles/{aid}", headers=auth_headers, timeout=15)
        assert r.status_code == 404


# ---------- Contact ----------
class TestContact:
    def test_contact_missing_privacy(self, s):
        body = {"nombre": "Test", "email": "t@t.com", "asunto": "a",
                "motivo": "general", "mensaje": "hola", "acepta_privacidad": False}
        r = s.post(f"{API}/contact", json=body, timeout=15)
        assert r.status_code == 400

    def test_contact_ok_then_admin_lists(self, auth_headers):
        body = {"nombre": "TEST_ Auto", "email": "test-auto@nexodum.com",
                "asunto": "TEST_ asunto auto", "motivo": "general",
                "mensaje": "Mensaje de prueba automatizado", "acepta_privacidad": True}
        r = requests.post(f"{API}/contact", json=body, timeout=15)
        assert r.status_code == 200
        r2 = requests.get(f"{API}/admin/contacts", headers=auth_headers, timeout=15)
        assert r2.status_code == 200
        items = r2.json()["items"]
        assert any(c["asunto"] == "TEST_ asunto auto" for c in items)
