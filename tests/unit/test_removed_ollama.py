"""Task 6.4: Ollama was removed (GHSA-rcvp, GHSA-9rpj).
`/ollama/*` answers 404, the model list never has Ollama entries, the
`ENABLE_OLLAMA_API` flag is forced off (with a one-time warning when the
environment tries to enable it), the `ollama` embedding engine is rejected
and the image no longer installs Ollama.
**Validates: Requirements 2.5, 3.3**
"""
import asyncio
import importlib
import os
import pathlib
import subprocess
import sys
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"

PATHS = [
    "/ollama",
    "/ollama/",
    "/ollama/api/tags",
    "/ollama/api/version",
    "/ollama/api/chat",
    "/ollama/api/generate",
    "/ollama/api/pull",
    "/ollama/api/delete",
    "/ollama/config",
    "/ollama/config/update",
    "/ollama/urls",
    "/ollama/v1/chat/completions",
    "/ollama/v1/models",
    "/ollama/api/models/download/0",
]


@pytest.mark.parametrize("who", ["anon", "user", "admin"])
@pytest.mark.parametrize("method", ["GET", "POST", "PUT", "DELETE"])
@pytest.mark.parametrize("path", PATHS)
def test_ollama_routes_return_404(client, user_a, admin, who, method, path):
    headers = {"anon": {}, "user": user_a.headers, "admin": admin.headers}[who]
    kwargs = {"json": {}} if method in ("POST", "PUT") else {}
    assert client.request(method, path, headers=headers, **kwargs).status_code == 404


def test_ollama_router_module_and_converters_are_gone():
    for name in ("open_webui.routers.ollama", "open_webui.utils.response"):
        with pytest.raises(ModuleNotFoundError):
            importlib.import_module(name)
    from open_webui.utils import payload

    assert not hasattr(payload, "convert_payload_openai_to_ollama")
    assert not hasattr(payload, "apply_model_params_to_body_ollama")


def test_no_ollama_code_left_in_backend_outside_config():
    root = BACKEND / "open_webui"
    # misc.py keeps parse_ollama_modelfile: the old migration 010 imports it.
    # bocha.py only has an unrelated utm_source=ollama query string.
    allowed = {"config.py", "env.py", "constants.py", "main.py", "retrieval.py", "misc.py", "bocha.py"}
    offenders = [
        p.relative_to(root).as_posix()
        for p in root.rglob("*.py")
        if "migrations" not in p.parts
        and p.name not in allowed
        and "ollama" in p.read_text(encoding="utf-8", errors="ignore").lower()
    ]
    assert offenders == []


def test_model_list_has_no_ollama_entries_even_if_config_has_urls(webui_app, monkeypatch):
    from open_webui.utils.models import get_all_base_models

    cfg = webui_app.app.state.config
    for key, value in (
        ("OLLAMA_BASE_URLS", ["http://127.0.0.1:9"]),
        ("ENABLE_OLLAMA_API", True),
    ):
        monkeypatch.setitem(cfg._state, key, types.SimpleNamespace(value=value))
    request = types.SimpleNamespace(app=webui_app.app)
    models = asyncio.run(get_all_base_models(request, user=None))
    assert all(m.get("owned_by") != "ollama" and "ollama" not in m for m in models)


def test_flag_is_off_in_config_module():
    from open_webui import config

    assert config.ENABLE_OLLAMA_API is False
    assert config.OLLAMA_BASE_URLS == []
    assert not hasattr(config, "RAG_OLLAMA_BASE_URL")


def test_env_cannot_enable_ollama_and_warns():
    code = (
        "from open_webui import config\n"
        "assert config.ENABLE_OLLAMA_API is False\n"
        "assert config.OLLAMA_BASE_URLS == []\n"
    )
    env = {
        **os.environ,
        "ENABLE_OLLAMA_API": "true",
        "OLLAMA_BASE_URL": "http://127.0.0.1:11434",
        "PYTHONPATH": str(BACKEND),
    }
    p = subprocess.run(
        [sys.executable, "-c", code], env=env, capture_output=True, text=True, cwd=BACKEND
    )
    assert p.returncode == 0, p.stderr[-2000:]
    out = p.stdout + p.stderr
    assert out.count("ENABLE_OLLAMA_API ignorado") == 1
    assert out.count("OLLAMA_BASE_URL ignorado") == 1


def test_ollama_embedding_engine_is_rejected(client, admin):
    r = client.post(
        "/api/v1/retrieval/embedding/update",
        json={"embedding_engine": "ollama", "embedding_model": "x"},
        headers=admin.headers,
    )
    assert r.status_code == 400
    r = client.get("/api/v1/retrieval/embedding", headers=admin.headers)
    assert r.status_code == 200
    assert r.json()["embedding_engine"] != "ollama"


def test_embedding_functions_have_no_ollama_engine():
    from open_webui.retrieval import utils

    assert not hasattr(utils, "generate_ollama_batch_embeddings")
    with pytest.raises(ValueError):
        utils.get_embedding_function("ollama", "m", None, "", "", 1)


def test_image_does_not_install_or_configure_ollama():
    for name in ("Dockerfile", "backend/start.sh", "docker-compose.yaml", ".env.example"):
        text = (ROOT / name).read_text(encoding="utf-8").lower()
        assert "ollama" not in text, name
