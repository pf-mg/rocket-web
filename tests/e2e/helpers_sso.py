"""Helpers for the SSO, brand and network E2E tests (task 11.1).

Needs a locally built Rocket_Web_Image, Docker and Playwright with Chromium.
The test suite never builds the image or installs anything. When a prerequisite
is missing, ``unavailable`` calls ``pytest.skip`` with the exact reason (or
fails, if ROCKET_WEB_E2E_STRICT=1), so a skip is never a silent pass.

Environment:
  ROCKET_WEB_IMAGE         image to run (default: newest local ``rocket-web:<semver>``)
  ROCKET_WEB_E2E_STRICT=1  missing prerequisites fail instead of skipping

Networking: the mocks listen on 0.0.0.0 on the test machine. The container
reaches them as ``e2e-mock`` (``--add-host e2e-mock:host-gateway``) and the
browser maps the same name to 127.0.0.1 (``--host-resolver-rules``), so the
issuer URL is valid on both sides. Only reserved example values are used.
"""

from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parents[2]
REPO = WEB
sys.path.insert(0, str(WEB / "tests"))

from fixtures import MockOIDC, MockOpenAI  # noqa: E402
from fixtures.mock_oidc import DEFAULT_CLIENT_ID, DEFAULT_CLIENT_SECRET  # noqa: E402

MOCK_HOST = "e2e-mock"
HEALTH_TIMEOUT_S = 120
SCREENSHOT_DIR = Path(__file__).resolve().parent / "screenshots"  # git-ignored
FAVICON_SOURCE = REPO / "brand" / "assets" / "favicon-light.svg"
IMAGE_TAG_GLOB = re.compile(r"^rocket-web:\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$")
MOCK_API_KEY = "mock-backend-key"  # placeholder, not a secret


def strict() -> bool:
    return os.environ.get("ROCKET_WEB_E2E_STRICT") == "1"


def unavailable(reason: str):
    """Skip with a clear reason (or fail in strict mode). Never passes."""
    msg = f"E2E NOT EXECUTED: {reason}"
    if strict():
        pytest.fail(msg)
    pytest.skip(msg)


def require_docker_image() -> str:
    docker = shutil.which("docker")
    if not docker:
        unavailable("docker is not installed")
    probe = subprocess.run([docker, "info"], capture_output=True, text=True, timeout=60)
    if probe.returncode != 0:
        unavailable("docker daemon is not reachable")
    wanted = os.environ.get("ROCKET_WEB_IMAGE")
    if wanted:
        r = subprocess.run([docker, "image", "inspect", wanted], capture_output=True, text=True)
        if r.returncode != 0:
            unavailable(f"image {wanted!r} (ROCKET_WEB_IMAGE) does not exist locally")
        return wanted
    r = subprocess.run(
        [docker, "image", "ls", "--format", "{{.Repository}}:{{.Tag}}"],
        capture_output=True, text=True,
    )
    tags = [t for t in r.stdout.split() if IMAGE_TAG_GLOB.match(t)]
    if not tags:
        unavailable("no local image rocket-web:<version> (build with scripts/build-image.sh)")
    return sorted(tags)[-1]


def require_browser():
    """Return (playwright, browser) or skip."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        unavailable("python package 'playwright' is not installed")
    pw = sync_playwright().start()
    try:
        browser = pw.chromium.launch(
            args=[f"--host-resolver-rules=MAP {MOCK_HOST} 127.0.0.1"],
        )
    except Exception as exc:  # browser binary missing
        pw.stop()
        unavailable(f"Chromium for Playwright is unavailable: {str(exc).splitlines()[0]}")
    return pw, browser


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class PublicOIDC(MockOIDC):
    """Mock_OIDC whose issuer uses the shared ``e2e-mock`` host name."""

    @property
    def issuer(self) -> str:
        return f"http://{MOCK_HOST}:{self._server.server_address[1]}"


class Stack:
    """Image + Mock_OIDC + mock OpenAI backend."""

    def __init__(self, image: str):
        self.image = image
        self.name = f"rocket-web-e2e-{uuid.uuid4().hex[:8]}"
        self.oidc = PublicOIDC()
        self.openai = MockOpenAI(api_key=MOCK_API_KEY)
        self.port = _free_port()
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.docker = shutil.which("docker")
        self.extra_env: dict[str, str] = {}  # extra container variables (set before start())

    @property
    def allowed_hosts(self) -> set[str]:
        """host:port values the browser may contact."""
        return {
            f"127.0.0.1:{self.port}",
            f"{MOCK_HOST}:{self.oidc._server.server_address[1]}",
            f"{MOCK_HOST}:{self.openai._server.server_address[1]}",
        }

    def start(self) -> "Stack":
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
            "ENABLE_API_KEY": "true",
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
        }
        from pgvector_sidecar import PgvectorSidecar

        try:
            self.pg = PgvectorSidecar(self.docker).start()
        except RuntimeError as exc:
            self.stop()
            pytest.fail(str(exc))
        env.update(self.pg.env())
        env.update(self.extra_env)
        cmd = [self.docker, "run", "-d", "--name", self.name,
               "--network", self.pg.network,
               "--add-host", f"{MOCK_HOST}:host-gateway",
               "-p", f"127.0.0.1:{self.port}:8080"]
        for k, v in env.items():
            cmd += ["-e", f"{k}={v}"]
        cmd.append(self.image)
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            self.stop()
            pytest.fail(f"docker run failed: {r.stderr.strip()}")
        self.wait_healthy()
        return self

    def wait_healthy(self) -> None:
        deadline = time.monotonic() + HEALTH_TIMEOUT_S
        while time.monotonic() < deadline:
            try:
                with urllib.request.urlopen(f"{self.base_url}/health", timeout=3) as resp:
                    if resp.status == 200:
                        return
            except (urllib.error.URLError, OSError, ConnectionError):
                pass
            time.sleep(2)
        logs = subprocess.run([self.docker, "logs", "--tail", "40", self.name],
                              capture_output=True, text=True)
        self.stop()
        pytest.fail(f"health endpoint not OK within {HEALTH_TIMEOUT_S}s\n{logs.stdout}{logs.stderr}")

    def stop(self) -> None:
        subprocess.run([self.docker, "rm", "-f", self.name], capture_output=True)
        if getattr(self, "pg", None):
            self.pg.stop()
            self.pg = None
        self.oidc.stop()
        self.openai.stop()


def session_email(page_or_context_request, base_url: str) -> str | None:
    """E-mail of the current session (cookie-based), or None if no session."""
    resp = page_or_context_request.get(f"{base_url}/api/v1/auths/")
    if resp.status != 200:
        return None
    return resp.json().get("email")


def dismiss_onboarding(page) -> None:
    """Close the first-run welcome screen (shown while there are no users)."""
    start = page.locator("xpath=//div[normalize-space()='Get started']/preceding-sibling::button")
    try:
        start.first.wait_for(state="visible", timeout=3000)
        start.first.click()
    except Exception:
        pass


def pass_intro(page) -> None:
    """Advance past the Rocket intro overlay on the login screen, if shown."""
    btn = page.locator(".rocket-intro button[aria-label]")
    try:
        btn.first.wait_for(state="visible", timeout=15000)
        btn.first.click()
        page.locator(".rocket-intro").first.wait_for(state="hidden", timeout=10000)
    except Exception:
        pass  # intro not shown or already gone


def click_sso(page) -> None:
    dismiss_onboarding(page)
    pass_intro(page)
    page.get_by_role("button", name=re.compile("SSO")).first.click()
