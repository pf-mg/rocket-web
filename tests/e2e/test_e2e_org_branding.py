"""E2E: the three Org_Branding scenarios (task 12.11, spec rocket-web-svelte5).

Validates: Requirements 13.26, 13.27, 13.28, 13.29

Each scenario runs in its own ISOLATED container (own pgvector sidecar, own
network, free 127.0.0.1 port, Mock_OIDC instead of a real identity provider).
The running local stack is never touched and no real organization files are read:
the Org_Branding directories are built in temporary folders from the neutral
sample in docs/org-branding-sample/ and mounted read-only.

  1. directory absent        -> only the Rocket identity, brand gradient, no broken image.
  2. logo + slides + manifest -> logos, Web_Credit, slides with the manifest alt text,
                                 one static slide with prefers-reduced-motion.
  3. invalid files + valid   -> invalid ones ignored (English log lines with the file
                                 names), page works, valid ones shown.

Skips (with the reason) when Docker, the image or Playwright are missing; with
ROCKET_WEB_E2E_STRICT=1 a missing prerequisite fails instead.
ROCKET_WEB_IMAGE selects the image (it must contain the current frontend).

Run: ROCKET_WEB_IMAGE=rocket-web:<tag> python -m pytest tests/e2e/test_e2e_org_branding.py -rs
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from helpers_sso import (  # noqa: E402
    MOCK_API_KEY,
    MOCK_HOST,
    REPO,
    Stack,
    click_sso,
    pass_intro,
    require_browser,
    require_docker_image,
    unavailable,
)
from helpers_sso import _free_port  # noqa: E402
from pgvector_sidecar import PgvectorSidecar  # noqa: E402
from fixtures.mock_oidc import DEFAULT_CLIENT_ID, DEFAULT_CLIENT_SECRET  # noqa: E402

SAMPLE = REPO / "docs" / "org-branding-sample"
ORG_NAME = "Example Organization"
ALT_1 = "Geometric shapes in blue and gold"
ALT_2 = "Geometric shapes in green and blue"
GENERIC_ALT = "Imagem institucional"  # pt-BR (default UI language) of "Institutional image"
SLIDE_PATH = "/api/v1/rocket/branding/slides/"
ABSENT_DIR = "/app/org-branding-absent"
MOUNT = "/app/org-branding-e2e"


class BrandingStack(Stack):
    """Stack whose Org_Branding directory is a read-only mount (or absent)."""

    def __init__(self, image: str, org_dir: Path | None):
        super().__init__(image)
        self.org_dir = org_dir

    def start(self) -> "BrandingStack":
        self.oidc.start("0.0.0.0")
        self.openai.start("0.0.0.0")
        oidc_port = self.oidc._server.server_address[1]
        openai_port = self.openai._server.server_address[1]
        env = {
            "WEBUI_SECRET_KEY": "e2e-not-a-real-secret",
            "WEBUI_NAME": "Rocket",
            "WEBUI_URL": self.base_url,
            "ENABLE_SIGNUP": "false",
            "ENABLE_LOGIN_FORM": "false",
            "ENABLE_OAUTH_SIGNUP": "true",
            "OAUTH_CLIENT_ID": DEFAULT_CLIENT_ID,
            "OAUTH_CLIENT_SECRET": DEFAULT_CLIENT_SECRET,
            "OPENID_PROVIDER_URL": f"http://{MOCK_HOST}:{oidc_port}/.well-known/openid-configuration",
            "OPENID_REDIRECT_URI": f"{self.base_url}/oauth/oidc/callback",
            "OAUTH_PROVIDER_NAME": "SSO",
            "OAUTH_SCOPES": "openid email profile",
            "OAUTH_ALLOWED_DOMAINS": "*",
            "ENABLE_OLLAMA_API": "false",
            "OPENAI_API_BASE_URL": f"http://{MOCK_HOST}:{openai_port}/v1",
            "OPENAI_API_KEY": MOCK_API_KEY,
            "OFFLINE_MODE": "true",
            "SCARF_NO_ANALYTICS": "true",
            "DO_NOT_TRACK": "true",
            "ANONYMIZED_TELEMETRY": "false",
            "ROCKET_ORG_BRANDING_DIR": MOUNT if self.org_dir else ABSENT_DIR,
        }
        try:
            self.pg = PgvectorSidecar(self.docker).start()
        except RuntimeError as exc:
            self.stop()
            pytest.fail(str(exc))
        env.update(self.pg.env())
        cmd = [self.docker, "run", "-d", "--name", self.name, "--network", self.pg.network,
               "--add-host", f"{MOCK_HOST}:host-gateway",
               "-p", f"127.0.0.1:{self.port}:8080"]
        if self.org_dir:
            cmd += ["-v", f"{self.org_dir.resolve().as_posix()}:{MOUNT}:ro"]
        for k, v in env.items():
            cmd += ["-e", f"{k}={v}"]
        cmd.append(self.image)
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            self.stop()
            pytest.fail(f"docker run failed: {r.stderr.strip()}")
        self.wait_healthy()
        return self

    def logs(self) -> str:
        r = subprocess.run([self.docker, "logs", self.name], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        return r.stdout + r.stderr


def _image_has_org_frontend(image: str) -> bool:
    r = subprocess.run(
        ["docker", "run", "--rm", "--entrypoint", "sh", image, "-c",
         "grep -rl org-identity /app/build/_app | head -n 1"],
        capture_output=True, text=True, timeout=120,
    )
    return bool(r.stdout.strip())


@pytest.fixture(scope="module")
def image():
    name = require_docker_image()
    if not _image_has_org_frontend(name):
        unavailable(f"image {name!r} does not contain the Org_Branding frontend; rebuild it or set ROCKET_WEB_IMAGE")
    return name


@pytest.fixture(scope="module")
def browser():
    pw, br = require_browser()
    yield br
    br.close()
    pw.stop()


@pytest.fixture(scope="module")
def tmp_root():
    root = Path(tempfile.mkdtemp(prefix="rocket-org-branding-e2e-"))
    yield root
    shutil.rmtree(root, ignore_errors=True)


def _make_valid_dir(root: Path, name: str) -> Path:
    d = root / name
    shutil.copytree(SAMPLE, d)
    (d / "README.md").unlink(missing_ok=True)  # not part of a real Org_Branding
    d.chmod(0o755)
    return d


def _make_invalid_dir(root: Path) -> Path:
    d = _make_valid_dir(root, "invalid")
    # logo-light.svg: valid but with a script and an event handler (must be stripped, not rejected)
    (d / "logo-light.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="64" viewBox="0 0 240 64">'
        '<script>window.__pwned=1</script>'
        '<circle cx="32" cy="32" r="24" fill="#1A3A6B" onload="window.__pwned=1"/>'
        '<rect x="72" y="22" width="150" height="20" rx="4" fill="#1A3A6B"/></svg>',
        encoding="utf-8",
    )
    # logo-dark: SVG with DOCTYPE/entity (rejected) and a corrupt PNG (rejected)
    (d / "logo-dark.svg").write_text(
        '<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY x "boom">]>'
        '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><text>&x;</text></svg>',
        encoding="utf-8",
    )
    (d / "logo-dark.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"corrupt-not-a-real-png" * 8)
    # slides: text and truncated bytes under image extensions; unsupported extensions are skipped
    slides = d / "slides"
    (slides / "bad-content.png").write_text("this is not an image", encoding="utf-8")
    (slides / "truncated.jpg").write_bytes(b"\xff\xd8\xff\xe0" + b"\x00" * 16)
    (slides / "notes.txt").write_text("not a slide", encoding="utf-8")
    # manifest: invalid fields next to valid ones
    (d / "branding.json").write_text(
        json.dumps({
            "display_name": ORG_NAME,
            "accent_light": "#101010",  # contrast with the light text color below 4.5:1
            "accent_dark": "red",       # not #rrggbb
            "alt": {
                "slide-1.webp": ALT_1,
                "slide-2.webp": "<b>markup is refused</b>",
                "ghost.webp": "unknown file",
            },
        }),
        encoding="utf-8",
    )
    return d


class Watch:
    """Console errors, page errors and failed same-origin responses of one page."""

    def __init__(self, page, base_url: str):
        self.problems: list[str] = []
        self.base_url = base_url
        page.on("console", lambda m: self.problems.append(f"console: {m.text[:200]}") if m.type == "error" else None)
        page.on("pageerror", lambda e: self.problems.append(f"pageerror: {str(e)[:200]}"))
        page.on(
            "response",
            lambda r: self.problems.append(f"HTTP {r.status} {r.url[:120]}")
            if r.url.startswith(base_url) and r.status >= 400 and r.request.resource_type != "document"
            and "/api/v1/auths/" not in r.url
            else None,
        )


def _broken_images(page) -> list[str]:
    return page.evaluate(
        "() => [...document.images].filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.src.slice(0, 120))"
    )


def _visible_alts(page, selector: str) -> list[str]:
    return [
        img.get_attribute("alt") or ""
        for img in page.locator(selector).all()
        if img.is_visible()
    ]


def _slide_alts(page) -> list[str]:
    return page.evaluate(
        f"() => [...document.querySelectorAll('img[src*=\"{SLIDE_PATH}\"]')].map(i => i.alt)"
    )


def _login_page(context, stack):
    page = context.new_page()
    watch = Watch(page, stack.base_url)
    page.goto(f"{stack.base_url}/auth")
    page.wait_for_load_state("networkidle")
    page.locator(".rocket-intro").first.wait_for(state="visible", timeout=30000)
    return page, watch


def _sign_in(page, stack):
    stack.oidc.scenario = "success"
    stack.oidc.email = "user@example.com"
    click_sso(page)
    page.wait_for_url(re.compile(r"^(?!.*/auth).*$"), timeout=30000)
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1500)


def _wait_chat_org_logo(page):
    """The org logo is in the sidebar bar or, with the sidebar closed, in the top bar."""
    page.wait_for_function(
        "() => [...document.querySelectorAll('#org-brand-bar img, #org-navbar-logo img')]"
        ".some(i => i.getClientRects().length > 0)",
        timeout=15000,
    )


def _assert_rocket_identity(page):
    """Rocket logo and the Web_Credit are visible on the sign-in panel."""
    assert "Rocket" in _visible_alts(page, "img[alt='Rocket']"), "Rocket logo not visible"
    credit = page.get_by_test_id("web-credit")
    assert credit.is_visible()
    assert "Open WebUI" in credit.inner_text()


# ------------------------------------------------------------------ scenario 1


@pytest.fixture(scope="module")
def stack_absent(image):
    s = BrandingStack(image, None).start()
    yield s
    s.stop()


def test_scenario1_absent_directory_shows_only_rocket(stack_absent, browser):
    """13.26: no Org_Branding directory -> only the Rocket identity, no error, no broken image."""
    s = stack_absent
    ctx = browser.new_context(viewport={"width": 1366, "height": 850})
    try:
        page, watch = _login_page(ctx, s)
        intro = page.locator(".rocket-intro").first
        assert "linear-gradient" in (intro.get_attribute("style") or ""), "brand gradient expected without slides"
        assert _slide_alts(page) == [], "no slides expected"
        pass_intro(page)
        assert page.locator("#org-identity").count() == 0
        _assert_rocket_identity(page)
        assert "Rocket ·" not in page.inner_text("body")
        assert page.locator("style#rocket-org-accent").count() == 0
        assert _broken_images(page) == []

        api = ctx.request.get(f"{s.base_url}/api/v1/rocket/branding").json()
        assert not api.get("slides") and not (api.get("logos") or {}).get("light")

        _sign_in(page, s)
        assert page.locator("#org-brand-bar, #org-navbar-logo").count() == 0
        assert "Rocket ·" not in page.inner_text("body")
        assert "Rocket" in page.title()
        assert _broken_images(page) == []
        assert watch.problems == [], watch.problems
    finally:
        ctx.close()


# ------------------------------------------------------------------ scenario 2


@pytest.fixture(scope="module")
def stack_valid(image, tmp_root):
    s = BrandingStack(image, _make_valid_dir(tmp_root, "valid")).start()
    yield s
    s.stop()


def test_scenario2_logo_slides_and_manifest(stack_valid, browser):
    """13.27: org logo, Rocket logo, Web_Credit and slides with the manifest alt text."""
    s = stack_valid
    ctx = browser.new_context(viewport={"width": 1366, "height": 850})
    try:
        page, watch = _login_page(ctx, s)
        # Welcome_Screen: slides with the manifest alt text, no gradient fallback
        assert "linear-gradient" not in (page.locator(".rocket-intro").first.get_attribute("style") or "")
        page.wait_for_function(
            f"document.querySelectorAll('img[src*=\"{SLIDE_PATH}\"]').length === 2", timeout=15000
        )
        assert sorted(_slide_alts(page)) == sorted([ALT_1, ALT_2])
        assert page.locator(f"img[src*='{SLIDE_PATH}']").evaluate_all(
            "els => els.some(e => getComputedStyle(e).opacity === '1')"
        ), "no slide is shown"
        pass_intro(page)
        _assert_rocket_identity(page)
        org = page.locator("#org-identity")
        assert org.is_visible()
        assert _visible_alts(page, "#org-identity img") == [ORG_NAME], "exactly one org logo for the active theme"
        assert f"Rocket · {ORG_NAME}" in org.inner_text()
        assert _broken_images(page) == []

        api = ctx.request.get(f"{s.base_url}/api/v1/rocket/branding").json()
        assert api["display_name"] == ORG_NAME
        assert api["logos"]["light"] and api["logos"]["dark"]
        assert [x["alt"] for x in api["slides"]] == [ALT_1, ALT_2] or sorted(x["alt"] for x in api["slides"]) == sorted([ALT_1, ALT_2])

        _sign_in(page, s)
        _wait_chat_org_logo(page)
        assert _visible_alts(page, "#org-brand-bar img, #org-navbar-logo img") == [ORG_NAME]
        assert "Rocket" in page.title()
        assert _broken_images(page) == []
        assert watch.problems == [], watch.problems
    finally:
        ctx.close()


def test_scenario2_reduced_motion_shows_one_static_slide(stack_valid, browser):
    """13.10: prefers-reduced-motion: reduce -> a single static slide, no rotation."""
    s = stack_valid
    ctx = browser.new_context(viewport={"width": 1366, "height": 850}, reduced_motion="reduce")
    try:
        page, watch = _login_page(ctx, s)
        page.wait_for_timeout(2500)
        alts = _slide_alts(page)
        assert len(alts) == 1 and alts[0] in (ALT_1, ALT_2), alts
        page.wait_for_timeout(2500)  # would have rotated by now with motion
        assert _slide_alts(page) == alts
        assert page.locator(f"img[src*='{SLIDE_PATH}']").first.evaluate("e => getComputedStyle(e).opacity") == "1"
        assert watch.problems == [], watch.problems
    finally:
        ctx.close()


# ------------------------------------------------------------------ scenario 3


@pytest.fixture(scope="module")
def stack_invalid(image, tmp_root):
    s = BrandingStack(image, _make_invalid_dir(tmp_root)).start()
    yield s
    s.stop()


def test_scenario3_invalid_files_are_ignored_and_valid_ones_shown(stack_invalid, browser):
    """13.28: invalid files ignored with an English log line, page works, valid files shown."""
    s = stack_invalid
    ctx = browser.new_context(viewport={"width": 1366, "height": 850})
    try:
        page, watch = _login_page(ctx, s)
        page.wait_for_function(
            f"document.querySelectorAll('img[src*=\"{SLIDE_PATH}\"]').length === 2", timeout=15000
        )
        alts = _slide_alts(page)
        assert sorted(alts) == sorted([ALT_1, GENERIC_ALT]), alts  # invalid alt text -> generic fallback
        pass_intro(page)
        _assert_rocket_identity(page)
        assert _visible_alts(page, "#org-identity img") == [ORG_NAME]
        assert _broken_images(page) == []
        # invalid accents are dropped: no override style
        assert page.locator("style#rocket-org-accent").count() == 0

        api = ctx.request.get(f"{s.base_url}/api/v1/rocket/branding").json()
        assert api["accent"] == {"light": None, "dark": None}
        assert api["logos"]["light"] and not api["logos"]["dark"], api["logos"]
        served = ctx.request.get(s.base_url + api["logos"]["light"])
        assert served.status == 200
        body = served.text().lower()
        assert "script" not in body and "onload" not in body, "SVG was not sanitized"
        assert (served.headers.get("content-type") or "").startswith("image/svg+xml")

        _sign_in(page, s)
        _wait_chat_org_logo(page)
        assert _broken_images(page) == []
        assert watch.problems == [], watch.problems

        logs = s.logs()
        for needle in (
            "org-branding: ignored slide bad-content.png",
            "org-branding: ignored slide truncated.jpg",
            "org-branding: ignored logo logo-dark.svg",
            "org-branding: ignored logo logo-dark.png",
            "field accent_light ignored",
            "field accent_dark ignored",
            "alt for slide-2.webp ignored",
            "alt entry ignored",
        ):
            assert needle in logs, f"log line missing: {needle!r}"
        assert "notes.txt" not in logs.replace("org-branding", "")  # unsupported extensions are skipped silently
    finally:
        ctx.close()
