"""Task 6.6: LDAP was removed (GHSA-2r4p-jpmg-48f4 is closed by removal).
`POST /api/v1/auths/ldap` and `/api/v1/auths/admin/config/ldap*` answer 404, the
flag is forced off (with a one-time warning when the environment tries to enable
it) and the `ldap3` dependency is gone.
**Validates: Requirements 2.5**
"""
import os
import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"


@pytest.mark.parametrize(
    "method,path",
    [
        ("POST", "/api/v1/auths/ldap"),
        ("GET", "/api/v1/auths/admin/config/ldap"),
        ("POST", "/api/v1/auths/admin/config/ldap"),
        ("GET", "/api/v1/auths/admin/config/ldap/server"),
        ("POST", "/api/v1/auths/admin/config/ldap/server"),
    ],
)
@pytest.mark.parametrize("who", ["anon", "user", "admin"])
def test_ldap_routes_are_404(client, user_a, admin, method, path, who):
    headers = {"anon": {}, "user": user_a.headers, "admin": admin.headers}[who]
    kwargs = {"json": {"user": "x", "password": ""}} if method == "POST" else {}
    assert client.request(method, path, headers=headers, **kwargs).status_code == 404


def test_no_ldap_code_left_in_backend():
    root = BACKEND / "open_webui"
    offenders = [
        f"{p.relative_to(root).as_posix()}: {n}"
        for p in root.rglob("*.py")
        if "migrations" not in p.parts
        for n in ("ldap3", "LdapForm", "ldap_auth", "LDAP_SERVER_HOST", "is_acceptable_ldap_password")
        if n in p.read_text(encoding="utf-8", errors="ignore")
    ]
    assert offenders == []


def test_ldap3_not_a_dependency():
    for rel in ("backend/requirements.txt", "pyproject.toml"):
        assert "ldap3" not in (ROOT / rel).read_text(encoding="utf-8").lower()


def test_signin_config_never_advertises_ldap(client, user_a):
    r = client.get("/api/config", headers=user_a.headers)
    assert r.status_code == 200
    assert r.json().get("features", {}).get("enable_ldap", False) is False


def test_flag_is_off_in_config_module(webui_app):
    from open_webui import config

    assert config.ENABLE_LDAP is False


def test_env_cannot_enable_ldap_and_warns_once():
    code = "from open_webui import config\nassert config.ENABLE_LDAP is False\n"
    env = {**os.environ, "ENABLE_LDAP": "true", "PYTHONPATH": str(BACKEND)}
    p = subprocess.run(
        [sys.executable, "-c", code], env=env, capture_output=True, text=True, cwd=BACKEND
    )
    assert p.returncode == 0, p.stderr[-2000:]
    assert (p.stdout + p.stderr).count("ENABLE_LDAP ignorado") == 1
