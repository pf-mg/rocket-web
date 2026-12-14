"""E2E: one test per Rocket_Behavior against the built image (task 15.1, spec rocket-web-svelte5).

Validates: Requirements 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 7.8, 7.9, 7.10, 7.11, 7.12, 7.13, 7.14,
7.15, 7.16, 7.17, 7.18, 9.4, 9.5, 9.7, 9.8, 9.9

Everything runs in ONE isolated container (own pgvector sidecar, own network, free
127.0.0.1 port, Mock_OIDC as identity provider, mock OpenAI backend that streams a
Markdown answer slowly). The running local stack is never touched. The first user who
signs in becomes the administrator, so the same session reaches chat, Settings and the
administration panel.

Rocket_Behavior -> test (items already covered by other E2E files are only referenced):

  7.1  name "Rocket", never "Rocket web" ........ test_name_is_rocket_and_never_rocket_web
  7.2  brand, palettes, local fonts ............. test_brand_palette_and_local_fonts
  7.3  contrast >= 4.5:1, light and dark ........ test_body_text_contrast_light_and_dark
  7.4  Web_Credit (login, About) ................ test_web_credit_on_login_and_about
  7.5  only the SSO button ...................... test_login_offers_only_the_sso_button
  7.6  failure message in pt-BR, no session ..... test_sso_failure_shows_ptbr_message_without_session
       domain outside Allowed_Domains ........... test_e2e_domains.py
  7.8  Allowed_Domains field + confirmation ..... test_allowed_domains_field_saves_with_confirmation
       next sign-in applies it, no restart ...... test_e2e_domains.py
  7.9  personal API key ......................... test_personal_api_key_is_generated_and_works
  7.10 no changelog popup, no GitHub request .... test_no_changelog_popup_and_no_github_request
  7.11 gradient without slides ................... test_e2e_org_branding.py (scenario 1)
  7.12 DEFAULT_LOCALE (pt-BR), nothing saved .... test_default_language_is_ptbr_and_not_saved
  7.13 speech to text in the chat input ......... test_speech_to_text_inserts_transcribed_text
  7.14 no external request at runtime ........... test_no_external_requests_across_pages,
                                                  test_zz_no_external_request_in_the_whole_run
  7.15 language change saved (login, Settings) .. test_language_switch_on_login_and_in_settings_is_saved
  7.16 intro phrase once, one line, arrow ....... test_intro_phrase_single_line_and_continue_arrow
  7.17 dark login, vertical logo, language, SSO . test_dark_login_after_continue
  7.18 slides once / cross-fade ................. test_e2e_org_branding.py (scenarios 2 and 3)
  9.4  streaming, Markdown, code, copy .......... test_chat_streams_markdown_with_code_block_and_copy
  9.5  no console error (chat, Settings, admin) . test_no_console_errors_on_chat_settings_and_admin
  CSP violations on every screen ................ test_e2e_csp.py
  editor and language catalogs .................. test_e2e_editor_i18n.py

Skips (with the reason) when Docker, the image or Playwright are missing (Req 9.8); a failed
check fails the test and pytest exits non-zero (Req 9.9). ROCKET_WEB_E2E_STRICT=1 turns a
skip into a failure. ROCKET_WEB_IMAGE selects the image (it must contain the current frontend).

Run: ROCKET_WEB_IMAGE=rocket-web:<tag> python -m pytest tests/e2e/test_e2e_rocket_behaviors.py -rs
"""

from __future__ import annotations

import re
import sys
import time
import uuid
from pathlib import Path
from urllib.parse import urlparse

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from helpers_sso import (  # noqa: E402
    MOCK_API_KEY,
    MOCK_HOST,
    Stack,
    click_sso,
    pass_intro,
    require_docker_image,
    unavailable,
)
from fixtures import MockOpenAI  # noqa: E402

REPLY = (
    "# Response title\n\nText with **bold** and a list:\n\n- item one\n- item two\n\n"
    "| a | b |\n|---|---|\n| 1 | 2 |\n\n```python\nprint('hello')\n```\n\nEnd of response."
)
CODE = "print('hello')"
TRANSCRIPT = "texto transcrito pelo servidor"
FONTS = ("Fraunces", "Hanken Grotesk", "JetBrains Mono")
ROCKET_WEB = re.compile(r"rocket[\s_-]*web", re.I)
VIEWPORT = {"width": 1440, "height": 900}


# ------------------------------------------------------------------ fixtures


class Probe:
    """Requests, console errors and page errors of every page of one context."""

    def __init__(self, ctx, stack: Stack):
        self.requests: list[tuple[str, str]] = []  # (resource_type, url)
        self.errors: list[str] = []
        self.allowed = stack.allowed_hosts
        ctx.on("request", lambda r: self.requests.append((r.resource_type, r.url)))
        ctx.on("page", self._watch)

    def _watch(self, page):
        page.on("console", lambda m: self.errors.append(f"console: {m.text[:200]}") if m.type == "error" else None)
        page.on("pageerror", lambda e: self.errors.append(f"pageerror: {str(e)[:200]}"))
        # the browser's "Failed to load resource" console line has no URL: record it here
        page.on("response", lambda r: self.errors.append(f"HTTP {r.status} {r.url[:140]}") if r.status >= 400 else None)

    def external(self, start: int = 0) -> list[str]:
        out = []
        for _, url in self.requests[start:]:
            parts = urlparse(url)
            if parts.scheme in ("http", "https") and parts.netloc not in self.allowed:
                out.append(url[:140])
        return out


@pytest.fixture(scope="module")
def image():
    return require_docker_image()


@pytest.fixture(scope="module")
def stack(image):
    s = Stack(image)
    s.openai = MockOpenAI(api_key=MOCK_API_KEY, reply=REPLY, chunk_delay=0.2)
    s.extra_env = {"DEFAULT_LOCALE": "pt-BR"}  # the compose default
    s.start()
    yield s
    s.stop()


@pytest.fixture(scope="module")
def browser(stack):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        unavailable("python package 'playwright' is not installed")
    pw = sync_playwright().start()
    try:
        br = pw.chromium.launch(args=[
            f"--host-resolver-rules=MAP {MOCK_HOST} 127.0.0.1",
            "--use-fake-device-for-media-stream",
            "--use-fake-ui-for-media-stream",
        ])
    except Exception as exc:
        pw.stop()
        unavailable(f"Chromium for Playwright is unavailable: {str(exc).splitlines()[0]}")
    yield br
    br.close()
    pw.stop()


def _new_context(browser, stack, probes: list, **kwargs):
    ctx = browser.new_context(viewport=VIEWPORT, **kwargs)
    probe = Probe(ctx, stack)
    probes.append(probe)
    return ctx, probe


@pytest.fixture(scope="module")
def probes():
    return []


@pytest.fixture()
def anon(browser, stack, probes):
    """Fresh anonymous context (login page tests)."""
    ctx, probe = _new_context(browser, stack, probes)
    page = ctx.new_page()
    yield page, probe, ctx
    ctx.close()


def _sign_in(page, stack) -> None:
    stack.oidc.scenario = "success"
    stack.oidc.email = "user@example.com"
    page.goto(f"{stack.base_url}/auth")
    page.wait_for_load_state("networkidle")
    click_sso(page)
    page.wait_for_url(re.compile(r"^(?!.*/auth).*$"), timeout=30000)
    page.wait_for_function("() => !!localStorage.token", timeout=20000)
    page.wait_for_load_state("networkidle")


@pytest.fixture(scope="module")
def session(browser, stack, probes):
    """Signed-in administrator (first user). Yields a dict with page, ctx, probe, token."""
    ctx, probe = _new_context(browser, stack, probes)
    ctx.grant_permissions(["microphone", "clipboard-read", "clipboard-write"], origin=stack.base_url)
    page = ctx.new_page()
    _sign_in(page, stack)
    page.wait_for_timeout(2500)  # a changelog popup, if any, would be open by now
    state = {
        "page": page, "ctx": ctx, "probe": probe, "stack": stack,
        "token": page.evaluate("localStorage.token"),
        "popup_text": page.locator("[role=dialog]").all_inner_texts(),
        "first_login_requests": len(probe.requests),
    }
    yield state
    ctx.close()


def _goto(page, stack, path: str) -> None:
    page.goto(f"{stack.base_url}{path}")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(800)


def _open_settings(page, stack) -> None:
    _goto(page, stack, "/")
    page.locator("button[aria-label='User Menu']").first.click()
    page.locator("[role=menu]").get_by_role("button", name=re.compile(r"^(Configura|Settings)")).first.click()
    page.locator("#settings-tabs-container").wait_for(state="visible", timeout=10000)


def _settings_tab(page, name: str) -> None:
    page.locator("#settings-tabs-container > button").filter(has_text=re.compile(name)).first.click()
    page.wait_for_timeout(700)


def _walk_tabs(page, container: str, label: str) -> dict[str, str]:
    """Click every tab of a settings container and return the visible text of each.

    The "Admin" shortcut of the user settings navigates away, so the walk stops there.
    """
    out: dict[str, str] = {}
    start = page.url
    tabs = page.locator(f"{container} > button")
    for i in range(tabs.count()):
        tabs.nth(i).click()
        page.wait_for_timeout(500)
        if page.url != start:
            break
        out[f"{label}-{i}"] = _visible_text(page)
    return out


def _visible_text(page) -> str:
    return page.evaluate("() => document.body.innerText")


def _to_login(page, stack) -> None:
    page.goto(f"{stack.base_url}/auth")
    page.wait_for_load_state("networkidle")
    page.locator(".rocket-intro").first.wait_for(state="visible", timeout=30000)


# ------------------------------------------------------------------ 7.1 name


def test_name_is_rocket_and_never_rocket_web(session, anon, stack):
    page_login, _, _ = anon
    _to_login(page_login, stack)
    pass_intro(page_login)
    texts = {"login": _visible_text(page_login)}
    assert "Rocket" in page_login.title()
    assert ROCKET_WEB.search(page_login.title()) is None

    page = session["page"]
    _goto(page, stack, "/")
    assert ROCKET_WEB.search(page.title()) is None and "Rocket" in page.title()
    texts["chat"] = _visible_text(page)

    _open_settings(page, stack)
    _settings_tab(page, r"^\s*(Sobre|About)")
    about = _visible_text(page)
    texts["about"] = about
    assert "Rocket" in about, "About must show the Rocket name"
    texts.update(_walk_tabs(page, "#settings-tabs-container", "settings"))

    _goto(page, stack, "/admin/settings")
    texts.update(_walk_tabs(page, "#admin-settings-tabs-container", "admin"))
    for where, text in texts.items():
        m = ROCKET_WEB.search(text)
        assert m is None, f"term {m.group(0)!r} visible on {where}"


# ------------------------------------------------------------------ 7.2 brand


def test_brand_palette_and_local_fonts(anon, stack):
    page, probe, ctx = anon
    start = len(probe.requests)
    _to_login(page, stack)
    pass_intro(page)
    css = page.evaluate(
        "() => { const s = getComputedStyle(document.documentElement);"
        " return ['--color-black-bg', '--color-gold-primary', '--color-warm-white']"
        ".map(n => s.getPropertyValue(n).trim().toUpperCase()); }"
    )
    assert css == ["#0B0C0E", "#D4AF37", "#F5F1E8"], f"rocket-tokens.css palette not loaded: {css}"
    logo = page.locator("img[alt='Rocket']").first
    logo.wait_for(state="visible", timeout=10000)
    assert page.evaluate("() => [...document.images].filter(i => i.alt === 'Rocket').every(i => i.complete && i.naturalWidth > 0)")
    # the SVG favicon of the brand is served from the same origin
    icon = page.evaluate("() => [...document.querySelectorAll('link[rel~=icon]')].map(l => l.href)")
    assert icon and all(h.startswith(stack.base_url) for h in icon), icon
    for href in icon:
        assert ctx.request.get(href).status == 200, href

    loaded = page.evaluate(
        "async (fonts) => { const out = {}; for (const f of fonts) {"
        " const faces = await document.fonts.load(`16px \"${f}\"`);"
        " out[f] = faces.length > 0 && faces.every(x => x.status === 'loaded'); } return out; }",
        list(FONTS),
    )
    assert all(loaded.values()), f"fonts not loaded from local files: {loaded}"
    fonts = [u for t, u in probe.requests[start:] if t == "font" or u.endswith(".woff2")]
    assert fonts, "no font request observed"
    assert all(u.startswith(f"{stack.base_url}/assets/fonts/") for u in fonts), fonts
    assert probe.external(start) == []


# ------------------------------------------------------------------ 7.3 contrast

_CONTRAST_JS = """
() => {
  const cv = document.createElement('canvas'); cv.width = cv.height = 1;
  const c2 = cv.getContext('2d', { willReadFrequently: true });
  const rgba = (css) => { c2.clearRect(0, 0, 1, 1); c2.fillStyle = '#000'; c2.fillStyle = css;
    c2.fillRect(0, 0, 1, 1); const d = c2.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const over = (top, bottom) => { const a = top[3];
    return [0, 1, 2].map(i => top[i] * a + bottom[i] * (1 - a)).concat([1]); };
  const bgOf = (el) => { const chain = []; for (let e = el; e; e = e.parentElement) chain.push(e);
    let acc = [255, 255, 255, 1];
    const dark = document.documentElement.classList.contains('dark');
    if (dark) acc = [11, 12, 14, 1];
    for (const e of chain.reverse()) { const b = rgba(getComputedStyle(e).backgroundColor); if (b[3] > 0) acc = over(b, acc); }
    return acc; };
  const lum = (c) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  const sel = ['#response-content-container p', '#response-content-container li', '#response-content-container h1'];
  const out = {};
  for (const s of sel) { const el = document.querySelector(s); if (!el) { out[s] = null; continue; }
    const fg = rgba(getComputedStyle(el).color); const bg = bgOf(el);
    out[s] = Math.round(ratio(over(fg, bg), bg) * 100) / 100; }
  out.theme = document.documentElement.className;
  return out;
}
"""


@pytest.fixture(scope="module")
def seeded_chat(session, stack):
    mid, uid = str(uuid.uuid4()), str(uuid.uuid4())
    now = int(time.time())
    chat = {"chat": {"title": "rocket-e2e", "models": ["mock-model"], "history": {"currentId": mid, "messages": {
        uid: {"id": uid, "parentId": None, "childrenIds": [mid], "role": "user", "content": "oi", "timestamp": now},
        mid: {"id": mid, "parentId": uid, "childrenIds": [], "role": "assistant", "content": REPLY,
              "model": "mock-model", "done": True, "timestamp": now}}},
        "messages": [], "timestamp": now * 1000}}
    headers = {"Authorization": f"Bearer {session['token']}"}
    r = session["ctx"].request.fetch(f"{stack.base_url}/api/v1/chats/new", method="POST", headers=headers, data=chat)
    assert r.ok, "could not seed the chat"
    return r.json()["id"]


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_body_text_contrast_light_and_dark(session, stack, seeded_chat, theme):
    page = session["page"]
    _goto(page, stack, "/")  # let the session check finish: aborting it signs the page out
    page.evaluate("t => localStorage.setItem('theme', t)", theme)
    try:
        _goto(page, stack, f"/c/{seeded_chat}")
        page.locator("#response-content-container p").first.wait_for(state="visible", timeout=15000)
        res = page.evaluate(_CONTRAST_JS)
        assert theme in res["theme"].split(), f"theme {theme!r} not applied: {res['theme']!r}"
        measured = {k: v for k, v in res.items() if k != "theme"}
        assert measured["#response-content-container p"] is not None
        low = {k: v for k, v in measured.items() if v is not None and v < 4.5}
        assert low == {}, f"contrast below 4.5:1 in {theme} mode: {low}"
    finally:
        page.evaluate("() => localStorage.removeItem('theme')")


# ------------------------------------------------------------------ 7.4 credit


def test_web_credit_on_login_and_about(anon, session, stack):
    page, _, _ = anon
    _to_login(page, stack)
    pass_intro(page)
    credit = page.get_by_test_id("web-credit")
    assert credit.is_visible()
    assert "Powered by" in credit.inner_text() and "Open WebUI" in credit.inner_text()

    p = session["page"]
    _open_settings(p, stack)
    _settings_tab(p, r"^\s*(Sobre|About)")
    about = p.get_by_test_id("web-credit")
    assert about.is_visible()
    assert "Powered by" in about.inner_text() and "Open WebUI" in about.inner_text()
    text = _visible_text(p)
    assert re.search(r"v\d+\.\d+\.\d+", text), "Rocket version missing in About"
    assert re.search(r"Open WebUI v0\.6\.5", text), "base version missing in About"


# ------------------------------------------------------------------ 7.5 SSO only


def test_login_offers_only_the_sso_button(anon, stack):
    page, _, ctx = anon
    _to_login(page, stack)
    pass_intro(page)
    page.get_by_role("button", name=re.compile("SSO")).first.wait_for(state="visible", timeout=15000)
    assert page.locator("input:visible").count() == 0, "login must have no form fields"
    assert page.locator("input[type=password], input[type=email]").count() == 0
    buttons = [b.strip() for b in page.locator("button:visible").all_inner_texts() if b.strip()]
    assert all("SSO" in b for b in buttons), f"unexpected buttons on login: {buttons}"
    body = _visible_text(page)
    assert not re.search(r"sign up|cadastr|criar conta|esqueceu", body, re.I), body[:300]
    # the local sign-in API is closed too
    r = ctx.request.post(f"{stack.base_url}/api/v1/auths/signin",
                         data={"email": "user@example.com", "password": "not-a-real-password"})
    assert r.status in (400, 401, 403, 404, 405), r.status
    r = ctx.request.post(f"{stack.base_url}/api/v1/auths/signup",
                         data={"name": "x", "email": "x@example.com", "password": "not-a-real-password"})
    assert r.status in (400, 401, 403, 404, 405), r.status


# ------------------------------------------------------------------ 7.6 failure


def test_sso_failure_shows_ptbr_message_without_session(anon, stack):
    page, _, ctx = anon
    page.goto(f"{stack.base_url}/auth#token=invalid-token-for-the-test")
    # pt-BR (default interface language) of "Could not sign in. Please try again."
    toast = page.locator("[data-sonner-toast]").filter(has_text="Não foi possível entrar. Tente novamente.")
    toast.first.wait_for(state="visible", timeout=20000)
    assert page.evaluate("localStorage.getItem('token')") is None
    assert ctx.request.get(f"{stack.base_url}/api/v1/auths/").status in (401, 403)


# ------------------------------------------------------------------ 7.8 domains


def test_allowed_domains_field_saves_with_confirmation(session, stack):
    page, ctx = session["page"], session["ctx"]
    headers = {"Authorization": f"Bearer {session['token']}"}
    url = f"{stack.base_url}/api/v1/rocket/allowed-domains"
    original = ctx.request.get(url, headers=headers).json()["domains"]
    try:
        _goto(page, stack, "/admin/settings")
        field = page.get_by_placeholder("example.com, example.org")
        field.wait_for(state="visible", timeout=15000)
        assert field.input_value() == ", ".join(original)
        field.fill("example.com, example.org")
        page.get_by_role("button", name=re.compile(r"^(Salvar|Save)")).first.click()
        page.locator("[data-sonner-toast]").filter(has_text=re.compile(r"salvas com sucesso|saved successfully", re.I)) \
            .first.wait_for(state="visible", timeout=15000)
        assert ctx.request.get(url, headers=headers).json()["domains"] == ["example.com", "example.org"]
    finally:
        ctx.request.fetch(url, method="PUT", headers=headers, data={"domains": original})
    assert ctx.request.get(url, headers=headers).json()["domains"] == original


# ------------------------------------------------------------------ 7.9 API key


def test_personal_api_key_is_generated_and_works(session, stack):
    page, ctx = session["page"], session["ctx"]
    _open_settings(page, stack)
    _settings_tab(page, r"^\s*(Conta|Account)")
    page.locator(
        "xpath=//div[normalize-space()='Chaves API' or normalize-space()='API keys']/following-sibling::button"
    ).first.click()
    page.get_by_role("button", name=re.compile(r"Criar nova chave secreta|Create new secret key")).first.click()
    page.locator("[data-sonner-toast]").filter(has_text=re.compile(r"Chave API criada|API Key created", re.I)) \
        .first.wait_for(state="visible", timeout=15000)
    page.wait_for_function(
        "() => [...document.querySelectorAll('input')].some(i => (i.value || '').startsWith('sk-'))", timeout=10000
    )
    key = page.evaluate("() => [...document.querySelectorAll('input')].map(i => i.value).find(v => (v || '').startsWith('sk-'))")
    assert key and len(key) > 20
    ok = ctx.request.get(f"{stack.base_url}/api/v1/rocket/key-status", headers={"Authorization": f"Bearer {key}"})
    assert ok.status == 200 and ok.json()["role"] == "admin"


# ------------------------------------------------------------------ 7.10 changelog, GitHub


def test_no_changelog_popup_and_no_github_request(session, stack):
    assert not any(re.search(r"What.s New|Novidades|changelog", t, re.I) for t in session["popup_text"]), \
        session["popup_text"]
    page, probe = session["page"], session["probe"]
    start = len(probe.requests)
    _open_settings(page, stack)
    _settings_tab(page, r"^\s*(Sobre|About)")
    page.get_by_role("button", name=re.compile(r"Verificar atualiza|Check for updates")).first.click()
    page.wait_for_timeout(1500)
    _goto(page, stack, "/admin/settings")
    page.wait_for_timeout(1500)
    github = [u for _, u in probe.requests if re.search(r"github|githubusercontent", urlparse(u).netloc)]
    assert github == [], github
    # the update check is answered by the Rocket server itself: nothing newer exists
    updates = [u for _, u in probe.requests[start:] if "/api/version/updates" in u]
    assert all(u.startswith(stack.base_url) for u in updates)
    r = session["ctx"].request.get(f"{stack.base_url}/api/version/updates",
                                   headers={"Authorization": f"Bearer {session['token']}"})
    assert r.json()["current"] == r.json()["latest"]


# ------------------------------------------------------------------ 7.12, 7.15 language


def test_default_language_is_ptbr_and_not_saved(anon, stack):
    page, _, ctx = anon
    _to_login(page, stack)
    pass_intro(page)
    select = page.locator("#rocket-login-lang")
    select.wait_for(state="attached", timeout=20000)
    cfg = ctx.request.get(f"{stack.base_url}/api/config").json()
    assert cfg.get("default_locale") == "pt-BR", f"DEFAULT_LOCALE not served: {cfg.get('default_locale')!r}"
    page.wait_for_function("() => document.querySelector('#rocket-login-lang')?.value === 'pt-BR'", timeout=10000)
    assert select.input_value() == "pt-BR"
    assert page.evaluate("localStorage.getItem('locale')") is None, "locale must only be saved when the user switches"
    assert page.get_by_role("button", name=re.compile("Continuar com SSO")).first.is_visible()


def test_language_switch_on_login_and_in_settings_is_saved(anon, session, stack):
    page, _, _ = anon
    _to_login(page, stack)
    pass_intro(page)
    page.locator("#rocket-login-lang").select_option("en-US")
    page.get_by_role("button", name=re.compile("Continue with SSO")).first.wait_for(state="visible", timeout=10000)
    assert page.evaluate("localStorage.getItem('locale')") == "en-US"
    page.reload()
    page.wait_for_load_state("networkidle")
    pass_intro(page)
    assert page.get_by_role("button", name=re.compile("Continue with SSO")).first.is_visible()

    p = session["page"]
    _open_settings(p, stack)
    _settings_tab(p, r"^\s*(Geral|General)")
    lang = p.locator("select").filter(has=p.locator("option[value='en-US']"))
    try:
        lang.first.select_option("en-US")
        p.wait_for_timeout(800)
        assert p.evaluate("localStorage.getItem('locale')") == "en-US"
        p.locator("#settings-tabs-container > button").filter(has_text=re.compile(r"^\s*About")).first \
            .wait_for(state="visible", timeout=10000)
    finally:
        lang = p.locator("select").filter(has=p.locator("option[value='pt-BR']"))
        lang.first.select_option("pt-BR")
        p.wait_for_timeout(500)
        assert p.evaluate("localStorage.getItem('locale')") == "pt-BR"


# ------------------------------------------------------------------ 7.16, 7.17 intro, login


def test_intro_phrase_single_line_and_continue_arrow(anon, stack):
    page, _, _ = anon
    _to_login(page, stack)
    phrase = page.locator(".rocket-phrase")
    page.wait_for_function(
        "() => [...document.querySelectorAll('.rocket-phrase .part')].every(p => getComputedStyle(p).opacity === '1')",
        timeout=15000,
    )
    page.wait_for_function(
        "() => document.querySelector('.rocket-phrase')?.innerText.includes('Potencial humano')", timeout=15000
    )
    text = phrase.inner_text()
    for part in ("Potencial humano.", "Inteligência artificial.", "Propósito institucional."):  # pt-BR UI
        assert part in text, f"{part!r} not in {text!r}"
    tops = page.evaluate(
        "() => [...document.querySelectorAll('.rocket-phrase .part')].map(p => Math.round(p.getBoundingClientRect().top))"
    )
    assert len(tops) == 3 and len(set(tops)) == 1, f"phrase is not on a single line: {tops}"
    arrow = page.locator(".rocket-intro button[aria-label]").first
    arrow.wait_for(state="visible", timeout=10000)
    assert arrow.get_attribute("aria-label") == "Continuar"
    # shown once: the phrase is not rebuilt (same text, no new animation) while waiting
    page.wait_for_timeout(1500)
    assert phrase.inner_text() == text


def test_dark_login_after_continue(anon, stack):
    page, _, _ = anon
    _to_login(page, stack)
    page.locator(".rocket-intro button[aria-label]").first.click()
    page.locator(".rocket-intro").first.wait_for(state="hidden", timeout=10000)
    page.get_by_role("button", name=re.compile("SSO")).first.wait_for(state="visible", timeout=15000)
    assert page.locator("#rocket-login-lang").count() == 1
    bg = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
    nums = [int(x) for x in re.findall(r"\d+", bg)[:3]]
    assert sum(nums) / 3 < 60, f"login page is not dark: {bg}"
    vertical = page.evaluate(
        "() => [...document.images].filter(i => i.alt === 'Rocket' && i.naturalHeight > 0 && "
        "i.getClientRects().length > 0).map(i => [i.currentSrc, i.naturalWidth, i.naturalHeight])"
    )
    assert vertical, "Rocket logo not visible on the login page"
    assert any("vertical" in src or h >= w * 0.6 for src, w, h in vertical), f"no vertical logo: {vertical}"


# ------------------------------------------------------------------ 7.13 speech to text


def test_speech_to_text_inserts_transcribed_text(session, stack):
    page = session["page"]
    uploads: list[bytes] = []

    def fake_transcription(route):
        uploads.append(route.request.post_data_buffer or b"")
        route.fulfill(status=200, content_type="application/json",
                      body='{"text": "%s", "filename": "recording.wav"}' % TRANSCRIPT)

    page.route("**/api/v1/audio/transcriptions", fake_transcription)
    try:
        _goto(page, stack, "/")
        page.locator("#voice-input-button").wait_for(state="visible", timeout=15000)
        page.locator("#voice-input-button").click()
        page.get_by_role("button", name=re.compile(r"^(Confirmar|Confirm)$")).wait_for(state="visible", timeout=15000)
        page.wait_for_timeout(1200)  # the fake microphone records a beep
        page.get_by_role("button", name=re.compile(r"^(Confirmar|Confirm)$")).click()
        page.wait_for_function(
            f"() => (document.getElementById('chat-input')?.innerText || '').includes('{TRANSCRIPT}')", timeout=20000
        )
    finally:
        page.unroute("**/api/v1/audio/transcriptions")
    assert uploads and b"recording.wav" in uploads[0] and len(uploads[0]) > 1000, "audio was not uploaded"


# ------------------------------------------------------------------ 9.4 chat streaming


def test_chat_streams_markdown_with_code_block_and_copy(session, stack):
    page = session["page"]
    _goto(page, stack, "/")
    box = page.locator("#chat-input")
    box.wait_for(state="visible", timeout=20000)
    page.wait_for_function("() => document.body.innerText.includes('mock-model')", timeout=20000)
    box.click()
    page.keyboard.type("Responda em Markdown")
    page.keyboard.press("Enter")
    container = page.locator("#response-content-container").last
    container.wait_for(state="attached", timeout=30000)
    sizes: list[int] = []
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        n = len(container.inner_text())
        if not sizes or n != sizes[-1]:
            sizes.append(n)
        if page.locator("button.copy-code-button").count() and "End of response" in container.inner_text():
            break
        page.wait_for_timeout(150)
    growing = [s for s in sizes if s > 0]
    assert len(growing) >= 4 and growing == sorted(growing), f"text did not stream progressively: {sizes}"
    assert container.locator("h1").inner_text().strip() == "Response title"
    assert container.locator("strong").first.inner_text() == "negrito"
    assert container.locator("ul li").count() == 2
    assert container.locator("table").count() == 1 and container.locator("td").count() == 2
    assert CODE in container.locator(".cm-content").first.inner_text()
    page.evaluate("() => navigator.clipboard.writeText('')")
    page.locator("button.copy-code-button").last.click()
    page.wait_for_function("() => navigator.clipboard.readText().then(t => t.length > 0)", timeout=10000)
    assert page.evaluate("() => navigator.clipboard.readText()").strip() == CODE
    assert page.locator("button.copy-code-button").last.inner_text().strip() in ("Copiado", "Copied")
    assert any(r["body"].get("stream") for r in stack.openai.requests if r["path"].endswith("/chat/completions"))


# ------------------------------------------------------------------ 9.5 console, 7.14 network


def test_no_console_errors_on_chat_settings_and_admin(session, stack, seeded_chat):
    page, probe = session["page"], session["probe"]
    start = len(probe.errors)
    _goto(page, stack, "/")
    _goto(page, stack, f"/c/{seeded_chat}")
    _open_settings(page, stack)
    _walk_tabs(page, "#settings-tabs-container", "settings")
    _goto(page, stack, "/admin/settings")
    _walk_tabs(page, "#admin-settings-tabs-container", "admin")
    _goto(page, stack, "/admin/users")
    assert probe.errors[start:] == [], probe.errors[start:]


def test_no_external_requests_across_pages(session, stack, seeded_chat):
    """7.14: login -> chat -> settings -> admin load everything from the Rocket origin."""
    page, probe = session["page"], session["probe"]
    start = len(probe.requests)
    _goto(page, stack, "/auth")
    _goto(page, stack, "/")
    _goto(page, stack, f"/c/{seeded_chat}")
    _open_settings(page, stack)
    _settings_tab(page, r"^\s*(Sobre|About)")
    _goto(page, stack, "/admin/settings")
    _goto(page, stack, "/admin/users")
    seen = probe.requests[start:]
    assert len(seen) > 20, "the pages did not load anything"
    kinds = {t for t, _ in seen}
    assert {"script", "stylesheet", "font"} & kinds
    assert probe.external(start) == [], probe.external(start)


def test_zz_no_external_request_in_the_whole_run(probes):
    """Every context of this module, including the anonymous login pages."""
    assert probes, "no probe was created"
    external = [u for p in probes for u in p.external()]
    assert external == [], external
