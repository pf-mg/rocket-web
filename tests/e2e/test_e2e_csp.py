"""E2E: the hardened CSP is not violated by the main screens (task 11.3).

Validates: Requirements 8.4

Against the running local stack (docker compose, profiles keycloak,app). A
``securitypolicyviolation`` listener is installed with ``add_init_script`` and
stores the events on ``window.__csp``; console messages mentioning
"Content Security Policy" or "Refused to" are collected too. Login, chat (with
Markdown, code, KaTeX, Mermaid and table), Settings, workspace and the
administration panel must produce zero events. A negative control injects an
inline script and requires that the violation IS reported, which proves the
listener works.

Skipped with a reason when the stack, Playwright or credentials are missing
(ROCKET_WEB_E2E_STRICT=1 turns a skip into a failure).

Environment: ROCKET_E2E_BASE_URL, ROCKET_E2E_USER (default administrador),
ROCKET_E2E_PASSWORD or ROCKET_PASSWORD_ADMIN (environment or .env, never printed),
KEYCLOAK_PUBLIC_URL.

Run: python -m pytest tests/e2e/test_e2e_csp.py -rs
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import time
import urllib.request
import uuid
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from helpers_sso import pass_intro, unavailable  # noqa: E402
from test_e2e_editor_i18n import BASE, WEB, _setting  # noqa: E402

LISTENER = (
    "window.__csp = [];"
    "document.addEventListener('securitypolicyviolation', e => window.__csp.push("
    "[e.violatedDirective, e.blockedURI, e.sourceFile, e.lineNumber, (e.sample || '').slice(0, 80)]));"
)
CONSOLE_CSP = re.compile(r"Content Security Policy|Refused to", re.I)

CONTENT = (
    "Texto\n\n```mermaid\ngraph TD; A-->B;\n```\n\nInline $E=mc^2$ e bloco:\n\n"
    "$$\\int_0^1 x^2 dx$$\n\n```python\nprint('oi')\n```\n\n| a | b |\n|---|---|\n| 1 | 2 |\n"
)


@pytest.fixture(scope="module")
def csp_session():
    try:
        with urllib.request.urlopen(f"{BASE}/health", timeout=5) as r:
            if r.status != 200:
                unavailable(f"{BASE}/health returned {r.status}")
    except OSError as exc:
        unavailable(f"Rocket Web is not reachable at {BASE}: {exc}")
    password = _setting("ROCKET_E2E_PASSWORD") or _setting("ROCKET_PASSWORD_ADMIN")
    if not password:
        unavailable("no SSO password (ROCKET_E2E_PASSWORD or ROCKET_PASSWORD_ADMIN)")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        unavailable("python package 'playwright' is not installed")
    pw = sync_playwright().start()
    try:
        browser = pw.chromium.launch()
    except Exception as exc:
        pw.stop()
        unavailable(f"Chromium for Playwright is unavailable: {str(exc).splitlines()[0]}")

    user = _setting("ROCKET_E2E_USER", "administrador")
    kc_public = _setting("KEYCLOAK_PUBLIC_URL", "http://localhost:17103")
    ctx = browser.new_context(viewport={"width": 1366, "height": 850})
    ctx.add_init_script(LISTENER)
    page = ctx.new_page()
    console: list[str] = []
    page.on("console", lambda m: console.append(m.text[:300]) if CONSOLE_CSP.search(m.text) else None)
    if kc_public != "http://localhost:17103":
        page.route(
            re.compile(r"^http://localhost:17103/"),
            lambda r: r.fulfill(
                status=302,
                headers={"location": kc_public + r.request.url[len("http://localhost:17103"):]},
            ),
        )
    state = {"page": page, "ctx": ctx, "console": console, "token": None, "login_events": []}
    try:
        page.goto(f"{BASE}/auth", timeout=120000)
        page.wait_for_load_state("networkidle")
        pass_intro(page)
        sso = page.get_by_role("button", name=re.compile("SSO")).first
        sso.wait_for(state="visible", timeout=20000)
        state["login_events"] = page.evaluate("window.__csp")
        sso.click()
        page.wait_for_url(re.compile(r"/realms/"), timeout=30000)
        page.fill("input[name=username]", user)
        page.fill("input[name=password]", password)
        page.click("#kc-login, input[type=submit], button[type=submit]")
        page.wait_for_url(re.compile(re.escape(BASE) + r"/(?!auth|oauth)"), timeout=90000)
    except Exception as exc:
        ctx.close()
        browser.close()
        pw.stop()
        unavailable(f"SSO login did not complete ({type(exc).__name__}); is Keycloak up?")
    page.wait_for_load_state("networkidle")
    state["token"] = page.evaluate("localStorage.getItem('token')")
    assert state["token"], "no session token after login"

    mid, uid = str(uuid.uuid4()), str(uuid.uuid4())
    now = int(time.time())
    chat = {"chat": {"title": "csp-e2e", "models": ["x"], "history": {"currentId": mid, "messages": {
        uid: {"id": uid, "parentId": None, "childrenIds": [mid], "role": "user", "content": "oi", "timestamp": now},
        mid: {"id": mid, "parentId": uid, "childrenIds": [], "role": "assistant", "content": CONTENT,
              "model": "x", "done": True, "timestamp": now}}},
        "messages": [], "timestamp": now * 1000}}
    headers = {"Authorization": f"Bearer {state['token']}"}
    r = ctx.request.fetch(f"{BASE}/api/v1/chats/new", method="POST", headers=headers, data=chat)
    assert r.ok, "could not seed the chat"
    state["chat_id"] = r.json()["id"]
    yield state
    ctx.request.fetch(f"{BASE}/api/v1/chats/{state['chat_id']}", method="DELETE", headers=headers)
    ctx.close()
    browser.close()
    pw.stop()


def _visit(state, path: str) -> list:
    page = state["page"]
    page.goto(BASE + path)
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(2500)
    return page.evaluate("window.__csp")


def _click_tabs(page, container: str) -> list:
    """Click every tab button of a settings container; return the violations."""
    events: list = []
    tabs = page.locator(f"{container} > button")
    start = page.url
    for i in range(tabs.count()):
        tabs.nth(i).click()
        page.wait_for_timeout(700)
        if page.url != start:  # the "Admin" shortcut navigates away
            break
        events += page.evaluate("window.__csp")
    return events


# ------------------------------------------------------------------ header


def _built_hashes() -> str:
    """csp-hashes.json of the image under test (container first, local build as fallback)."""
    name = _setting("ROCKET_E2E_CONTAINER", "rocket-web-app-1")
    try:
        r = subprocess.run(["docker", "exec", name, "cat", "/app/build/csp-hashes.json"],
                           capture_output=True, text=True, timeout=30)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout
    except (OSError, subprocess.SubprocessError):
        pass
    local = WEB / "build" / "csp-hashes.json"
    if not local.exists():
        unavailable(f"csp-hashes.json is not readable from container {name!r} nor from build/")
    return local.read_text(encoding="utf-8")


def test_header_csp_has_no_unsafe_script_and_lists_hashes(csp_session):
    resp = csp_session["ctx"].request.get(f"{BASE}/")
    csp = {k.lower(): v for k, v in resp.headers.items()}.get("content-security-policy", "")
    directives = {d.strip().split(" ", 1)[0]: d.strip() for d in csp.split(";") if d.strip()}
    script_src = directives.get("script-src", "")
    assert script_src, f"no script-src in the CSP header: {csp!r}"
    assert "'unsafe-eval'" not in script_src
    assert "'unsafe-inline'" not in script_src
    assert "'self'" in script_src
    hashes = json.loads(_built_hashes())["script-src"]
    assert hashes, "csp-hashes.json is empty"
    for h in hashes:
        assert h in script_src, f"hash {h} from csp-hashes.json is not in the served script-src"


# ------------------------------------------------------------------ negative control


def test_negative_control_inline_script_is_reported(csp_session):
    page = csp_session["page"]
    page.goto(BASE + "/")
    page.wait_for_load_state("networkidle")
    page.evaluate("window.__csp = []; window.__ran = false")
    page.evaluate(
        "() => { const s = document.createElement('script'); s.text = 'window.__ran = true'; document.body.appendChild(s); }"
    )
    page.wait_for_timeout(500)
    del csp_session["console"][:]  # the expected violation is also logged to the console
    events = page.evaluate("window.__csp")
    assert page.evaluate("window.__ran") is False, "inline script executed: CSP is not enforced"
    assert any(e[0].startswith("script-src") for e in events), f"violation not reported: {events}"


# ------------------------------------------------------------------ screens


def test_login_screen_has_no_violations(csp_session):
    assert csp_session["login_events"] == []


def test_chat_home_has_no_violations(csp_session):
    assert _visit(csp_session, "/") == []


def test_chat_with_markdown_code_katex_mermaid_table_has_no_violations(csp_session):
    events = _visit(csp_session, f"/c/{csp_session['chat_id']}")
    page = csp_session["page"]
    assert page.locator(".katex").count() > 0, "KaTeX did not render"
    assert page.locator("table").count() > 0, "table did not render"
    assert events == []


def test_settings_modal_all_tabs_have_no_violations(csp_session):
    page = csp_session["page"]
    page.goto(BASE + "/")
    page.wait_for_load_state("networkidle")
    page.evaluate("window.__csp = []")
    page.locator("button[aria-label='User Menu']").first.click()
    page.locator("[role=menu]").get_by_role("button", name=re.compile(r"^(Configura|Settings)")).first.click()
    page.locator("#settings-tabs-container").wait_for(state="visible", timeout=10000)
    assert page.locator("#settings-tabs-container > button").count() >= 5
    assert _click_tabs(page, "#settings-tabs-container") == []


@pytest.mark.parametrize("path", ["/workspace/models", "/workspace/knowledge", "/workspace/prompts"])
def test_workspace_has_no_violations(csp_session, path):
    assert _visit(csp_session, path) == []


def test_admin_settings_all_tabs_have_no_violations(csp_session):
    assert _visit(csp_session, "/admin/settings") == []
    page = csp_session["page"]
    page.locator("#admin-settings-tabs-container").wait_for(state="visible", timeout=10000)
    assert page.locator("#admin-settings-tabs-container > button").count() >= 8
    assert _click_tabs(page, "#admin-settings-tabs-container") == []


@pytest.mark.parametrize("path", ["/admin/users", "/admin/evaluations"])
def test_admin_pages_have_no_violations(csp_session, path):
    assert _visit(csp_session, path) == []


def test_console_has_no_csp_messages(csp_session):
    assert csp_session["console"] == []
