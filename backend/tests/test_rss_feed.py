"""RSS 2.0 feed tests for NEXODUM CMS - /rss.xml and /api/rss.xml"""
import os
import time
import pytest
import requests
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

BASE_URL = "https://historias-conectan.preview.emergentagent.com"
ADMIN_EMAIL = "admin@nexodum.com"
ADMIN_PASS = "Martina2013"


@pytest.fixture(scope="module")
def admin_token():
    r = requests.post(f"{BASE_URL}/api/auth/login",
                      json={"email": ADMIN_EMAIL, "password": ADMIN_PASS}, timeout=30)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    return r.json()["token"]


def _parse_rss(xml_text: str):
    root = ET.fromstring(xml_text)
    assert root.tag == "rss"
    assert root.attrib.get("version") == "2.0"
    channel = root.find("channel")
    assert channel is not None
    return root, channel


def _validate_channel(channel):
    assert channel.findtext("title") == "NEXODUM Noticias"
    assert channel.findtext("link") == "https://nexodumnoticias.com"
    assert channel.findtext("language") == "es-AR"


def _validate_items(channel):
    items = channel.findall("item")
    assert len(items) > 0, "no items in feed"
    dates = []
    for it in items:
        title = it.findtext("title")
        link = it.findtext("link")
        pub = it.findtext("pubDate")
        desc = it.findtext("description")
        author = it.findtext("author")
        assert title, "item missing title"
        assert link and link.startswith("https://nexodumnoticias.com/"), f"bad link: {link}"
        assert pub, "item missing pubDate"
        assert desc is not None, "item missing description"
        assert author, "item missing author"
        try:
            dates.append(parsedate_to_datetime(pub))
        except Exception:
            pytest.fail(f"invalid pubDate: {pub}")
    # newest -> oldest
    for i in range(1, len(dates)):
        assert dates[i - 1] >= dates[i], f"items not newest-first at index {i}: {dates[i-1]} < {dates[i]}"
    return items


# ---------- 1. /rss.xml at domain root ----------
def test_rss_root_valid():
    r = requests.get(f"{BASE_URL}/rss.xml", timeout=30)
    assert r.status_code == 200, f"status {r.status_code}"
    root, channel = _parse_rss(r.text)
    _validate_channel(channel)
    _validate_items(channel)


# ---------- 2. /api/rss.xml dynamic endpoint ----------
def test_rss_api_valid_and_content_type():
    r = requests.get(f"{BASE_URL}/api/rss.xml", timeout=30)
    assert r.status_code == 200, f"status {r.status_code}"
    ct = r.headers.get("content-type", "")
    assert "application/rss+xml" in ct, f"content-type: {ct}"
    root, channel = _parse_rss(r.text)
    _validate_channel(channel)
    _validate_items(channel)


# ---------- 3. AUTO-UPDATE on publish + cleanup ----------
def test_rss_auto_update_on_publish(admin_token):
    h = {"Authorization": f"Bearer {admin_token}"}
    unique_title = f"Prueba RSS Feed QA {int(time.time())}"
    # discover a valid category from existing articles
    articles = requests.get(f"{BASE_URL}/api/home", timeout=30).json()
    category = None
    if isinstance(articles, dict):
        # try common shapes
        for key in ("articles", "featured", "latest", "items"):
            arr = articles.get(key)
            if isinstance(arr, list) and arr:
                category = arr[0].get("category")
                break
    if not category:
        # fallback fetch through admin listing
        r = requests.get(f"{BASE_URL}/api/admin/articles", headers=h, timeout=30)
        if r.status_code == 200:
            arr = r.json() if isinstance(r.json(), list) else r.json().get("articles", [])
            if arr:
                category = arr[0].get("category")
    category = category or "actualidad"

    payload = {
        "title": unique_title,
        "subtitle": "QA auto-update RSS",
        "excerpt": "Test article for RSS auto-update QA.",
        "content": [{"type": "paragraph", "text": "Body of QA article."}],
        "category": category,
        "author": "QA Bot",
    }
    r = requests.post(f"{BASE_URL}/api/admin/articles", headers=h, json=payload, timeout=30)
    assert r.status_code in (200, 201), f"create failed {r.status_code} {r.text[:400]}"
    art = r.json()
    art_id = art.get("id") or art.get("_id") or art.get("slug")
    assert art_id, f"no id in create response: {art}"

    try:
        # publish
        pub = requests.post(f"{BASE_URL}/api/admin/articles/{art_id}/publish", headers=h, timeout=30)
        assert pub.status_code in (200, 204), f"publish failed {pub.status_code} {pub.text[:400]}"

        # give backend a moment
        time.sleep(2)

        # check feed contains it
        r = requests.get(f"{BASE_URL}/api/rss.xml", timeout=30)
        assert r.status_code == 200
        assert unique_title in r.text, "published article title NOT found in /api/rss.xml"

        # also root static (may be regenerated)
        time.sleep(1)
        r2 = requests.get(f"{BASE_URL}/rss.xml", timeout=30)
        assert r2.status_code == 200
        # root is dynamic in preview -> should contain
        assert unique_title in r2.text, "published article NOT in /rss.xml (root)"

    finally:
        # Unpublish
        up = requests.post(f"{BASE_URL}/api/admin/articles/{art_id}/unpublish", headers=h, timeout=30)
        # Delete for cleanup
        d = requests.delete(f"{BASE_URL}/api/admin/articles/{art_id}", headers=h, timeout=30)
        assert up.status_code in (200, 204, 400) or d.status_code in (200, 204), \
            f"cleanup failed unpub={up.status_code} del={d.status_code}"
        time.sleep(2)
        r = requests.get(f"{BASE_URL}/api/rss.xml", timeout=30)
        assert unique_title not in r.text, "article still in feed after unpublish/delete"


# ---------- 4. No side effects ----------
def test_home_still_works():
    r = requests.get(f"{BASE_URL}/api/home", timeout=30)
    assert r.status_code == 200
    data = r.json()
    # some articles must be present in one of the arrays
    found = False
    if isinstance(data, dict):
        for v in data.values():
            if isinstance(v, list) and v:
                found = True
                break
    elif isinstance(data, list):
        found = len(data) > 0
    assert found, "no articles returned by /api/home"


def test_admin_login_still_works():
    r = requests.post(f"{BASE_URL}/api/auth/login",
                      json={"email": ADMIN_EMAIL, "password": ADMIN_PASS}, timeout=30)
    assert r.status_code == 200
    assert "token" in r.json()
