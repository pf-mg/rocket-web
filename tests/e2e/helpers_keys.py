"""Helpers for the key and Allowed_Domains E2E tests (tasks 11.2).

These tests need a built Rocket_Web image, Docker and a Playwright browser.
None of that is built or installed by the test suite. When something is missing,
``require_*`` calls ``pytest.skip`` with the exact reason, so a skip is never
reported as a pass.

Environment:
  ROCKET_WEB_E2E_IMAGE  image to run (default: newest local ``rocket-web:*`` tag)
  ROCKET_WEB_E2E_HOST   host name the container uses to reach Mock_OIDC on the
                        test machine (default: host.docker.internal)

Only reserved example domains and a throwaway Mock_OIDC are used.
"""

from __future__ import annotations

import json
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
sys.path.insert(0, str(WEB / "tests"))

from fixtures.mock_oidc import (  # noqa: E402
    ALLOWED_DOMAIN,
    DEFAULT_CLIENT_ID,
    DEFAULT_CLIENT_SECRET,
    OUTSIDE_DOMAIN,
    MockOIDC,
)

# Key_Contract: "sk-" followed by 32 hexadecimal characters (design.md, section 5).
KEY_FORMAT = re.compile(r"^sk-[0-9a-f]{32}$")
HEALTH_TIMEOUT_S = 120
ADMIN_EMAIL = f"admin@{ALLOWED_DOMAIN}"

__all__ = [
    "ALLOWED_DOMAIN", "OUTSIDE_DOMAIN", "ADMIN_EMAIL", "KEY_FORMAT",
    "require_docker_image", "require_browser", "Stack", "ExternalMockOIDC",
    "key_status", "login", "login_succeeded",
]


# --------------------------------------------------------------------------
# Availability checks (skip, never fake-pass)
# --------------------------------------------------------------------------
def _docker(*args: str, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)


def require_docker_image() -> str:
    """Return the image reference to test or skip with the reason."""
    if shutil.which("docker") is None:
        pytest.skip("E2E not executed: docker CLI not found")
    try:
        if _docker("info", timeout=30).returncode != 0:
            pytest.skip("E2E not executed: docker daemon is not reachable")
    except (OSError, subprocess.TimeoutExpired):
        pytest.skip("E2E not executed: docker daemon is not reachable")

    image = os.environ.get("ROCKET_WEB_E2E_IMAGE")
    if not image:
        out = _docker("images", "rocket-web", "--format", "{{.Repository}}:{{.Tag}}")
        tags = [t for t in out.stdout.split() if not t.endswith(":<none>")]
        if not tags:
            pytest.skip("E2E not executed: no local rocket-web image (build not run; set ROCKET_WEB_E2E_IMAGE)")
        image = tags[0]
    elif _docker("image", "inspect", image).returncode != 0:
        pytest.skip(f"E2E not executed: image {image!r} does not exist locally")
    return image


def require_browser():
    """Start Playwright with Chromium or skip with the reason. Returns (pw, browser)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        pytest.skip("E2E not executed: playwright package is not installed")
    pw = sync_playwright().start()
    try:
        # The container reaches the mock OIDC as host.docker.internal; the browser
        # maps the same name to loopback (on Windows the LAN address is often firewalled).
        host = os.environ.get("ROCKET_WEB_E2E_HOST", "host.docker.internal")
        browser = pw.chromium.launch(args=[f"--host-resolver-rules=MAP {host} 127.0.0.1"])
    except Exception as exc:  # browser binary missing or cannot start
        pw.stop()
        pytest.skip(f"E2E not executed: chromium unavailable ({type(exc).__name__})")
    return pw, browser


# --------------------------------------------------------------------------
# Mock_OIDC reachable from the container
# --------------------------------------------------------------------------
class ExternalMockOIDC(MockOIDC):
    """Mock_OIDC whose issuer uses a host name that both the container and browser resolve."""

    public_host = os.environ.get("ROCKET_WEB_E2E_HOST", "host.docker.internal")

    @property
    def issuer(self) -> str:
        return f"http://{self.public_host}:{self._server.server_address[1]}"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# --------------------------------------------------------------------------
# Container lifecycle
# --------------------------------------------------------------------------
class Stack:
    """Runs the image against Mock_OIDC. Remote resources are only the container and the mock."""

    def __init__(self, image: str):
        self.image = image
        self.port = _free_port()
        self.name = f"rocket-web-e2e-{uuid.uuid4().hex[:8]}"
        self.base_url = f"http://localhost:{self.port}"
        self.oidc = ExternalMockOIDC(email=ADMIN_EMAIL)

    def start(self) -> "Stack":
        self.oidc.start(host="0.0.0.0")
        env = {
            "WEBUI_SECRET_KEY": uuid.uuid4().hex,
            "ENABLE_SIGNUP": "false",
            "ENABLE_LOGIN_FORM": "false",
            "ENABLE_OAUTH_SIGNUP": "true",
            "ENABLE_API_KEY": "true",
            "OAUTH_CLIENT_ID": DEFAULT_CLIENT_ID,
            "OAUTH_CLIENT_SECRET": DEFAULT_CLIENT_SECRET,
            "OPENID_PROVIDER_URL": self.oidc.discovery_url,
            "OPENID_REDIRECT_URI": f"{self.base_url}/oauth/oidc/callback",
            "OAUTH_ALLOWED_DOMAINS": "*",
            "SCARF_NO_ANALYTICS": "true",
            "DO_NOT_TRACK": "true",
            "ANONYMIZED_TELEMETRY": "false",
        }
        from pgvector_sidecar import PgvectorSidecar

        try:
            self.pg = PgvectorSidecar().start()
        except RuntimeError as exc:
            self.stop()
            pytest.fail(str(exc))
        env.update(self.pg.env())
        cmd = ["run", "-d", "--name", self.name, "--network", self.pg.network,
               "-p", f"127.0.0.1:{self.port}:8080",
               "--add-host", "host.docker.internal:host-gateway"]
        for k, v in env.items():
            cmd += ["-e", f"{k}={v}"]
        res = _docker(*cmd, self.image, timeout=120)
        if res.returncode != 0:
            self.stop()
            pytest.skip(f"E2E not executed: container failed to start: {res.stderr.strip()[:200]}")
        if not self._wait_healthy():
            logs = _docker("logs", "--tail", "30", self.name).stdout
            self.stop()
            pytest.fail(f"image did not report healthy within {HEALTH_TIMEOUT_S}s:\n{logs}")
        return self

    def _wait_healthy(self) -> bool:
        deadline = time.time() + HEALTH_TIMEOUT_S
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(f"{self.base_url}/health", timeout=3) as r:
                    if r.status == 200:
                        return True
            except (urllib.error.URLError, OSError):
                pass
            time.sleep(2)
        return False

    def started_at(self) -> str:
        """Container StartedAt; unchanged value proves no restart happened."""
        return _docker("inspect", "-f", "{{.State.StartedAt}}", self.name).stdout.strip()

    def stop(self) -> None:
        _docker("rm", "-f", self.name)
        if getattr(self, "pg", None):
            self.pg.stop()
            self.pg = None
        self.oidc.stop()


# --------------------------------------------------------------------------
# Browser login and API calls
# --------------------------------------------------------------------------
def login(browser, stack: Stack, email: str):
    """SSO login through the browser as ``email``. Returns the browser context."""
    stack.oidc.email = email
    stack.oidc.scenario = "success"
    context = browser.new_context()
    page = context.new_page()
    try:
        page.goto(f"{stack.base_url}/oauth/oidc/login", wait_until="networkidle", timeout=60_000)
    except Exception:
        # A rejected login can end on an error page; the cookie check below decides.
        pass
    page.close()
    return context


def login_succeeded(context) -> bool:
    return any(c["name"] == "token" and c["value"] for c in context.cookies())


def key_status(stack: Stack, key: str | None) -> tuple[int, dict]:
    """GET /api/v1/rocket/key-status with only the Authorization header (no cookies)."""
    req = urllib.request.Request(f"{stack.base_url}/api/v1/rocket/key-status")
    if key is not None:
        req.add_header("Authorization", f"Bearer {key}")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raw = e.read() or b"{}"
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {}
