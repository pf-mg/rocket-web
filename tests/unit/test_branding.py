"""Unit tests de marca do Rocket Web (checagens estáticas dos fontes).

**Validates: Requirements 3.4, 4.1, 4.4, 4.5, 10.6**
"""
import re
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parents[2]
APP_HTML = WEB / "src" / "app.html"
ENV_PY = WEB / "backend" / "open_webui" / "env.py"
MAIN_PY = WEB / "backend" / "open_webui" / "main.py"
AUTH_PAGE = WEB / "src" / "routes" / "auth" / "+page.svelte"
ABOUT = WEB / "src" / "lib" / "components" / "chat" / "Settings" / "About.svelte"
WEB_CREDIT = WEB / "src" / "lib" / "components" / "common" / "WebCredit.svelte"
TOKENS = WEB / "src" / "rocket-tokens.css"
THEME = WEB / "src" / "rocket-theme.css"


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


# ---------- Nome "Rocket" ----------

def test_app_html_title_is_rocket():
    assert re.search(r"<title>\s*Rocket\s*</title>", read(APP_HTML))


def test_app_html_meta_use_rocket():
    html = read(APP_HTML)
    assert re.search(r'name="description"\s+content="Rocket"', html)
    assert re.search(r'name="apple-mobile-web-app-title"\s+content="Rocket"', html)


def test_app_html_has_no_open_webui_name():
    assert "Open WebUI" not in read(APP_HTML)


def test_default_webui_name_is_plain_rocket():
    env = read(ENV_PY)
    assert re.search(r'^WEBUI_NAME\s*=\s*os\.environ\.get\("WEBUI_NAME",\s*"Rocket"\)\s*$', env, re.M)
    assert "(Open WebUI)" not in env


def test_manifest_name_comes_from_webui_name():
    main = read(MAIN_PY)
    block = main[main.index('@app.get("/manifest.json")'):]
    block = block[: block.index("@app.get", 10)]
    assert '"name": app.state.WEBUI_NAME' in block
    assert '"short_name": app.state.WEBUI_NAME' in block
    assert "app.state.WEBUI_NAME = WEBUI_NAME" in main


def test_login_page_uses_webui_name_and_no_hardcoded_brand():
    page = read(AUTH_PAGE)
    assert "$WEBUI_NAME" in page
    assert "Open WebUI" not in page


# ---------- Ausência de "Rocket web" ----------

@pytest.mark.parametrize("path", [APP_HTML, ENV_PY, AUTH_PAGE, ABOUT, WEB_CREDIT])
def test_no_rocket_web_in_user_facing_sources(path):
    # Texto exibível "Rocket web"; o identificador interno Rocket_Web (comentário) não conta.
    assert not re.search(r"rocket[ \-]+web\b", read(path), re.I), path.name


def test_no_rocket_web_in_manifest_block():
    main = read(MAIN_PY)
    block = main[main.index('@app.get("/manifest.json")'):]
    block = block[: block.index("@app.get", 10)]
    assert not re.search(r"rocket[ \-]+web\b", block, re.I)


# ---------- Web_Credit ----------

def test_web_credit_component_text_and_link():
    src = read(WEB_CREDIT)
    assert "Powered by" in src
    assert "Open WebUI" in src
    assert 'href="https://openwebui.com"' in src


def test_web_credit_shown_on_login_and_about():
    for page in (AUTH_PAGE, ABOUT):
        src = read(page)
        assert "WebCredit.svelte" in src
        assert "<WebCredit" in src


# ---------- Contraste ----------

def _hex(css: str, name: str) -> str:
    m = re.search(rf"{re.escape(name)}\s*:\s*(#[0-9a-fA-F]{{6}})", css)
    assert m, name
    return m.group(1)


def _lum(h: str) -> float:
    rgb = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a: str, b: str) -> float:
    la, lb = _lum(a), _lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def test_contrast_helper_known_values():
    assert contrast("#000000", "#FFFFFF") == pytest.approx(21.0)
    assert contrast("#777777", "#777777") == pytest.approx(1.0)


def test_light_palette_body_text_contrast():
    t = read(TOKENS)
    bg = _hex(t, "--color-light-bg")
    for name in ("--color-ink-on-light", "--color-gray-on-light",
                 "--color-gold-on-light", "--color-cyan-on-light"):
        assert contrast(_hex(t, name), bg) >= 4.5, name


def test_dark_palette_body_text_contrast():
    t = read(TOKENS)
    bg = _hex(t, "--color-black-bg")
    for name in ("--color-warm-white", "--color-gray-neutral-1",
                 "--color-gold-primary", "--color-cyan-accent", "--color-error-text"):
        assert contrast(_hex(t, name), bg) >= 4.5, name


def test_theme_text_steps_contrast_light_and_dark():
    theme = read(THEME)
    light = theme[theme.index(":root:not(.dark)"):theme.index(".dark {")]
    dark = theme[theme.index(".dark {"):]
    dark = dark[: dark.index("}")]
    for step in ("400", "500", "600", "700", "800", "900"):
        fg = _hex(light, f"--color-gray-{step}")
        for bg in ("#ffffff", _hex(light, "--color-gray-50")):
            assert contrast(fg, bg) >= 4.5, f"light gray-{step} on {bg}"
    for step in ("50", "100", "200", "300", "400", "500"):
        fg = _hex(dark, f"--color-gray-{step}")
        for bgstep in ("900", "850", "800"):
            bg = _hex(dark, f"--color-gray-{bgstep}")
            assert contrast(fg, bg) >= 4.5, f"dark gray-{step} on gray-{bgstep}"
