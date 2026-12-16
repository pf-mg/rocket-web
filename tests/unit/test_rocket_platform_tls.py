"""Rocket Web TLS: start checks, combined trust bundle, platform-CA download.


Certificates are generated at run time; nothing here is a committed secret.
"""
import datetime as dt
import importlib.util
import ssl
from pathlib import Path

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]


def _load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


start = _load("rocket_start_tls", "backend/start.py")
tls = _load("rocket_tls_unit", "backend/open_webui/utils/rocket_tls.py")
ca_route = _load("rocket_platform_ca_unit", "backend/open_webui/routers/rocket_platform_ca.py")


def _make_ca():
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Test Platform CA")])
    now = dt.datetime.now(dt.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(days=1))
        .not_valid_after(now + dt.timedelta(days=30))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    cert_pem = cert.public_bytes(serialization.Encoding.PEM).decode()
    key_pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()
    return cert_pem, key_pem


@pytest.fixture()
def ca(tmp_path):
    cert_pem, key_pem = _make_ca()
    path = tmp_path / "ca.pem"
    path.write_text(cert_pem, encoding="ascii")
    return cert_pem, key_pem, path


# --- start checks (6.2, 6.3) -------------------------------------------------

def _build(env, tmp_path):
    return start.build({"WEBUI_SECRET_KEY": "k", "DATA_DIR": str(tmp_path), **env})


def test_clear_text_url_off_loopback_names_the_setting(tmp_path):
    with pytest.raises(start.load_tls().TlsConfigError) as info:
        _build({"OPENAI_API_BASE_URLS": "https://ok.example;http://remote.example/v1"}, tmp_path)
    assert info.value.setting == "OPENAI_API_BASE_URLS"


@pytest.mark.parametrize("setting", ["WEBUI_URL", "OPENID_PROVIDER_URL", "OPENAI_API_BASE_URL"])
def test_each_url_setting_is_checked(setting, tmp_path):
    with pytest.raises(start.load_tls().TlsConfigError) as info:
        _build({setting: "http://203.0.113.9:8080"}, tmp_path)
    assert info.value.setting == setting


def test_tls_off_with_public_bind_is_refused(tmp_path):
    with pytest.raises(start.load_tls().TlsConfigError) as info:
        _build({"ROCKET_WEB_TLS": "off", "ROCKET_WEB_BIND": "0.0.0.0"}, tmp_path)
    assert info.value.setting == "ROCKET_WEB_TLS"


def test_loopback_service_and_https_are_accepted(tmp_path):
    _build(
        {
            "WEBUI_URL": "http://localhost:8080",
            "OPENID_PROVIDER_URL": "http://keycloak:8080/realms/x",
            "OPENAI_API_BASE_URL": "https://api.example.org/v1",
            "ROCKET_WEB_TLS": "off",
            "ROCKET_WEB_BIND": "127.0.0.1",
        },
        tmp_path,
    )


def test_main_exits_2_naming_the_setting(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(start.os, "chdir", lambda p: None)
    monkeypatch.setattr(start.os, "environ", {"WEBUI_SECRET_KEY": "k", "WEBUI_URL": "http://remote.example"})
    executed = []
    monkeypatch.setattr(start.os, "execve", lambda *a: executed.append(a))
    with pytest.raises(SystemExit) as info:
        start.main()
    assert info.value.code == 2
    assert "WEBUI_URL" in capsys.readouterr().err
    assert executed == []


def test_https_public_url_forces_secure_cookies(tmp_path):
    _, env = _build({"WEBUI_URL": "https://rocket.example.org"}, tmp_path)
    assert env["WEBUI_SESSION_COOKIE_SECURE"] == "true"
    assert env["WEBUI_AUTH_COOKIE_SECURE"] == "true"
    _, env = _build({"WEBUI_URL": "http://localhost:8080"}, tmp_path)
    assert "WEBUI_SESSION_COOKIE_SECURE" not in env


# --- combined trust bundle (6.5) ---------------------------------------------

def test_trust_env_empty_without_bundle(tmp_path):
    assert tls.trust_env({}, tmp_path) == {}
    assert tls.trust_env({"ROCKET_WEB_TRUST_BUNDLE": "  "}, tmp_path) == {}


def test_trust_env_builds_bundle_with_system_roots_and_platform_ca(ca, tmp_path):
    cert_pem, _, path = ca
    out = tls.trust_env({"ROCKET_WEB_TRUST_BUNDLE": str(path)}, tmp_path / "data")
    assert set(out) == set(tls.CA_ENV_VARS)
    assert len(set(out.values())) == 1
    combined = Path(out["SSL_CERT_FILE"])
    assert combined == tmp_path / "data" / tls.BUNDLE_NAME
    text = combined.read_text(encoding="ascii")
    assert cert_pem.strip() in text
    assert text.count("BEGIN CERTIFICATE") > cert_pem.count("BEGIN CERTIFICATE")
    context = ssl.create_default_context(cafile=str(combined))  # loadable by OpenSSL
    assert any(c["subject"] for c in context.get_ca_certs())


def test_start_exports_trust_bundle(ca, tmp_path):
    _, env = _build({"ROCKET_WEB_TRUST_BUNDLE": str(ca[2])}, tmp_path)
    assert Path(env["REQUESTS_CA_BUNDLE"]).is_file()
    assert env["SSL_CERT_FILE"] == env["CURL_CA_BUNDLE"] == env["REQUESTS_CA_BUNDLE"]


def test_trust_bundle_errors_name_the_setting(tmp_path):
    with pytest.raises(tls.TlsConfigError) as info:
        tls.trust_env({"ROCKET_WEB_TRUST_BUNDLE": str(tmp_path / "missing.pem")}, tmp_path)
    assert info.value.setting == "ROCKET_WEB_TRUST_BUNDLE"
    junk = tmp_path / "junk.pem"
    junk.write_text("nothing", encoding="ascii")
    with pytest.raises(tls.TlsConfigError) as info:
        tls.trust_env({"ROCKET_WEB_TRUST_BUNDLE": str(junk)}, tmp_path)
    assert info.value.setting == "ROCKET_WEB_TRUST_BUNDLE"


# --- platform CA download (6.6) ----------------------------------------------

@pytest.fixture()
def client():
    app = FastAPI()
    app.include_router(ca_route.router, prefix="/api/v1/rocket")
    return TestClient(app)


URL = "/api/v1/rocket/platform-ca.crt"


def test_serves_the_certificate(ca, client, monkeypatch):
    cert_pem, _, path = ca
    monkeypatch.setenv("ROCKET_PLATFORM_CA_FILE", str(path))
    r = client.get(URL)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/x-x509-ca-cert")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.text.strip() == cert_pem.strip()
    assert client.head(URL).status_code == 200


def test_never_serves_private_keys(ca, client, monkeypatch, tmp_path):
    cert_pem, key_pem, _ = ca
    mixed = tmp_path / "mixed.pem"
    mixed.write_text(key_pem + "\n" + cert_pem, encoding="ascii")
    monkeypatch.setenv("ROCKET_PLATFORM_CA_FILE", str(mixed))
    r = client.get(URL)
    assert r.status_code == 200
    assert "PRIVATE KEY" not in r.text
    assert r.text.strip() == cert_pem.strip()


def test_key_only_file_is_404(ca, client, monkeypatch, tmp_path):
    only_key = tmp_path / "key.pem"
    only_key.write_text(ca[1], encoding="ascii")
    monkeypatch.setenv("ROCKET_PLATFORM_CA_FILE", str(only_key))
    assert client.get(URL).status_code == 404


def test_404_when_unset_missing_oversized_or_corrupt(client, monkeypatch, tmp_path):
    monkeypatch.delenv("ROCKET_PLATFORM_CA_FILE", raising=False)
    assert client.get(URL).status_code == 404
    assert client.head(URL).status_code == 404
    monkeypatch.setenv("ROCKET_PLATFORM_CA_FILE", str(tmp_path / "nope.pem"))
    assert client.get(URL).status_code == 404
    monkeypatch.setenv("ROCKET_PLATFORM_CA_FILE", str(tmp_path))  # a directory
    assert client.get(URL).status_code == 404
    big = tmp_path / "big.pem"
    big.write_bytes(b"A" * (ca_route.MAX_BYTES + 1))
    monkeypatch.setenv("ROCKET_PLATFORM_CA_FILE", str(big))
    assert client.get(URL).status_code == 404
    bad = tmp_path / "bad.pem"
    bad.write_text("-----BEGIN CERTIFICATE-----\n!!!!\n-----END CERTIFICATE-----\n", encoding="ascii")
    monkeypatch.setenv("ROCKET_PLATFORM_CA_FILE", str(bad))
    assert client.get(URL).status_code == 404
