"""Integration of the Caddy proxy TLS modes (`proxy` profile).

Uses the real docker-compose.yaml (`proxy` service and deploy/Caddyfile) in an
isolated project, with free high ports on 127.0.0.1. The `app` service is replaced by a
minimal upstream (the Caddy image itself) that sends the application security
headers, to check that the proxy passes them through unchanged.

Requirements: 2.2, 2.3, 3.6.
"""

import http.client
import json
import shutil
import socket
import ssl
import subprocess
import time
import uuid
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
COMPOSE_FILE = REPO / "docker-compose.yaml"

UPSTREAM_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'",
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=()",
}

STUB_CADDYFILE = """{
	auto_https off
}
:8080 {
%s
	respond "rocket-stub" 200
}
""" % "\n".join(f'\theader {k} "{v}"' for k, v in UPSTREAM_HEADERS.items())


def _docker_available() -> bool:
    if shutil.which("docker") is None:
        return False
    try:
        return subprocess.run(["docker", "info"], capture_output=True, timeout=30).returncode == 0
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _docker_available(), reason="docker unavailable")


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _override_yaml(stub_path: Path) -> str:
    return f"""services:
  app:
    image: caddy:2.11.9
    build: !reset null
    depends_on: !reset []
    environment: !override {{}}
    command: ["caddy", "run", "--config", "/etc/caddy/stub.Caddyfile", "--adapter", "caddyfile"]
    volumes: !override
      - {stub_path.as_posix()}:/etc/caddy/stub.Caddyfile:ro
    ports: !override []
"""


class Stack:
    def __init__(self, tmp: Path, mode: str):
        self.name = f"rocket-web-proxytest-{uuid.uuid4().hex[:8]}"
        self.mode = mode
        self.http_port = _free_port()
        self.https_port = _free_port()
        stub = tmp / "stub.Caddyfile"
        stub.write_text(STUB_CADDYFILE, encoding="utf-8")
        override = tmp / "override.yaml"
        override.write_text(_override_yaml(stub), encoding="utf-8")
        site = "http://" if mode == "off" else "localhost"
        env = tmp / "test.env"
        env.write_text(
            "\n".join(
                [
                    "WEBUI_SECRET_KEY=proxy-test",
                    "POSTGRES_PASSWORD=proxy-test",
                    "ROCKET_WEB_BIND=127.0.0.1",
                    f"ROCKET_WEB_HTTP_PORT={self.http_port}",
                    f"ROCKET_WEB_HTTPS_PORT={self.https_port}",
                    f"ROCKET_WEB_SITE={site}",
                    f"ROCKET_WEB_TLS={mode}",
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        self.env = env
        self.override = override

    def compose(self, *args, timeout=240):
        cmd = [
            "docker", "compose", "-p", self.name,
            "--env-file", str(self.env),
            "-f", str(COMPOSE_FILE), "-f", str(self.override),
            "--profile", "app", "--profile", "proxy", *args,
        ]
        return subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=timeout)

    def up(self):
        r = self.compose("up", "-d", "--no-build", "proxy", "app")
        assert r.returncode == 0, r.stderr

    def down(self):
        self.compose("down", "-v", "--remove-orphans")

    def wait_ready(self, probe, timeout=60):
        end = time.time() + timeout
        last = None
        while time.time() < end:
            try:
                return probe()
            except Exception as e:  # server still starting
                last = e
                time.sleep(1)
        raise AssertionError(f"proxy did not answer: {last!r}")

    def http_get(self, path="/"):
        c = http.client.HTTPConnection("127.0.0.1", self.http_port, timeout=10)
        c.request("GET", path, headers={"Host": "localhost"})
        r = c.getresponse()
        r.read()
        return r

    def https_get(self, path="/"):
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE  # CA local do Caddy
        c = http.client.HTTPSConnection("localhost", self.https_port, timeout=10, context=ctx)
        c.request("GET", path, headers={"Host": "localhost"})
        r = c.getresponse()
        r.read()
        return r


@pytest.fixture
def make_stack(tmp_path):
    stacks = []

    def _make(mode):
        s = Stack(tmp_path, mode)
        stacks.append(s)
        s.up()
        return s

    yield _make
    for s in stacks:
        s.down()


def _assert_upstream_headers(resp):
    for k, v in UPSTREAM_HEADERS.items():
        assert resp.getheader(k) == v, f"header {k} changed: {resp.getheader(k)!r}"


def test_mode_off_serves_http_200_with_security_headers(make_stack):
    s = make_stack("off")
    r = s.wait_ready(s.http_get)
    assert r.status == 200
    _assert_upstream_headers(r)


def test_mode_internal_redirects_http_and_serves_https_with_hsts(make_stack):
    s = make_stack("internal")
    r = s.wait_ready(s.https_get)
    assert r.status == 200
    _assert_upstream_headers(r)
    assert "max-age=" in (r.getheader("Strict-Transport-Security") or "")

    redir = s.http_get("/algum/caminho")
    assert redir.status in (301, 302, 307, 308)
    assert (redir.getheader("Location") or "").startswith("https://")


def test_app_port_never_bound_to_all_interfaces():
    """Real configuration (no stub): `app` only on 127.0.0.1; the proxy follows ROCKET_WEB_BIND."""
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        env = Path(d) / "prod.env"
        env.write_text(
            "WEBUI_SECRET_KEY=x\nPOSTGRES_PASSWORD=x\nCOMPOSE_PROFILES=app,proxy\n", encoding="utf-8"
        )
        r = subprocess.run(
            ["docker", "compose", "--env-file", str(env), "-f", str(COMPOSE_FILE), "config", "--format", "json"],
            cwd=REPO, capture_output=True, text=True, timeout=60,
        )
    assert r.returncode == 0, r.stderr
    services = json.loads(r.stdout)["services"]
    app_ports = services["app"]["ports"]
    assert app_ports, "app must publish the diagnostics port"
    for p in app_ports:
        assert p.get("host_ip") == "127.0.0.1", p
    for p in services["proxy"]["ports"]:
        assert p.get("host_ip") == "127.0.0.1", p
