"""Task 6.3: code execution was removed (GHSA-482j, GHSA-4r2p, server side).
`POST /api/v1/utils/code/execute` answers 404, the Jupyter client is gone, the
code-interpreter prompt and execution loop are gone, the flags are forced off
and the admin config endpoint accepts and discards the old fields.
**Validates: Requirements 2.5, 3.3**
"""
import importlib
import logging
import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"


@pytest.mark.parametrize("who", ["anon", "user", "admin"])
@pytest.mark.parametrize("method", ["GET", "POST", "PUT", "DELETE"])
def test_code_execute_route_returns_404_or_405(client, user_a, admin, who, method):
    headers = {"anon": {}, "user": user_a.headers, "admin": admin.headers}[who]
    kwargs = {"json": {"code": "print(1)"}} if method in ("POST", "PUT") else {}
    r = client.request(method, "/api/v1/utils/code/execute", headers=headers, **kwargs)
    assert r.status_code in (404, 405)
    if method == "POST":
        assert r.status_code == 404 or r.status_code == 405


def test_code_execute_post_is_not_a_registered_route(webui_app):
    paths = {
        (r.path, m)
        for r in webui_app.app.routes
        for m in (getattr(r, "methods", None) or ())
    }
    assert ("/api/v1/utils/code/execute", "POST") not in paths


def test_code_format_still_works_and_executes_nothing(client, user_a):
    r = client.post(
        "/api/v1/utils/code/format", json={"code": "x=1"}, headers=user_a.headers
    )
    assert r.status_code == 200 and r.json()["code"] == "x = 1\n"


def test_jupyter_client_module_is_gone():
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("open_webui.utils.code_interpreter")


def test_no_code_interpreter_handling_left_in_backend():
    root = BACKEND / "open_webui"
    needles = ("execute_code_jupyter", "execute:python", "DEFAULT_CODE_INTERPRETER_PROMPT")
    offenders = [
        f"{p.relative_to(root)}: {n}"
        for p in root.rglob("*.py")
        for n in needles
        if n in p.read_text(encoding="utf-8", errors="ignore")
    ]
    assert offenders == []


def test_flags_are_false_in_config_module():
    from open_webui import config

    assert config.ENABLE_CODE_EXECUTION is False
    assert config.ENABLE_CODE_INTERPRETER is False


def test_env_cannot_enable_code_execution_and_warns_once():
    code = (
        "import logging, sys\n"
        "from open_webui import config\n"
        "assert config.ENABLE_CODE_EXECUTION is False\n"
        "assert config.ENABLE_CODE_INTERPRETER is False\n"
    )
    import os

    env = {
        **os.environ,
        "ENABLE_CODE_EXECUTION": "true",
        "ENABLE_CODE_INTERPRETER": "true",
        "PYTHONPATH": str(BACKEND),
    }
    p = subprocess.run(
        [sys.executable, "-c", code], env=env, capture_output=True, text=True, cwd=BACKEND
    )
    assert p.returncode == 0, p.stderr[-2000:]
    out = p.stdout + p.stderr
    assert out.count("ENABLE_CODE_EXECUTION ignorado") == 1
    assert out.count("ENABLE_CODE_INTERPRETER ignorado") == 1


def test_app_config_reports_code_features_off(client, user_a):
    cfg = client.get("/api/config", cookies={"token": user_a.headers["Authorization"].split()[-1]}).json()
    features = cfg.get("features", {})
    assert features.get("enable_code_execution") is False
    assert features.get("enable_code_interpreter") is False


def test_admin_code_execution_config_is_ignored(client, admin, user_a):
    body = {
        "ENABLE_CODE_EXECUTION": True,
        "CODE_EXECUTION_ENGINE": "jupyter",
        "CODE_EXECUTION_JUPYTER_URL": "http://169.254.169.254",
        "CODE_EXECUTION_JUPYTER_AUTH": "token",
        "CODE_EXECUTION_JUPYTER_AUTH_TOKEN": "t",
        "CODE_EXECUTION_JUPYTER_AUTH_PASSWORD": "p",
        "CODE_EXECUTION_JUPYTER_TIMEOUT": 60,
        "ENABLE_CODE_INTERPRETER": True,
        "CODE_INTERPRETER_ENGINE": "jupyter",
        "CODE_INTERPRETER_PROMPT_TEMPLATE": "x",
        "CODE_INTERPRETER_JUPYTER_URL": "http://x",
        "CODE_INTERPRETER_JUPYTER_AUTH": "token",
        "CODE_INTERPRETER_JUPYTER_AUTH_TOKEN": "t",
        "CODE_INTERPRETER_JUPYTER_AUTH_PASSWORD": "p",
        "CODE_INTERPRETER_JUPYTER_TIMEOUT": 60,
    }
    r = client.post("/api/v1/configs/code_execution", json=body, headers=admin.headers)
    assert r.status_code == 200
    data = r.json()
    assert data["ENABLE_CODE_EXECUTION"] is False
    assert data["ENABLE_CODE_INTERPRETER"] is False
    assert data["CODE_EXECUTION_JUPYTER_URL"] is None
    r = client.get("/api/v1/configs/code_execution", headers=admin.headers)
    assert r.status_code == 200 and r.json()["ENABLE_CODE_EXECUTION"] is False
    # still admin-only
    assert client.get("/api/v1/configs/code_execution", headers=user_a.headers).status_code in (401, 403)
    assert client.get("/api/v1/configs/code_execution").status_code in (401, 403)
