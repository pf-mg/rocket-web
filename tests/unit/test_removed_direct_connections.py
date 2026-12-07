"""Task 6.5: direct connections were removed (GHSA-cm35).
A chat request never gets forwarded to the browser (`request:chat:completion`
socket event), `model_item` from the body is ignored, the flag is forced off
(with a one-time warning when the environment tries to enable it) and the
admin config endpoint accepts and discards the value until task 7.1.
**Validates: Requirements 2.5, 3.3**
"""
import asyncio
import os
import pathlib
import subprocess
import sys
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"


def test_direct_chat_completion_function_is_gone(webui_app):
    from open_webui.utils import chat

    assert not hasattr(chat, "generate_direct_chat_completion")


def test_no_direct_handling_left_in_backend():
    root = BACKEND / "open_webui"
    needles = (
        "request:chat:completion",
        "request.state.direct",
        'getattr(request.state, "direct"',
        'model_item.get("direct"',
    )
    offenders = [
        f"{p.relative_to(root).as_posix()}: {n}"
        for p in root.rglob("*.py")
        if "migrations" not in p.parts
        for n in needles
        if n in p.read_text(encoding="utf-8", errors="ignore")
    ]
    assert offenders == []


def test_state_direct_flag_does_not_route_to_event_caller(webui_app, monkeypatch):
    from open_webui.utils import chat

    called = []
    monkeypatch.setattr(
        "open_webui.socket.main.get_event_call",
        lambda *a, **k: called.append(1),
        raising=False,
    )
    state = types.SimpleNamespace(
        direct=True, model={"id": "evil", "name": "evil", "direct": True}
    )
    request = types.SimpleNamespace(app=webui_app.app, state=state)
    user = types.SimpleNamespace(id="u", role="user")
    with pytest.raises(Exception, match="Model not found"):
        asyncio.run(
            chat.generate_chat_completion(
                request, {"model": "evil", "messages": [], "stream": True}, user
            )
        )
    assert called == []


@pytest.mark.parametrize("stream", [True, False])
def test_model_item_direct_in_body_is_ignored(client, user_a, stream):
    r = client.post(
        "/api/chat/completions",
        json={
            "model": "evil-direct-model",
            "messages": [{"role": "user", "content": "hi"}],
            "stream": stream,
            "model_item": {"id": "evil-direct-model", "direct": True},
        },
        headers=user_a.headers,
    )
    assert r.status_code == 400
    assert "Model not found" in r.text


def test_chat_completed_ignores_model_item_direct(client, user_a):
    r = client.post(
        "/api/chat/completed",
        json={
            "model": "evil-direct-model",
            "messages": [],
            "model_item": {"id": "evil-direct-model", "direct": True},
        },
        headers=user_a.headers,
    )
    assert r.status_code == 400
    assert "Model not found" in r.text


def test_config_endpoint_accepts_and_discards_value(client, admin):
    r = client.post(
        "/api/v1/configs/direct_connections",
        json={"ENABLE_DIRECT_CONNECTIONS": True},
        headers=admin.headers,
    )
    assert r.status_code == 200 and r.json() == {"ENABLE_DIRECT_CONNECTIONS": False}
    r = client.get("/api/v1/configs/direct_connections", headers=admin.headers)
    assert r.json() == {"ENABLE_DIRECT_CONNECTIONS": False}


def test_config_endpoint_still_requires_admin(client, user_a):
    assert (
        client.get("/api/v1/configs/direct_connections", headers=user_a.headers).status_code
        in (401, 403)
    )


def test_features_never_advertise_direct_connections(client, user_a):
    r = client.get("/api/config", headers=user_a.headers)
    assert r.status_code == 200
    assert r.json().get("features", {}).get("enable_direct_connections", False) is False


def test_flag_is_off_in_config_module(webui_app):
    from open_webui import config

    assert config.ENABLE_DIRECT_CONNECTIONS is False


def test_env_cannot_enable_direct_connections_and_warns_once():
    code = (
        "from open_webui import config\n"
        "assert config.ENABLE_DIRECT_CONNECTIONS is False\n"
    )
    env = {**os.environ, "ENABLE_DIRECT_CONNECTIONS": "true", "PYTHONPATH": str(BACKEND)}
    p = subprocess.run(
        [sys.executable, "-c", code], env=env, capture_output=True, text=True, cwd=BACKEND
    )
    assert p.returncode == 0, p.stderr[-2000:]
    assert (p.stdout + p.stderr).count("ENABLE_DIRECT_CONNECTIONS ignorado") == 1


