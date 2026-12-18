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
    def __init__(self, tmp: Path, mode: str, site: str | None = None, tls_dir: Path | None = None):
        self.name = f"rocket-web-proxytest-{uuid.uuid4().hex[:8]}"
        self.mode = mode
        self.http_port = _free_port()
        self.https_port = _free_port()
        self.keycloak_https_port = _free_port()
        stub = tmp / "stub.Caddyfile"
        stub.write_text(STUB_CADDYFILE, encoding="utf-8")
        override = tmp / "override.yaml"
        override.write_text(_override_yaml(stub), encoding="utf-8")
        self.site = site or ("http://" if mode == "off" else "localhost")
        lines = [
            "WEBUI_SECRET_KEY=proxy-test",
            "POSTGRES_PASSWORD=proxy-test",
            "ROCKET_WEB_BIND=127.0.0.1",
            f"ROCKET_WEB_HTTP_PORT={self.http_port}",
            f"ROCKET_WEB_HTTPS_PORT={self.https_port}",
            f"KEYCLOAK_HTTPS_PORT={self.keycloak_https_port}",
            f"ROCKET_WEB_SITE={self.site}",
            f"ROCKET_WEB_TLS={mode}",
        ]
        if tls_dir is not None:
            lines.append(f"ROCKET_WEB_TLS_DIR={tls_dir.as_posix()}")
        env = tmp / "test.env"
        env.write_text("\n".join(lines) + "\n", encoding="utf-8")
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

    def _make(mode, site=None, tls_dir=None):
        s = Stack(tmp_path, mode, site, tls_dir)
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


def _ip_certificate(folder: Path, ip: str) -> Path:
    """CA plus a leaf for `ip` (IP SAN only) as server.crt/server.key in `folder`; returns the CA file."""
    pytest.importorskip("cryptography")
    import datetime
    import ipaddress

    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    now = datetime.datetime.now(datetime.timezone.utc)
    ca_key = ec.generate_private_key(ec.SECP256R1())
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "proxy-test CA")])
    ca = (
        x509.CertificateBuilder().subject_name(ca_name).issuer_name(ca_name)
        .public_key(ca_key.public_key()).serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=5)).not_valid_after(now + datetime.timedelta(days=1))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(x509.KeyUsage(digital_signature=False, content_commitment=False, key_encipherment=False,
                                     data_encipherment=False, key_agreement=False, key_cert_sign=True,
                                     crl_sign=True, encipher_only=False, decipher_only=False), critical=True)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
        .sign(ca_key, hashes.SHA256())
    )
    key = ec.generate_private_key(ec.SECP256R1())
    leaf = (
        x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, ip)]))
        .issuer_name(ca_name).public_key(key.public_key()).serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=5)).not_valid_after(now + datetime.timedelta(days=1))
        .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(ip))]), critical=False)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
        .sign(ca_key, hashes.SHA256())
    )
    folder.mkdir(parents=True, exist_ok=True)
    pem = serialization.Encoding.PEM
    (folder / "server.crt").write_bytes(leaf.public_bytes(pem) + ca.public_bytes(pem))
    (folder / "server.key").write_bytes(
        key.private_bytes(pem, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    )
    ca_file = folder.parent / "test-ca.crt"
    ca_file.write_bytes(ca.public_bytes(pem))
    return ca_file


def test_mode_files_with_an_ip_site_serves_clients_that_send_no_sni(make_stack, tmp_path):
    """ROCKET_WEB_SITE may be an IP address. A browser on https://<IP> sends no SNI; without
    `default_sni` Caddy found no certificate and ended the handshake with "internal error"."""
    ip = "127.0.0.1"
    ca_file = _ip_certificate(tmp_path / "tls", ip)
    s = make_stack("files", site=ip, tls_dir=tmp_path / "tls")

    ctx = ssl.create_default_context(cafile=str(ca_file))
    ctx.check_hostname = False  # the chain is still verified; the IP SAN is checked below

    def no_sni_get():
        with socket.create_connection(("127.0.0.1", s.https_port), timeout=10) as raw:
            with ctx.wrap_socket(raw, server_hostname=None) as tls:
                tls.sendall(f"GET / HTTP/1.1\r\nHost: {ip}\r\nConnection: close\r\n\r\n".encode())
                cert = tls.getpeercert()
                return tls.recv(4096), cert

    body, cert = s.wait_ready(no_sni_get)
    assert body.startswith(b"HTTP/1.1 200"), body[:80]
    assert b"rocket-stub" in body
    assert ("IP Address", ip) in cert.get("subjectAltName", ())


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
