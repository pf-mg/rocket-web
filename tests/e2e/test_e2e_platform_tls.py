"""Integration of the Rocket Web stack over platform TLS.

A Platform_CA is generated at run time with Pleiades' `scripts/platform-ca.py` into a
temporary store (outside any Git tree, deleted afterwards). The real `docker-compose.yaml`
runs in an isolated project with random free ports on 127.0.0.1:

- `proxy`    the real Caddy `files` mode (`deploy/Caddyfile`): HTTPS, HSTS, `308` on port 80,
             Keycloak on its own HTTPS port.
- `keycloak` the real Keycloak with the realm import, behind the proxy.
- `app`      the real Rocket Web image, with the current `backend/` mounted over it, so the
             test exercises the working tree without rebuilding the image.
- `postgres` the real database image.
- `pleiades-stub`  a MINIMAL local TLS STUB for the Pleiades endpoints (`/v1/models`,
             `/v1/chat/completions` and a probe that calls Rocket Web's `key-status` the way
             Pleiades does: HTTPS verified against the Trust_Bundle). It is NOT the Pleiades
             gateway; a full Pleiades stack is out of scope here (Pleiades has its own
             stack test).

Only loopback, `*.example.test` names (resolved to 127.0.0.1 inside this test process and by
network aliases inside the compose project) are used. Nothing generated is committed.

Requirements: 5.1, 5.2, 5.3, 6.1, 6.3, 8.1, 8.2.
Skipped when docker, the images or the Pleiades CA tool are unavailable.
"""

from __future__ import annotations

import getpass
import html
import importlib.util
import json
import os
import re
import secrets
import shutil
import socket
import ssl
import subprocess
import time
import uuid
from pathlib import Path
from unittest import mock

import pytest

REPO = Path(__file__).resolve().parents[2]
COMPOSE_FILE = REPO / "docker-compose.yaml"
CA_TOOL = Path(
    os.environ.get("PLEIADES_CA_TOOL", REPO.parent / "pleiades" / "scripts" / "platform-ca.py")
)
APP_IMAGE = os.environ.get("ROCKET_WEB_TEST_IMAGE", "rocket-web:1.0.0")
KEYCLOAK_IMAGE = "dhi.io/keycloak:26"
POSTGRES_IMAGE = "rocket-web-postgres:1.0.0"
CADDY_IMAGE = "caddy:2.11.9"

ROCKET_HOST = "rocket-web.example.test"
KEYCLOAK_HOST = "keycloak.example.test"
PLEIADES_HOST = "pleiades.example.test"
SERVICE_KEY = "stub-service-key"
ADMIN_EMAIL = "administrador@example.com"


def _docker_ready() -> str | None:
    """None when everything needed is present, else the reason to skip."""
    if shutil.which("docker") is None:
        return "docker unavailable"
    try:
        if subprocess.run(["docker", "info"], capture_output=True, timeout=30).returncode != 0:
            return "docker daemon unavailable"
        for image in (APP_IMAGE, KEYCLOAK_IMAGE, POSTGRES_IMAGE, CADDY_IMAGE):
            r = subprocess.run(["docker", "image", "inspect", image], capture_output=True, timeout=30)
            if r.returncode != 0:
                return f"docker image {image} not present (no pulls in tests)"
    except Exception as error:  # pragma: no cover
        return f"docker unavailable: {error!r}"
    if not CA_TOOL.is_file():
        return f"Pleiades CA tool not found: {CA_TOOL}"
    return None


_SKIP = _docker_ready()
pytestmark = pytest.mark.skipif(_SKIP is not None, reason=_SKIP or "")


def _free_ports(count: int) -> list[int]:
    socks = []
    try:
        for _ in range(count):
            s = socket.socket()
            s.bind(("127.0.0.1", 0))
            socks.append(s)
        return [s.getsockname()[1] for s in socks]
    finally:
        for s in socks:
            s.close()


def _run_ca_tool(passphrase: str, *argv: str) -> None:
    """Run scripts/platform-ca.py in-process, answering its hidden passphrase prompt."""
    spec = importlib.util.spec_from_file_location("platform_ca_under_test", CA_TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with mock.patch.object(getpass, "getpass", lambda prompt="": passphrase):
        rc = module.main(list(argv))
    assert rc in (0, None), f"platform-ca {' '.join(argv)} failed ({rc})"


STUB_PY = r'''
import json, ssl, sys, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

PORT = int(sys.argv[1]); ROCKET_URL = sys.argv[2]; SERVICE_KEY = sys.argv[3]
LAST = {}

def probe(key, trusted):
    ctx = ssl.create_default_context(cafile="/stub/trust-bundle.pem") if trusted else ssl.create_default_context()
    req = urllib.request.Request(ROCKET_URL + "/api/v1/rocket/key-status",
                                 headers={"Authorization": "Bearer " + key})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=15) as r:
            return {"status": r.status, "body": json.loads(r.read() or b"{}")}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "body": {}}
    except Exception as e:
        return {"status": 0, "error": type(e).__name__ + ": " + str(e)}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def _authorized(self):
        return self.headers.get("Authorization") == "Bearer " + SERVICE_KEY
    def do_GET(self):
        u = urlparse(self.path)
        if u.path.startswith("/_probe/"):
            if u.path == "/_probe/last-chat": return self._send(200, LAST)
            key = parse_qs(u.query).get("key", [""])[0]
            return self._send(200, probe(key, u.path == "/_probe/key-status"))
        if not self._authorized(): return self._send(401, {"error": "unauthorized"})
        if u.path == "/v1/models":
            return self._send(200, {"object": "list", "data": [{"id": "stub-model", "object": "model", "owned_by": "stub"}]})
        self._send(404, {})
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if not self._authorized(): return self._send(401, {"error": "unauthorized"})
        if urlparse(self.path).path != "/v1/chat/completions": return self._send(404, {})
        LAST.update({"model": body.get("model"), "messages": body.get("messages"),
                     "user_email": {k.lower(): v for k, v in self.headers.items()}.get("x-openwebui-user-email")})
        self._send(200, {"id": "chatcmpl-stub", "object": "chat.completion", "created": 0, "model": "stub-model",
                         "choices": [{"index": 0, "finish_reason": "stop",
                                      "message": {"role": "assistant", "content": "pong from pleiades stub"}}],
                         "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}})

ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.minimum_version = ssl.TLSVersion.TLSv1_2
ctx.load_cert_chain("/stub/server.crt", "/stub/server.key")
srv = ThreadingHTTPServer(("0.0.0.0", PORT), H)
srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
srv.serve_forever()
'''


class Stack:
    def __init__(self, tmp: Path):
        self.name = f"rocket-web-tlstest-{uuid.uuid4().hex[:8]}"
        self.tmp = tmp
        self.http_port, self.https_port, self.kc_port, self.stub_port = _free_ports(4)
        self.rocket_url = f"https://{ROCKET_HOST}:{self.https_port}"
        self.keycloak_url = f"https://{KEYCLOAK_HOST}:{self.kc_port}"
        self.admin_password = secrets.token_hex(8)
        self._build_pki()
        self._write_compose_files()

    # --- run-time CA (never committed) ------------------------------------------------
    def _build_pki(self) -> None:
        store = self.tmp / "ca-store"  # outside the Git tree; removed with tmp_path
        passphrase = secrets.token_hex(12)
        _run_ca_tool(passphrase, "init", "--store", str(store), "--name", "Rocket Web test CA", "--years", "1")
        _run_ca_tool(
            passphrase, "issue", "--store", str(store), "--server", "web",
            "--dns", ROCKET_HOST, "--dns", KEYCLOAK_HOST, "--ip", "127.0.0.1",
        )
        _run_ca_tool(passphrase, "issue", "--store", str(store), "--server", "pleiades", "--dns", PLEIADES_HOST)
        # Copy the files to plain folders to bind-mount into the containers (test-only keys).
        self.tls_dir = self.tmp / "tls"
        self.stub_dir = self.tmp / "stub"
        for src, dst in ((store / "servers" / "web", self.tls_dir), (store / "servers" / "pleiades", self.stub_dir)):
            dst.mkdir(parents=True)
            for name in ("server.crt", "server.key", "trust-bundle.pem", "platform-ca.crt"):
                shutil.copyfile(src / name, dst / name)
                os.chmod(dst / name, 0o644)
        self.ca_file = self.tls_dir / "platform-ca.crt"
        (self.stub_dir / "stub.py").write_text(STUB_PY, encoding="utf-8")
        shutil.rmtree(store, ignore_errors=True)  # the CA key is not needed any more

    def _write_compose_files(self) -> None:
        env = {
            "WEBUI_SECRET_KEY": secrets.token_hex(16),
            "POSTGRES_PASSWORD": secrets.token_hex(8),
            "COMPOSE_PROFILES": "app,proxy,keycloak",
            "ROCKET_WEB_IMAGE": APP_IMAGE,
            "ROCKET_WEB_BIND": "127.0.0.1",
            "ROCKET_WEB_TLS": "files",
            "ROCKET_WEB_TLS_DIR": self.tls_dir.as_posix(),
            "ROCKET_WEB_SITE": f"{ROCKET_HOST}:{self.https_port}",
            "ROCKET_WEB_HTTP_PORT": str(self.http_port),
            "ROCKET_WEB_HTTPS_PORT": str(self.https_port),
            "KEYCLOAK_HTTPS_PORT": str(self.kc_port),
            "KEYCLOAK_PUBLIC_URL": self.keycloak_url,
            "ROCKET_WEB_PUBLIC_URL": self.rocket_url,
            "WEBUI_URL": self.rocket_url,
            "ENABLE_PERSISTENT_CONFIG": "false",
            "OAUTH_CLIENT_ID": "rocket-web",
            "OAUTH_CLIENT_SECRET": secrets.token_hex(16),
            "OPENID_PROVIDER_URL": f"{self.keycloak_url}/realms/rocket/.well-known/openid-configuration",
            "OPENID_REDIRECT_URI": f"{self.rocket_url}/oauth/oidc/callback",
            "OAUTH_ALLOWED_DOMAINS": "example.com",
            "ENABLE_OAUTH_ROLE_MANAGEMENT": "true",
            "OAUTH_ALLOWED_ROLES": "rocket-user,rocket-admin",
            "OAUTH_ADMIN_ROLES": "rocket-admin",
            "OPENAI_API_BASE_URL": f"https://{PLEIADES_HOST}:{self.stub_port}/v1",
            "OPENAI_API_KEY": SERVICE_KEY,
            "ENABLE_FORWARD_USER_INFO_HEADERS": "true",
            "BYPASS_MODEL_ACCESS_CONTROL": "true",
            "KEYCLOAK_ADMIN_PASSWORD": secrets.token_hex(8),
            "PLEIADES_PANEL_OIDC_CLIENT_SECRET": secrets.token_hex(8),
            "ROCKET_PASSWORD_ADMIN": self.admin_password,
            "ROCKET_PASSWORD_USER1": secrets.token_hex(8),
            "ROCKET_PASSWORD_USER2": secrets.token_hex(8),
            "ROCKET_PASSWORD_USER3": secrets.token_hex(8),
            "ROCKET_PASSWORD_USER4": secrets.token_hex(8),
        }
        self.env_file = self.tmp / "test.env"
        self.env_file.write_text("\n".join(f"{k}={v}" for k, v in env.items()) + "\n", encoding="utf-8")
        p = self.stub_port
        self.override = self.tmp / "override.yaml"
        self.override.write_text(
            f"""services:
  app:
    container_name: !reset null
    depends_on: !override
      postgres:
        condition: service_healthy
      pleiades-stub:
        condition: service_started
    ports: !override []
    volumes:
      - {(REPO / "backend").as_posix()}:/app/backend:ro
  postgres:
    container_name: !reset null
    ports: !override []
  keycloak:
    container_name: !reset null
    ports: !override []
  proxy:
    container_name: !reset null
    environment:
      KEYCLOAK_HTTPS_PORT: "{self.kc_port}"
    ports: !override
      - "127.0.0.1:{self.http_port}:80"
      - "127.0.0.1:{self.https_port}:{self.https_port}"
      - "127.0.0.1:{self.kc_port}:{self.kc_port}"
    networks:
      default:
        aliases: [{ROCKET_HOST}, {KEYCLOAK_HOST}]
  pleiades-stub:
    image: {APP_IMAGE}
    command: ["python3", "/stub/stub.py", "{p}", "{self.rocket_url}", "{SERVICE_KEY}"]
    volumes:
      - {self.stub_dir.as_posix()}:/stub:ro
    ports:
      - "127.0.0.1:{p}:{p}"
    networks:
      default:
        aliases: [{PLEIADES_HOST}]
""",
            encoding="utf-8",
        )

    # --- compose ----------------------------------------------------------------------
    def compose(self, *args: str, timeout: int = 600) -> subprocess.CompletedProcess:
        cmd = [
            "docker", "compose", "-p", self.name, "--env-file", str(self.env_file),
            "-f", str(COMPOSE_FILE), "-f", str(self.override), *args,
        ]
        return subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=timeout)

    def up(self) -> None:
        r = self.compose("up", "-d", "--no-build")
        assert r.returncode == 0, f"compose up failed:\n{r.stderr}"

    def down(self) -> None:
        self.compose("down", "-v", "--remove-orphans")

    def logs(self) -> str:
        return self.compose("logs", "--no-color", "--tail", "60").stdout


@pytest.fixture(scope="module")
def hosts_resolve_to_loopback():
    """`*.example.test` names resolve to 127.0.0.1 inside this process only."""
    real = socket.getaddrinfo

    def fake(host, *args, **kwargs):
        if isinstance(host, str) and host.endswith(".example.test"):
            host = "127.0.0.1"
        return real(host, *args, **kwargs)

    with mock.patch.object(socket, "getaddrinfo", fake):
        yield


@pytest.fixture(scope="module")
def stack(tmp_path_factory, hosts_resolve_to_loopback):
    import requests

    tmp = tmp_path_factory.mktemp("platform_tls")
    s = Stack(tmp)
    try:
        s.up()
        end = time.time() + 420
        last: object = None
        while time.time() < end:
            try:
                r = requests.get(f"{s.rocket_url}/health", verify=str(s.ca_file), timeout=5)
                kc = requests.get(
                    f"{s.keycloak_url}/realms/rocket/.well-known/openid-configuration",
                    verify=str(s.ca_file), timeout=5,
                )
                if r.status_code == 200 and kc.status_code == 200:
                    break
                last = (r.status_code, kc.status_code)
            except Exception as error:  # still starting
                last = error
            time.sleep(3)
        else:
            pytest.fail(f"stack not ready: {last!r}\n{s.logs()}")
        yield s
    finally:
        s.down()


@pytest.fixture(scope="module")
def session(stack):
    """A requests session signed in through Keycloak over its HTTPS port."""
    import requests

    sess = requests.Session()
    sess.verify = str(stack.ca_file)
    page = sess.get(f"{stack.rocket_url}/oauth/oidc/login", timeout=30)
    assert page.status_code == 200, page.text[:300]
    assert page.url.startswith(f"{stack.keycloak_url}/realms/rocket/"), page.url
    action = re.search(r'<form[^>]*id="kc-form-login"[^>]*action="([^"]+)"', page.text)
    assert action, "Keycloak login form not found"
    done = sess.post(
        html.unescape(action.group(1)),
        data={"username": "administrador", "password": stack.admin_password},
        timeout=60,
    )
    assert done.status_code == 200, done.text[:300]
    assert done.url.startswith(stack.rocket_url), done.url
    sess.headers["Authorization"] = "Bearer " + (sess.cookies.get("token") or "")
    return sess


# --- 5.1, 5.2, 5.3, 6.1 -----------------------------------------------------------------
def test_https_serves_rocket_web_with_the_generated_ca_and_hsts(stack):
    import requests

    r = requests.get(f"{stack.rocket_url}/health", verify=str(stack.ca_file), timeout=10)
    assert r.status_code == 200
    assert "max-age=" in r.headers.get("Strict-Transport-Security", "")
    # Without the platform CA the certificate is not trusted.
    with pytest.raises(requests.exceptions.SSLError):
        requests.get(f"{stack.rocket_url}/health", timeout=10)


def test_port_80_only_redirects_with_308(stack):
    import requests

    for method in ("GET", "POST"):
        r = requests.request(
            method, f"http://{ROCKET_HOST}:{stack.http_port}/api/v1/auths/?x=1",
            allow_redirects=False, timeout=10,
        )
        assert r.status_code == 308
        location = r.headers["Location"]
        assert location.startswith(f"https://{ROCKET_HOST}")
        assert location.endswith("/api/v1/auths/?x=1")
        assert not r.content, "port 80 must not serve any content"


def test_keycloak_on_its_https_port_with_hsts(stack):
    import requests

    r = requests.get(
        f"{stack.keycloak_url}/realms/rocket/.well-known/openid-configuration",
        verify=str(stack.ca_file), timeout=10,
    )
    assert r.status_code == 200
    assert r.json()["issuer"] == f"{stack.keycloak_url}/realms/rocket"
    assert r.json()["authorization_endpoint"].startswith("https://")
    assert "max-age=" in r.headers.get("Strict-Transport-Security", "")


# --- 6.3, 8.1: sign-in over HTTPS, verified by Rocket Web ---------------------------------
def test_keycloak_sign_in_over_https_creates_a_secure_session(stack, session):
    me = session.get(f"{stack.rocket_url}/api/v1/auths/", timeout=20)
    assert me.status_code == 200, me.text[:300]
    assert me.json()["email"] == ADMIN_EMAIL
    token_cookie = next(c for c in session.cookies if c.name == "token")
    assert token_cookie.secure, "session cookie must carry Secure on an HTTPS WEBUI_URL"


# --- 8.1: chat through Pleiades (stub) over verified TLS -----------------------------------
def test_chat_goes_through_pleiades_over_verified_tls(stack, session):
    models = session.get(f"{stack.rocket_url}/api/models", timeout=30)
    assert models.status_code == 200, models.text[:300]
    assert "stub-model" in {m["id"] for m in models.json()["data"]}

    chat = session.post(
        f"{stack.rocket_url}/api/chat/completions",
        json={"model": "stub-model", "stream": False, "messages": [{"role": "user", "content": "ping"}]},
        timeout=60,
    )
    assert chat.status_code == 200, chat.text[:300]
    assert "pong from pleiades stub" in json.dumps(chat.json())

    import requests

    seen = requests.get(
        f"https://{PLEIADES_HOST}:{stack.stub_port}/_probe/last-chat",
        verify=str(stack.stub_dir / "trust-bundle.pem"), timeout=10,
    ).json()
    assert seen["model"] == "stub-model"
    assert seen["user_email"] == ADMIN_EMAIL


# --- 8.2: key-status requested by Pleiades over verified TLS --------------------------------
def test_key_status_is_served_to_pleiades_over_verified_tls(stack, session):
    import requests

    created = session.post(f"{stack.rocket_url}/api/v1/auths/api_key", timeout=20)
    assert created.status_code == 200, created.text[:300]
    key = created.json()["api_key"]
    assert key.startswith("sk-")

    stub = f"https://{PLEIADES_HOST}:{stack.stub_port}"
    verify = str(stack.stub_dir / "trust-bundle.pem")

    ok = requests.get(f"{stub}/_probe/key-status", params={"key": key}, verify=verify, timeout=30).json()
    assert ok["status"] == 200, ok
    assert ok["body"]["email"] == ADMIN_EMAIL

    bad = requests.get(f"{stub}/_probe/key-status", params={"key": "sk-invalid"}, verify=verify, timeout=30).json()
    assert bad["status"] == 401

    # A client that does not trust the platform CA must refuse Rocket Web's certificate.
    untrusted = requests.get(f"{stub}/_probe/key-status-untrusted", params={"key": key}, verify=verify, timeout=30).json()
    assert untrusted["status"] == 0 and "CERTIFICATE_VERIFY_FAILED" in untrusted["error"], untrusted
