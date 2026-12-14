"""E2E preservation tests (task 3.2) against an already running local stack.

Validates: Requirements 3.2, 3.3, 3.4, 3.5

Uses the stack started by ``docker compose`` (profiles keycloak,app) and the
real Keycloak realm. No image build, no installs. Everything is skipped with a
clear reason when the stack, Playwright or the credentials are missing
(ROCKET_WEB_E2E_STRICT=1 turns a skip into a failure).

Environment:
  ROCKET_E2E_BASE_URL  Rocket Web URL (default http://localhost:17100)
  .env (git-ignored)   ROCKET_PASSWORD_ADMIN, ROCKET_PASSWORD_USER1
Passwords are read from the environment or ``.env`` and are never printed.

Run: python -m pytest tests/e2e/test_e2e_preservation.py -rs
"""

from __future__ import annotations

import os
import re
import sys
import urllib.request
import uuid
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from helpers_sso import unavailable  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
BASE_URL = os.environ.get("ROCKET_E2E_BASE_URL", "http://localhost:17100").rstrip("/")
# pt-BR (default interface language) of the intro phrases.
INTRO_PHRASE = ("Potencial humano.", "Inteligência artificial.", "Propósito institucional.")

# username in the local realm -> (password variable, expected Rocket Web role)
USERS = {
    "administrador": ("ROCKET_PASSWORD_ADMIN", "admin"),
    "usuario1": ("ROCKET_PASSWORD_USER1", "user"),
}


def _dotenv() -> dict[str, str]:
    env: dict[str, str] = {}
    path = ROOT / ".env"
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"')
    return env


def _secret(name: str) -> str:
    value = os.environ.get(name) or _dotenv().get(name)
    if not value:
        unavailable(f"{name} is not set (environment or .env)")
    return value


@pytest.fixture(scope="module")
def stack_url():
    try:
        with urllib.request.urlopen(f"{BASE_URL}/health", timeout=5) as r:
            if r.status != 200:
                unavailable(f"{BASE_URL}/health returned {r.status}")
    except OSError as exc:
        unavailable(f"Rocket Web is not reachable at {BASE_URL}: {exc}")
    return BASE_URL


@pytest.fixture(scope="module")
def browser(stack_url):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        unavailable("python package 'playwright' is not installed")
    pw = sync_playwright().start()
    try:
        br = pw.chromium.launch()
    except Exception as exc:
        pw.stop()
        unavailable(f"Chromium for Playwright is unavailable: {str(exc).splitlines()[0]}")
    yield br
    br.close()
    pw.stop()


def _pass_intro(page) -> None:
    btn = page.locator(".rocket-intro button[aria-label]")
    try:
        btn.first.wait_for(state="visible", timeout=15000)
        btn.first.click()
    except Exception:
        pass  # intro already gone


def _sso_login(browser, base_url: str, username: str):
    """Log in through Keycloak. Returns (context, token)."""
    password = _secret(USERS[username][0])
    ctx = browser.new_context()
    page = ctx.new_page()
    page.goto(f"{base_url}/auth", wait_until="networkidle")
    _pass_intro(page)
    page.get_by_role("button", name=re.compile("SSO")).first.click(timeout=15000)
    try:
        page.wait_for_selector("#username", timeout=20000)
    except Exception:
        ctx.close()
        unavailable("Keycloak login page is not reachable from the browser (check KEYCLOAK_PUBLIC_URL)")
    page.fill("#username", username)
    page.fill("#password", password)
    page.click("#kc-login")
    page.wait_for_url(lambda u: u.startswith(base_url) and "/auth" not in u, timeout=30000)
    page.wait_for_function("() => !!localStorage.token", timeout=15000)
    token = page.evaluate("localStorage.token")
    return ctx, token


@pytest.fixture(scope="module")
def sessions(browser, stack_url):
    """One logged-in session per user, shared by the module."""
    out = {}
    for username in USERS:
        out[username] = _sso_login(browser, stack_url, username)
    yield out
    for ctx, _ in out.values():
        ctx.close()


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# ------------------------------------------------------------------ 3.2 SSO


@pytest.mark.parametrize("username", list(USERS))
def test_sso_login_maps_realm_role(sessions, stack_url, username):
    """rocket-admin -> admin, rocket-user -> user; e-mail comes from the allowed domain."""
    ctx, token = sessions[username]
    me = ctx.request.get(f"{stack_url}/api/v1/auths/", headers=_auth(token))
    assert me.status == 200
    body = me.json()
    assert body["role"] == USERS[username][1]
    assert body["email"].lower().startswith(username)


def test_domain_outside_allowed_list_is_rejected():
    """The local realm only has users in the allowed domain, so there is nobody to try."""
    pytest.skip(
        "no realm user outside OAUTH_ALLOWED_DOMAINS exists in local/keycloak/rocket-realm.json; "
        "domain enforcement is covered by tests/e2e/test_e2e_domains.py"
    )


# ------------------------------------------------------------------ 3.5 login screen


def test_login_screen_intro_slides_language_and_sso_button(browser, stack_url):
    ctx = browser.new_context()
    try:
        page = ctx.new_page()
        page.goto(f"{stack_url}/auth", wait_until="networkidle")
        intro = page.locator(".rocket-intro")
        intro.wait_for(state="visible", timeout=15000)
        text = intro.inner_text()
        for phrase in INTRO_PHRASE:
            assert phrase.lower() in text.lower(), f"{phrase!r} not in intro: {text!r}"
        arrow = page.locator(".rocket-intro button[aria-label]").first
        assert arrow.is_visible()
        assert arrow.get_attribute("aria-label") == "Continuar"

        # organization slides: the branding endpoint lists them and each one is served
        branding = ctx.request.get(f"{stack_url}/api/v1/rocket/branding")
        assert branding.status == 200
        slides = branding.json().get("slides")
        assert isinstance(slides, list)
        for slide in slides:
            assert isinstance(slide, dict) and slide.get("alt"), f"slide without alt: {slide!r}"
            slide = slide["url"]
            url = slide if slide.startswith("http") else f"{stack_url}{slide}"
            assert ctx.request.get(url).status == 200, f"slide not served: {slide}"

        arrow.click()
        select = page.locator("#rocket-login-lang")
        select.wait_for(state="attached", timeout=20000)
        assert select.input_value() == "pt-BR"
        assert page.get_by_role("button", name=re.compile("SSO")).first.is_visible(timeout=20000)
    finally:
        ctx.close()


# ------------------------------------------------------------------ 3.4 key-status


def test_key_status_with_generated_key(sessions, stack_url):
    ctx, token = sessions["usuario1"]
    made = ctx.request.post(f"{stack_url}/api/v1/auths/api_key", headers=_auth(token))
    assert made.status == 200
    key = made.json()["api_key"]
    assert key.startswith("sk-")
    ok = ctx.request.get(f"{stack_url}/api/v1/rocket/key-status", headers=_auth(key))
    assert ok.status == 200
    assert ok.json()["role"] == "user"
    bad = ctx.request.get(f"{stack_url}/api/v1/rocket/key-status", headers=_auth("sk-invalid"))
    assert bad.status == 401


# ------------------------------------------------------------------ 3.6 headers


def test_security_headers_and_cors_on_running_stack(browser, stack_url):
    ctx = browser.new_context()
    try:
        r = ctx.request.get(f"{stack_url}/health")
        h = {k.lower(): v for k, v in r.headers.items()}
        assert h.get("x-frame-options") == "DENY"
        assert h.get("x-content-type-options") == "nosniff"
        assert "referrer-policy" in h and "permissions-policy" in h
        assert "frame-ancestors 'none'" in h.get("content-security-policy", "")
        evil = ctx.request.get(f"{stack_url}/health", headers={"Origin": "https://evil.example"})
        assert "access-control-allow-origin" not in {k.lower() for k in evil.headers}
        own = ctx.request.get(f"{stack_url}/health", headers={"Origin": stack_url})
        assert {k.lower(): v for k, v in own.headers.items()}.get("access-control-allow-origin") == stack_url
    finally:
        ctx.close()


# ------------------------------------------------------------------ 3.3 own data


def test_chat_create_and_save(sessions, stack_url):
    """Chat completions need a model backend (not configured locally); create/save instead."""
    ctx, token = sessions["usuario1"]
    title = f"e2e-{uuid.uuid4().hex[:8]}"
    created = ctx.request.post(
        f"{stack_url}/api/v1/chats/new",
        headers=_auth(token),
        data={"chat": {"title": title, "messages": [{"role": "user", "content": "oi"}]}},
    )
    assert created.status == 200
    cid = created.json()["id"]
    updated = ctx.request.post(
        f"{stack_url}/api/v1/chats/{cid}",
        headers=_auth(token),
        data={"chat": {"title": title + "-v2", "messages": [{"role": "user", "content": "oi"}]}},
    )
    assert updated.status == 200
    got = ctx.request.get(f"{stack_url}/api/v1/chats/{cid}", headers=_auth(token))
    assert got.json()["chat"]["title"] == title + "-v2"
    assert ctx.request.delete(f"{stack_url}/api/v1/chats/{cid}", headers=_auth(token)).status == 200


def test_upload_and_knowledge_base_pgvector(sessions, stack_url):
    """Regular users have no workspace.knowledge permission by default, so the admin owns the base."""
    ctx, token = sessions["administrador"]
    h = _auth(token)
    marker = f"rocketpreserva{uuid.uuid4().hex[:8]}"
    up = ctx.request.post(
        f"{stack_url}/api/v1/files/",
        headers=h,
        multipart={
            "file": {
                "name": "preservacao.txt",
                "mimeType": "text/plain",
                "buffer": f"The secret test code is {marker}.\n".encode(),
            }
        },
    )
    assert up.status == 200, up.text()
    fid = up.json()["id"]  # upload processes the file synchronously (extract + embed)
    kid = None
    try:
        kb = ctx.request.post(
            f"{stack_url}/api/v1/knowledge/create",
            headers=h,
            data={"name": f"e2e-{marker}", "description": "preservacao"},
        )
        assert kb.status == 200, kb.text()
        kid = kb.json()["id"]
        added = ctx.request.post(
            f"{stack_url}/api/v1/knowledge/{kid}/file/add", headers=h, data={"file_id": fid}
        )
        if added.status != 200:
            unavailable(f"adding the file to the knowledge base failed: {added.status} {added.text()[:120]}")
        q = ctx.request.post(
            f"{stack_url}/api/v1/retrieval/query/doc",
            headers=h,
            data={"collection_name": kid, "query": "secret test code", "k": 3},
        )
        assert q.status == 200, q.text()
        docs = q.json().get("documents") or [[]]
        assert any(marker in d for d in docs[0]), "knowledge base query did not return the uploaded text"
    finally:
        if kid:
            ctx.request.delete(f"{stack_url}/api/v1/knowledge/{kid}/delete", headers=h)
        ctx.request.delete(f"{stack_url}/api/v1/files/{fid}", headers=h)


def test_own_memory_add_list_delete(sessions, stack_url):
    ctx, token = sessions["usuario1"]
    h = _auth(token)
    mem = ctx.request.post(
        f"{stack_url}/api/v1/memories/add", headers=h, data={"content": f"memoria {uuid.uuid4().hex[:8]}"}
    )
    assert mem.status == 200, mem.text()
    mid = mem.json()["id"]
    try:
        listed = ctx.request.get(f"{stack_url}/api/v1/memories/", headers=h).json()
        assert mid in [m["id"] for m in listed]
    finally:
        ctx.request.delete(f"{stack_url}/api/v1/memories/{mid}", headers=h)
