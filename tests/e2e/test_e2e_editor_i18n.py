"""E2E: rich text editor and language catalogs (task 5.6, spec rocket-web-svelte5).

Validates: Requirements 6.5, 6.6

Runs against a live Rocket Web (dev frontend from scripts/dev.ps1 or a built
image) with Keycloak SSO. Nothing is built or installed here. When Playwright,
Chromium or the stack is missing the tests skip with the reason; with
ROCKET_WEB_E2E_STRICT=1 they fail instead.

Environment:
  ROCKET_E2E_BASE_URL        default http://localhost:17100
  ROCKET_E2E_USER            default "administrador" (Keycloak user)
  ROCKET_E2E_PASSWORD        default: ROCKET_PASSWORD_ADMIN from the environment or .env
  KEYCLOAK_PUBLIC_URL        default http://localhost:17103
Credentials are never printed.

Run: pytest tests/e2e/test_e2e_editor_i18n.py -rs
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pytest

try:
    from playwright.sync_api import expect
except ImportError:  # the fixtures skip with a reason
    expect = None

sys.path.insert(0, str(Path(__file__).resolve().parent))
from helpers_sso import pass_intro, unavailable  # noqa: E402

WEB = Path(__file__).resolve().parents[2]
LOCALES = WEB / "src" / "lib" / "i18n" / "locales"
BASE = os.environ.get("ROCKET_E2E_BASE_URL", "http://localhost:17100").rstrip("/")
SSO_KEY = "Continue with {{provider}}"
LOCALE_DIRS = sorted(p.name for p in LOCALES.iterdir() if p.is_dir())


def _dotenv() -> dict[str, str]:
    values: dict[str, str] = {}
    env_file = WEB / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^\s*([A-Za-z_]\w*)=(.*)$", line)
            if m:
                values[m[1]] = m[2].strip().strip('"')
    return values


def _setting(name: str, default: str | None = None) -> str | None:
    return os.environ.get(name) or _dotenv().get(name) or default


def _stack_up() -> bool:
    # the first request to a cold dev server can take a while
    for _ in range(3):
        try:
            with urllib.request.urlopen(f"{BASE}/health", timeout=30) as r:
                return r.status == 200
        except (urllib.error.URLError, OSError):
            continue
    return False


@pytest.fixture(scope="module")
def browser():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        unavailable("python package 'playwright' is not installed")
    if not _stack_up():
        unavailable(f"Rocket Web is not reachable at {BASE} (start scripts/dev.ps1 or the image)")
    pw = sync_playwright().start()
    try:
        b = pw.chromium.launch()
    except Exception as exc:
        pw.stop()
        unavailable(f"Chromium for Playwright is unavailable: {str(exc).splitlines()[0]}")
    yield b
    b.close()
    pw.stop()


def _catalog(locale: str) -> dict:
    return json.loads((LOCALES / locale / "translation.json").read_text(encoding="utf-8"))


def _translation(locale: str) -> str:
    """Expected text: the catalog value, else the base-language catalog
    (ar-BH -> ar, as i18next does), else the key itself."""
    chain = [locale]
    base = locale.split("-")[0]
    if base != locale and (LOCALES / base).is_dir():
        chain.append(base)
    for code in chain:
        value = _catalog(code).get(SSO_KEY)
        if value:
            return value.replace("{{provider}}", "SSO")
    return SSO_KEY.replace("{{provider}}", "SSO")


@pytest.mark.parametrize("locale", LOCALE_DIRS)
def test_catalog_keeps_the_provider_placeholder(locale):
    value = _catalog(locale).get(SSO_KEY)
    if value:
        assert re.findall(r"\{\{(.*?)\}\}", value) == ["provider"], value


# ---------------------------------------------------------------- languages


@pytest.fixture(scope="module")
def login_page(browser):
    ctx = browser.new_context(locale="en-US", viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.goto(f"{BASE}/auth", timeout=120000)
    page.wait_for_load_state("networkidle")
    yield page
    ctx.close()


def test_there_are_catalogs():
    assert len(LOCALE_DIRS) >= 50
    assert "pt-BR" in LOCALE_DIRS and "en-US" in LOCALE_DIRS


@pytest.mark.parametrize("locale", LOCALE_DIRS)
def test_catalog_texts_show_after_language_switch(login_page, locale):
    page = login_page
    page.evaluate("l => localStorage.setItem('locale', l)", locale)
    page.reload()
    page.wait_for_load_state("domcontentloaded")
    expected = _translation(locale)
    button = page.locator("button", has_text="SSO").filter(has=page.locator("svg")).last
    button.wait_for(state="attached", timeout=30000)
    # the translation is applied once the catalog finishes loading
    expect(button).to_have_text(re.compile(r"^\s*" + re.escape(expected) + r"\s*$"), timeout=15000)
    assert page.evaluate("localStorage.getItem('locale')") == locale


def test_selector_switches_and_default_is_ptbr(browser):
    ctx = browser.new_context(locale="en-US", viewport={"width": 1280, "height": 800})
    try:
        page = ctx.new_page()
        page.goto(f"{BASE}/auth", timeout=120000)
        page.wait_for_load_state("networkidle")
        assert page.evaluate("localStorage.getItem('locale')") is None
        assert page.evaluate("document.documentElement.lang") == "pt-BR"
        pass_intro(page)
        sso = page.locator("button", has_text="SSO").filter(has=page.locator("svg")).last
        assert sso.inner_text().strip() == _translation("pt-BR")
        page.locator("#rocket-login-lang").select_option("en-US")
        expect(sso).to_have_text(re.compile(re.escape(_translation("en-US"))))
        assert page.evaluate("localStorage.getItem('locale')") == "en-US"
    finally:
        ctx.close()


# ------------------------------------------------------------------- editor


def _api(page, method: str, path: str, token: str, body: dict | None = None):
    return page.context.request.fetch(
        f"{BASE}{path}",
        method=method,
        headers={"Authorization": f"Bearer {token}"},
        data=body,
    )


@pytest.fixture(scope="module")
def editor_session(browser):
    password = _setting("ROCKET_E2E_PASSWORD") or _setting("ROCKET_PASSWORD_ADMIN")
    if not password:
        unavailable("no SSO password (ROCKET_E2E_PASSWORD or ROCKET_PASSWORD_ADMIN)")
    user = _setting("ROCKET_E2E_USER", "administrador")
    kc_public = _setting("KEYCLOAK_PUBLIC_URL", "http://localhost:17103")
    kc_internal = re.compile(r"^http://localhost:17103/")
    ctx = browser.new_context(viewport={"width": 1366, "height": 850})
    page = ctx.new_page()
    if kc_public != "http://localhost:17103":
        page.route(
            kc_internal,
            lambda r: r.fulfill(
                status=302,
                headers={"location": kc_public + r.request.url[len("http://localhost:17103"):]},
            ),
        )
    page.goto(f"{BASE}/auth", timeout=120000)
    page.wait_for_load_state("networkidle")
    pass_intro(page)
    page.get_by_role("button", name=re.compile("SSO")).first.click()
    try:
        page.wait_for_url(re.compile(r"/realms/"), timeout=30000)
        page.fill("input[name=username]", user)
        page.fill("input[name=password]", password)
        page.click("#kc-login, input[type=submit], button[type=submit]")
        page.wait_for_url(re.compile(re.escape(BASE) + r"/(?!auth|oauth)"), timeout=90000)
    except Exception as exc:
        ctx.close()
        unavailable(f"SSO login did not complete ({type(exc).__name__}); is Keycloak up?")
    page.wait_for_load_state("networkidle")
    token = page.evaluate("localStorage.getItem('token')")
    assert token, "no session token after login"

    created_prompt = _api(
        page, "POST", "/api/v1/prompts/create", token,
        {"command": "/zzteste", "title": "Prompt ZZ", "content": "conteudo"},
    )
    kb = _api(page, "POST", "/api/v1/knowledge/create", token, {"name": "zzbase", "description": "d"})
    kb_id = kb.json().get("id") if kb.ok else None
    page.reload()
    page.wait_for_load_state("networkidle")
    yield page, token
    if created_prompt.ok:
        _api(page, "DELETE", "/api/v1/prompts/command/zzteste/delete", token)
    if kb_id:
        _api(page, "DELETE", f"/api/v1/knowledge/{kb_id}/delete", token)
    ctx.close()


@pytest.fixture
def editor(editor_session):
    page, _ = editor_session
    # drafts of the previous test are restored from localStorage on load
    page.evaluate(
        "Object.keys(localStorage).filter(k => k.startsWith('chat-input')).forEach(k => localStorage.removeItem(k))"
    )
    page.goto(f"{BASE}/")
    page.wait_for_load_state("networkidle")
    ed = page.locator("#chat-input")
    ed.wait_for(state="visible", timeout=30000)
    ed.click()
    # a draft from the previous test can be restored on load
    _clear(page)
    assert ed.inner_text().strip() == ""
    return page, ed


def _clear(page):
    page.keyboard.press("Control+A")
    page.keyboard.press("Delete")


def test_editor_types_text(editor):
    page, ed = editor
    page.keyboard.type("ola mundo")
    assert ed.inner_text().strip() == "ola mundo"


def test_bold_and_italic_shortcuts(editor):
    page, ed = editor
    page.keyboard.type("texto")
    page.keyboard.press("Control+A")
    page.keyboard.press("Control+B")
    assert ed.locator("strong").count() == 1
    assert ed.locator("strong").inner_text() == "texto"
    page.keyboard.press("Control+B")
    assert ed.locator("strong").count() == 0
    page.keyboard.press("Control+I")
    assert ed.locator("em").count() == 1


def test_shift_enter_makes_line_break(editor):
    page, ed = editor
    page.keyboard.type("linha1")
    page.keyboard.press("Shift+Enter")
    page.keyboard.type("linha2")
    assert ed.locator("br:not(.ProseMirror-trailingBreak)").count() == 1
    assert ed.locator("p").count() == 1
    assert [s.strip() for s in ed.inner_text().split("\n") if s.strip()] == ["linha1", "linha2"]


def _paste(page, text: str, html: str | None = None):
    page.evaluate(
        """({text, html}) => {
            const el = document.querySelector('#chat-input');
            const dt = new DataTransfer();
            dt.setData('text/plain', text);
            if (html) dt.setData('text/html', html);
            el.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true}));
        }""",
        {"text": text, "html": html},
    )


def test_paste_plain_text_and_inline_markdown(editor):
    page, ed = editor
    _paste(page, "um **negrito** e `codigo` aqui")
    page.wait_for_timeout(400)
    assert ed.locator("strong").inner_text() == "negrito"
    assert ed.locator("code").inner_text() == "codigo"
    assert "um negrito e codigo aqui" in ed.inner_text().replace("\n", " ")


def test_paste_multiline_text_keeps_lines(editor):
    page, ed = editor
    _paste(page, "alfa\nbeta")
    page.wait_for_timeout(400)
    lines = [s.strip() for s in ed.inner_text().split("\n") if s.strip()]
    assert lines == ["alfa", "beta"]


def test_paste_html_is_sanitized(editor):
    page, ed = editor
    _paste(page, "seguro", '<p>seguro<img src=x onerror="window.__xss=1"><script>window.__xss=2</script></p>')
    page.wait_for_timeout(600)
    assert page.evaluate("window.__xss") is None
    assert ed.locator("script").count() == 0
    assert "seguro" in ed.inner_text()


def test_code_fence_makes_code_block(editor):
    page, ed = editor
    page.keyboard.type("```js")
    page.keyboard.press("Space")
    page.keyboard.type("let a = 1;")
    assert ed.locator("pre code").count() == 1


def test_slash_suggests_prompt(editor):
    page, ed = editor
    page.keyboard.type("/zz")
    # the container first shows a spinner while the prompts load
    expect(page.locator("#commands-container").get_by_text("Prompt ZZ")).to_be_visible(timeout=20000)


def test_hash_lists_knowledge_base(editor):
    page, ed = editor
    page.keyboard.type("#")
    expect(page.locator("#commands-container").get_by_text("zzbase")).to_be_visible(timeout=20000)


def test_hash_filters_knowledge_base_by_name(editor):
    page, ed = editor
    page.keyboard.type("#zzbase")
    expect(page.locator("#commands-container").get_by_text("zzbase")).to_be_visible(timeout=20000)


def test_enter_submits_instead_of_inserting_newline(editor):
    page, ed = editor
    page.keyboard.type("mensagem de teste")
    page.keyboard.press("Enter")
    # Without a model the submit is refused with a toast; with one, the input
    # clears and a message appears. Either way Enter must not add a paragraph.
    page.wait_for_timeout(800)
    assert ed.locator("p").count() <= 1
    answered = (
        page.locator("[data-sonner-toast]").count() > 0
        or page.locator("#chat-input").inner_text().strip() == ""
        or page.get_by_text("mensagem de teste").count() > 1
    )
    assert answered, "Enter produced no visible reaction (no toast, no cleared input, no message)"
