"""
Iteration 3: Verify admin-seed idempotency bugfix.
- Admin password change via /api/admin/users must survive a backend restart.
- Login rejects active=False users.
- db.settings has admin_reset_marker.
- Public endpoints still work.
"""
import os
import time
import subprocess
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/") or "http://localhost:8001"
ADMIN_EMAIL = "admin@nexodum.com"
ADMIN_PW = "Martina2013"
NEW_PW = "NuevaClave123"


def _login(email, password):
    return requests.post(f"{BASE_URL}/api/auth/login",
                         json={"email": email, "password": password}, timeout=15)


def _list_users(headers):
    r = requests.get(f"{BASE_URL}/api/admin/users", headers=headers, timeout=10)
    r.raise_for_status()
    data = r.json()
    return data.get("items", data) if isinstance(data, dict) else data


def _restart_backend():
    subprocess.run(["sudo", "supervisorctl", "restart", "backend"],
                   check=True, capture_output=True)
    # wait for backend to come back
    deadline = time.time() + 30
    while time.time() < deadline:
        try:
            r = requests.get(f"{BASE_URL}/api/home", timeout=3)
            if r.status_code == 200:
                return
        except Exception:
            pass
        time.sleep(1)
    raise RuntimeError("Backend did not come back up after restart")


@pytest.fixture(scope="module")
def admin_token():
    r = _login(ADMIN_EMAIL, ADMIN_PW)
    assert r.status_code == 200, f"admin login failed: {r.status_code} {r.text}"
    data = r.json()
    assert data["user"]["role"] == "admin"
    return data["token"]


# ---------- 1. Regression: admin auth ----------
def test_admin_login_ok():
    r = _login(ADMIN_EMAIL, ADMIN_PW)
    assert r.status_code == 200
    body = r.json()
    assert "token" in body and body["user"]["email"] == ADMIN_EMAIL
    assert body["user"]["role"] == "admin"


def test_admin_login_wrong_password():
    r = _login(ADMIN_EMAIL, "definitely-wrong-pw")
    assert r.status_code == 401


def test_auth_me_with_bearer(admin_token):
    r = requests.get(f"{BASE_URL}/api/auth/me",
                     headers={"Authorization": f"Bearer {admin_token}"}, timeout=10)
    assert r.status_code == 200
    assert r.json()["email"] == ADMIN_EMAIL


# ---------- 2. Admin has active=true ----------
def test_admin_is_active(admin_token):
    users = _list_users({"Authorization": f"Bearer {admin_token}"})
    admin = next((u for u in users if u["email"] == ADMIN_EMAIL), None)
    assert admin is not None
    assert admin.get("active") is True


# ---------- 3. Inactive user cannot login ----------
def test_inactive_user_rejected(admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}
    email = "test_inactive_user@nexodum.com"
    pw = "TestPass123"
    # cleanup if present
    users = _list_users(headers)
    for u in users:
        if u["email"] == email:
            requests.delete(f"{BASE_URL}/api/admin/users/{u['id']}", headers=headers)

    payload = {"name": "Inactive Test", "email": email, "role": "contributor",
               "password": pw, "active": False}
    r = requests.post(f"{BASE_URL}/api/admin/users", headers=headers, json=payload, timeout=10)
    assert r.status_code in (200, 201), r.text
    uid = r.json()["id"]

    try:
        # login should be rejected
        rl = _login(email, pw)
        assert rl.status_code == 401
        assert "inactiv" in rl.text.lower()
    finally:
        d = requests.delete(f"{BASE_URL}/api/admin/users/{uid}", headers=headers)
        assert d.status_code in (200, 204)


# ---------- 4. Reset marker present ----------
def test_admin_reset_marker_exists():
    # Query via mongo directly (no admin endpoint exposes settings)
    import pymongo
    mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
    db_name = os.environ.get("DB_NAME", "test_database")
    client = pymongo.MongoClient(mongo_url)
    doc = client[db_name].settings.find_one({"key": "admin_reset_marker"})
    assert doc is not None, "admin_reset_marker missing in db.settings"
    assert doc.get("value") == "Martina2013"
    client.close()


# ---------- 5. CORE BUG: idempotency across restart ----------
def test_ui_password_change_survives_restart(admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}
    users = _list_users(headers)
    admin = next(u for u in users if u["email"] == ADMIN_EMAIL)
    admin_id = admin["id"]

    # Change password via CMS
    upd = {"name": admin.get("name", "Administrador NEXODUM"),
           "email": ADMIN_EMAIL, "role": "admin", "active": True,
           "password": NEW_PW}
    r = requests.put(f"{BASE_URL}/api/admin/users/{admin_id}",
                     headers=headers, json=upd, timeout=15)
    assert r.status_code == 200, f"update failed: {r.status_code} {r.text}"

    # Immediately: new pw works, old fails
    assert _login(ADMIN_EMAIL, NEW_PW).status_code == 200
    assert _login(ADMIN_EMAIL, ADMIN_PW).status_code == 401

    # Restart backend
    _restart_backend()

    # After restart: new pw MUST still work, old must NOT
    r_new = _login(ADMIN_EMAIL, NEW_PW)
    r_old = _login(ADMIN_EMAIL, ADMIN_PW)
    try:
        assert r_new.status_code == 200, f"NEW pw failed after restart: {r_new.status_code} {r_new.text}"
        assert r_old.status_code == 401, f"OLD pw unexpectedly worked after restart: {r_old.status_code}"
    finally:
        # CLEANUP: restore Martina2013 no matter what
        token = r_new.json().get("token") if r_new.status_code == 200 else admin_token
        h = {"Authorization": f"Bearer {token}"}
        restore = {"name": admin.get("name", "Administrador NEXODUM"),
                   "email": ADMIN_EMAIL, "role": "admin", "active": True,
                   "password": ADMIN_PW}
        rr = requests.put(f"{BASE_URL}/api/admin/users/{admin_id}",
                          headers=h, json=restore, timeout=15)
        assert rr.status_code == 200, f"restore failed: {rr.status_code} {rr.text}"
        # Confirm final state
        final = _login(ADMIN_EMAIL, ADMIN_PW)
        assert final.status_code == 200, "Post-cleanup Martina2013 login failed!"


# ---------- 6. Public endpoints ----------
def test_public_home():
    r = requests.get(f"{BASE_URL}/api/home", timeout=10)
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, dict)


def test_public_articles_actualidad():
    r = requests.get(f"{BASE_URL}/api/articles", params={"category": "actualidad"}, timeout=10)
    assert r.status_code == 200
    body = r.json()
    arts = body.get("items", body) if isinstance(body, dict) else body
    assert isinstance(arts, list)
    # All returned should be published (public endpoint)
    for a in arts:
        assert a.get("status") == "published"
