"""Task 6.2: tools, functions and tool servers were removed (GHSA-7429,
GHSA-p4fx, GHSA-3r7g). Routes answer 404, the exec-based plugin loader is
gone, `tool_ids`/`tool_servers` in a completion body are ignored, and plain
chat keeps working.
**Validates: Requirements 2.5, 3.3**
"""
import copy
import importlib
import json
from types import SimpleNamespace

import pytest

METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE"]
PATHS = [
    "/api/v1/tools",
    "/api/v1/tools/",
    "/api/v1/tools/create",
    "/api/v1/tools/id/abc",
    "/api/v1/tools/id/abc/update",
    "/api/v1/tools/id/abc/valves",
    "/api/v1/functions",
    "/api/v1/functions/",
    "/api/v1/functions/create",
    "/api/v1/functions/id/abc",
    "/api/v1/functions/id/abc/toggle",
    "/api/v1/functions/id/abc/valves/update",
]


@pytest.mark.parametrize("who", ["anon", "user", "admin"])
@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("path", PATHS)
def test_tool_and_function_routes_return_404(client, user_a, admin, who, method, path):
    headers = {"anon": {}, "user": user_a.headers, "admin": admin.headers}[who]
    kwargs = {"json": {}} if method in ("POST", "PUT", "PATCH") else {}
    assert client.request(method, path, headers=headers, **kwargs).status_code == 404


@pytest.mark.parametrize("who", ["anon", "user"])
def test_chat_actions_route_is_gone(client, user_a, who):
    headers = {"anon": {}, "user": user_a.headers}[who]
    r = client.post("/api/chat/actions/abc", json={}, headers=headers)
    assert r.status_code in (404, 405)


@pytest.mark.parametrize(
    "module",
    [
        "open_webui.utils.plugin",
        "open_webui.utils.tools",
        "open_webui.utils.filter",
        "open_webui.functions",
        "open_webui.routers.tools",
        "open_webui.routers.functions",
    ],
)
def test_plugin_loader_modules_are_gone(module):
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module(module)


def test_no_exec_based_loader_in_backend():
    import pathlib
    import re

    root = pathlib.Path(__file__).resolve().parents[2] / "backend" / "open_webui"
    pattern = re.compile(r"^\s*exec\(", re.M)
    offenders = [
        str(p.relative_to(root))
        for p in root.rglob("*.py")
        if pattern.search(p.read_text(encoding="utf-8", errors="ignore"))
    ]
    assert offenders == []


def test_tool_server_config_is_ignored(client, admin, webui_app):
    body = {
        "TOOL_SERVER_CONNECTIONS": [
            {"url": "http://x.test", "path": "o.json", "auth_type": None, "key": None, "config": {}}
        ]
    }
    r = client.post("/api/v1/configs/tool_servers", json=body, headers=admin.headers)
    assert r.status_code == 200 and r.json()["TOOL_SERVER_CONNECTIONS"] == []
    r = client.get("/api/v1/configs/tool_servers", headers=admin.headers)
    assert r.json()["TOOL_SERVER_CONNECTIONS"] == []
    assert not hasattr(webui_app.app.state.config, "TOOL_SERVER_CONNECTIONS")


# --------------------------------------------------------------------------
# Plain chat keeps working; tool_ids / tool_servers are ignored
# --------------------------------------------------------------------------
UPSTREAM_URL = "http://upstream.test/v1"
SENT: list[dict] = []


class _FakeResponse:
    status = 200
    headers = {"Content-Type": "application/json"}

    def __init__(self, payload):
        self._payload = payload

    async def json(self):
        return self._payload

    async def text(self):
        return "ok"

    def raise_for_status(self):
        return None

    def close(self):
        return None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


class _FakeSession:
    def __init__(self, *a, **k):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    def get(self, url, headers=None, **kwargs):
        return _FakeResponse({"object": "list", "data": [{"id": "base-x"}]})

    async def request(self, method, url, data=None, headers=None, **kwargs):
        SENT.append(json.loads(data))
        return _FakeResponse(
            {
                "id": "x",
                "object": "chat.completion",
                "model": "base-x",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": "pong"},
                    }
                ],
            }
        )

    async def close(self):
        return None


async def _fake_get_all_models(request, user=None):
    data = [
        {
            "id": "base-x",
            "name": "base-x",
            "object": "model",
            "owned_by": "openai",
            "openai": {"id": "base-x"},
            "urlIdx": 0,
        }
    ]
    request.app.state.OPENAI_MODELS = {m["id"]: m for m in data}
    return {"data": data}


@pytest.fixture
def stub_openai(webui_app):
    import aiohttp
    from open_webui.routers import openai as openai_router

    config = webui_app.app.state.config
    names = ("ENABLE_OPENAI_API", "OPENAI_API_BASE_URLS", "OPENAI_API_KEYS", "OPENAI_API_CONFIGS")
    saved = {k: copy.deepcopy(getattr(config, k)) for k in names}
    config.ENABLE_OPENAI_API = True
    config.OPENAI_API_BASE_URLS = [UPSTREAM_URL]
    config.OPENAI_API_KEYS = ["k0"]
    config.OPENAI_API_CONFIGS = {}
    mp = pytest.MonkeyPatch()
    mp.setattr(
        openai_router,
        "aiohttp",
        SimpleNamespace(
            ClientSession=_FakeSession,
            ClientTimeout=aiohttp.ClientTimeout,
            ClientError=aiohttp.ClientError,
        ),
    )
    mp.setattr(openai_router, "get_all_models", _fake_get_all_models)
    webui_app.app.state.MODELS = {}
    del SENT[:]
    yield
    mp.undo()
    for k, v in saved.items():
        setattr(config, k, v)
    webui_app.app.state.MODELS = {}
    webui_app.app.state.OPENAI_MODELS = {}


@pytest.mark.parametrize(
    "extra",
    [
        {},
        {"tool_ids": ["some-tool"]},
        {"tool_servers": [{"url": "http://169.254.169.254", "specs": [{"name": "t"}]}]},
        {"tool_ids": ["a"], "params": {"function_calling": "native"}},
    ],
)
def test_plain_chat_completion_works_and_ignores_tools(client, admin, stub_openai, extra):
    body = {"model": "base-x", "stream": False, "messages": [{"role": "user", "content": "ping"}], **extra}
    r = client.post("/api/chat/completions", json=body, headers=admin.headers)
    assert r.status_code == 200, r.text
    assert r.json()["choices"][0]["message"]["content"] == "pong"
    assert len(SENT) == 1
    assert "tools" not in SENT[0]
    assert "tool_ids" not in SENT[0] and "tool_servers" not in SENT[0]
