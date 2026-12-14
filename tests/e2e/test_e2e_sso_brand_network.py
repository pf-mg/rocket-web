"""E2E tests: SSO, brand and network (task 11.1).

Validates: Requirements 10.1, 10.2, 10.3, 10.6, 10.9, 10.10, 10.11, 10.12.

Run: python -m pytest tests/e2e/test_e2e_sso_brand_network.py
Without the image, Docker or Playwright every test is skipped with the reason
(see helpers_sso.unavailable). A skip means "not executed", not "passed".
Any failed check makes pytest exit non-zero.
"""

from __future__ import annotations

import re
import urllib.request
from urllib.parse import urlparse

import pytest

from helpers_sso import (
    FAVICON_SOURCE,
    SCREENSHOT_DIR,
    Stack,
    click_sso,
    require_browser,
    require_docker_image,
    session_email,
)

SUCCESS_EMAIL = "user@example.com"
# Failure toasts in pt-BR (default interface language) or English.
FAILURE_TEXT = re.compile(r"Não foi possível entrar|credenciais|permissão|erro|inválid|could not sign in|credentials|permission|error|invalid", re.I)


@pytest.fixture(scope="module")
def stack():
    image = require_docker_image()
    s = Stack(image).start()  # 10.1: health OK within 120 s, else fails
    yield s
    s.stop()


@pytest.fixture(scope="module")
def browser():
    pw, br = require_browser()
    yield br
    br.close()
    pw.stop()


@pytest.fixture()
def context(browser):
    ctx = browser.new_context()
    yield ctx
    ctx.close()


def _login(page, stack, scenario="success"):
    stack.oidc.scenario = scenario
    stack.oidc.email = SUCCESS_EMAIL
    page.goto(f"{stack.base_url}/auth")
    click_sso(page)
    page.wait_for_load_state("networkidle")


def test_health_ok(stack):
    """10.1: health endpoint returned success (checked in the fixture)."""
    with urllib.request.urlopen(f"{stack.base_url}/health", timeout=5) as r:
        assert r.status == 200


def test_sso_login_creates_session_for_returned_email(stack, context):
    """10.2: session exists for the e-mail from Mock_OIDC; local sign-up unavailable."""
    page = context.new_page()
    _login(page, stack)
    page.wait_for_url(re.compile(r"^(?!.*/auth).*$"), timeout=30000)
    assert session_email(context.request, stack.base_url) == SUCCESS_EMAIL

    # local sign-up unavailable: API refuses and no sign-up UI is offered
    resp = context.request.post(
        f"{stack.base_url}/api/v1/auths/signup",
        data={"name": "x", "email": "other@example.com", "password": "Pw-12345-test"},
    )
    assert resp.status in (400, 403), f"signup returned {resp.status}"
    anon = context.browser.new_context()
    try:
        p2 = anon.new_page()
        p2.goto(f"{stack.base_url}/auth")
        p2.wait_for_load_state("networkidle")
        assert p2.locator("input[type=password]").count() == 0
        assert not re.search(r"sign up|cadastr", p2.inner_text("body"), re.I)
    finally:
        anon.close()


@pytest.mark.parametrize("scenario", ["error", "denied", "invalid_token"])
def test_sso_failure_creates_no_session_and_shows_message(stack, context, scenario):
    """10.3: provider error or invalid token -> no session, failure message shown."""
    page = context.new_page()
    _login(page, stack, scenario)
    assert session_email(context.request, stack.base_url) is None
    assert FAILURE_TEXT.search(page.inner_text("body")), (
        f"no failure message for scenario {scenario!r}: {page.inner_text('body')[:200]!r}"
    )


def test_brand_title_name_favicon_credit(stack, context):
    """10.6: Rocket title/name/favicon, Web_Credit visible, 'Rocket web' absent."""
    SCREENSHOT_DIR.mkdir(exist_ok=True)
    page = context.new_page()
    visited_text = []

    page.goto(f"{stack.base_url}/auth")
    page.wait_for_load_state("networkidle")
    visited_text.append(page.inner_text("body"))
    assert "Rocket" in page.title()
    assert "Rocket" in visited_text[-1]
    assert page.get_by_test_id("web-credit").is_visible()
    assert "Powered by" in page.get_by_test_id("web-credit").inner_text()
    page.screenshot(path=str(SCREENSHOT_DIR / "login.png"), full_page=True)

    href = page.locator("link[rel~=icon]").first.get_attribute("href")
    assert href, "no <link rel=icon>"
    served = context.request.get(f"{stack.base_url}/static/favicon.svg")
    assert served.status == 200
    if FAVICON_SOURCE.exists():
        assert served.body() == FAVICON_SOURCE.read_bytes(), "favicon is not the Rocket favicon"

    _login(page, stack)
    page.wait_for_url(re.compile(r"^(?!.*/auth).*$"), timeout=30000)
    page.wait_for_load_state("networkidle")
    visited_text.append(page.inner_text("body"))
    assert "Rocket" in page.title()
    page.screenshot(path=str(SCREENSHOT_DIR / "chat.png"), full_page=True)

    for text in visited_text:
        assert "Rocket web" not in text
    assert "Rocket web" not in page.title()


def test_no_requests_outside_image_oidc_and_backend(stack, context):
    """10.9: login and chat pages only contact the image, Mock_OIDC and mock backend."""
    page = context.new_page()
    hosts: set[str] = set()

    def record(req):
        u = urlparse(req.url)
        if u.scheme in ("http", "https", "ws", "wss"):
            port = u.port or {"http": 80, "https": 443, "ws": 80, "wss": 443}[u.scheme]
            hosts.add(f"{u.hostname}:{port}")

    page.on("request", record)
    _login(page, stack)
    page.wait_for_url(re.compile(r"^(?!.*/auth).*$"), timeout=30000)
    page.wait_for_load_state("networkidle")
    page.goto(f"{stack.base_url}/")
    page.wait_for_load_state("networkidle")

    extra = hosts - stack.allowed_hosts
    assert not extra, f"requests to unexpected hosts: {sorted(extra)}"
