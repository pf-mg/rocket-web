"""Preservation examples (task 3.2): behavior that must not change with the hardening.

These tests pass on the current code and must keep passing after the fixes.
They cover personal API keys (key-status), the user's own chat, upload and
memories, security headers, CORS and the development ports of scripts/dev.ps1.

**Validates: Requirements 3.1, 3.3, 3.4, 3.6**
"""

from __future__ import annotations

import re
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

COMPOSE_HEADER_ENV = {
    "XFRAME_OPTIONS": "DENY",
    "XCONTENT_TYPE": "nosniff",
    "REFERRER_POLICY": "strict-origin-when-cross-origin",
    "PERMISSIONS_POLICY": "camera=(),geolocation=(),payment=(),usb=(),midi=(),microphone=(self)",
    "CONTENT_SECURITY_POLICY": "default-src 'self'; frame-ancestors 'none'; object-src 'none'",
}


def _fake_embedding(query, prefix=None, user=None):
    if isinstance(query, list):
        return [[0.1, 0.2, 0.3] for _ in query]
    return [0.1, 0.2, 0.3]


@pytest.fixture()
def fake_embeddings(webui_app):
    state = webui_app.app.state
    original = state.EMBEDDING_FUNCTION
    state.EMBEDDING_FUNCTION = _fake_embedding
    yield
    state.EMBEDDING_FUNCTION = original


# ---------------------------------------------------------------- 3.4 key-status


def _make_key(client, user) -> str:
    r = client.post("/api/v1/auths/api_key", headers=user.headers)
    assert r.status_code == 200, r.text
    key = r.json()["api_key"]
    assert key.startswith("sk-")
    return key


def test_key_status_accepts_valid_personal_key(client, user_a):
    key = _make_key(client, user_a)
    r = client.get("/api/v1/rocket/key-status", headers={"Authorization": f"Bearer {key}"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["id"] == user_a.id
    assert body["email"] == user_a.email
    assert body["role"] == "user"


def test_key_status_rejects_invalid_or_missing_key(client):
    assert client.get("/api/v1/rocket/key-status").status_code == 401
    r = client.get(
        "/api/v1/rocket/key-status", headers={"Authorization": "Bearer sk-not-a-real-key"}
    )
    assert r.status_code == 401


# ---------------------------------------------------------------- 3.3 own data


def test_user_creates_and_reads_own_chat(client, user_a):
    title = f"chat-{uuid.uuid4().hex[:8]}"
    r = client.post(
        "/api/v1/chats/new",
        headers=user_a.headers,
        json={"chat": {"title": title, "messages": [{"role": "user", "content": "oi"}]}},
    )
    assert r.status_code == 200, r.text
    chat_id = r.json()["id"]
    got = client.get(f"/api/v1/chats/{chat_id}", headers=user_a.headers)
    assert got.status_code == 200
    assert got.json()["chat"]["title"] == title
    assert any(c["id"] == chat_id for c in client.get("/api/v1/chats/", headers=user_a.headers).json())


def test_user_uploads_and_reads_own_file(client, user_a):
    r = client.post(
        "/api/v1/files/",
        headers=user_a.headers,
        params={"process": "false"},
        files={"file": ("nota.txt", b"conteudo proprio", "text/plain")},
    )
    assert r.status_code == 200, r.text
    fid = r.json()["id"]
    assert client.get(f"/api/v1/files/{fid}", headers=user_a.headers).status_code == 200
    content = client.get(f"/api/v1/files/{fid}/content", headers=user_a.headers)
    assert content.status_code == 200
    assert content.content == b"conteudo proprio"


def test_user_adds_and_lists_own_memory(client, user_a, fake_embeddings):
    text = f"memoria-{uuid.uuid4().hex[:8]}"
    r = client.post("/api/v1/memories/add", headers=user_a.headers, json={"content": text})
    assert r.status_code == 200, r.text
    mem_id = r.json()["id"]
    listed = client.get("/api/v1/memories/", headers=user_a.headers)
    assert listed.status_code == 200
    assert mem_id in [m["id"] for m in listed.json()]


def test_user_creates_own_knowledge_base(client, user_a, webui_app):
    import copy

    config = webui_app.app.state.config
    original = config.USER_PERMISSIONS
    perms = copy.deepcopy(original)
    perms.setdefault("workspace", {})["knowledge"] = True
    config.USER_PERMISSIONS = perms
    try:
        r = client.post(
            "/api/v1/knowledge/create",
            headers=user_a.headers,
            json={"name": "base-propria", "description": "d"},
        )
        assert r.status_code == 200, r.text
        kid = r.json()["id"]
        assert client.get(f"/api/v1/knowledge/{kid}", headers=user_a.headers).status_code == 200
    finally:
        config.USER_PERMISSIONS = original


# ---------------------------------------------------------------- 3.6 headers, CORS


def test_security_headers_present(client, monkeypatch):
    for k, v in COMPOSE_HEADER_ENV.items():
        monkeypatch.setenv(k, v)
    r = client.get("/health")
    assert r.status_code == 200
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert "microphone=(self)" in r.headers["permissions-policy"]
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"]


def test_compose_sets_the_security_header_variables():
    text = (ROOT / "docker-compose.yaml").read_text(encoding="utf-8")
    for var in ("XFRAME_OPTIONS", "XCONTENT_TYPE", "REFERRER_POLICY", "PERMISSIONS_POLICY",
                "CONTENT_SECURITY_POLICY", "CORS_ALLOW_ORIGIN"):
        assert re.search(rf"^\s+{var}:", text, re.M), f"{var} missing in docker-compose.yaml"
    assert "XFRAME_OPTIONS: \"${XFRAME_OPTIONS:-DENY}\"" in text
    assert "XCONTENT_TYPE: nosniff" in text


def test_cors_only_allows_the_configured_origin(client):
    ok = client.get("/health", headers={"Origin": "http://localhost:8080"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:8080"
    evil = client.get("/health", headers={"Origin": "https://evil.example"})
    assert evil.headers.get("access-control-allow-origin") is None
    pre = client.options(
        "/api/v1/chats/new",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"},
    )
    assert pre.headers.get("access-control-allow-origin") is None


# ---------------------------------------------------------------- 3.1 dev ports


def test_dev_script_ports_and_binding():
    text = (ROOT / "scripts" / "dev.ps1").read_text(encoding="utf-8")
    for var, default in (
        ("ROCKET_WEB_PORT", "17100"),
        ("ROCKET_WEB_BACKEND_PORT", "17101"),
        ("POSTGRES_PORT", "17102"),
        ("KEYCLOAK_PORT", "17103"),
    ):
        assert re.search(rf"Get-Env\s+'{var}'\s+'{default}'", text), f"{var} default {default}"
    m = re.search(r"'--host',\s*'([^']+)'", text)
    assert m and m.group(1) == "127.0.0.1", "backend must bind on 127.0.0.1"
    assert "--reload" in text
