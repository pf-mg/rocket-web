"""Task 6.7: configuration of removed features is read and discarded.

Environment variables warn once and never turn a removed feature on, persisted
values (config table) are ignored at load, default permissions report removed
features as false and the Kokoro TTS engine is rejected.
**Validates: Requirements 2.5**
"""
import json
import os
import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"

REMOVED_ENV = {
    "USER_PERMISSIONS_WORKSPACE_TOOLS_ACCESS": "true",
    "USER_PERMISSIONS_WORKSPACE_TOOLS_ALLOW_PUBLIC_SHARING": "true",
    "USER_PERMISSIONS_FEATURES_DIRECT_TOOL_SERVERS": "true",
    "USER_PERMISSIONS_FEATURES_CODE_INTERPRETER": "true",
    "AIOHTTP_CLIENT_TIMEOUT_TOOL_SERVER_DATA": "5",
    "AUDIO_TTS_ENGINE": "kokoro",
}


def _run(code, env_extra, data_dir, config_json=None):
    data_dir.mkdir(exist_ok=True)
    if config_json is not None:
        (data_dir / "config.json").write_text(json.dumps(config_json), encoding="utf-8")
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in REMOVED_ENV and not k.startswith("DATABASE_")
    }
    env.update(
        {
            **env_extra,
            "DATA_DIR": str(data_dir),
            "PYTHONPATH": str(BACKEND),
            "ENABLE_PERSISTENT_CONFIG": "true",
            "VECTOR_DB": "test-stub",
        }
    )
    return subprocess.run(
        [sys.executable, "-c", code],
        env=env,
        capture_output=True,
        text=True,
        cwd=BACKEND,
    )


def test_env_is_discarded_with_one_warning_each(tmp_path):
    code = (
        "from open_webui import config\n"
        "p = config.DEFAULT_USER_PERMISSIONS\n"
        "assert p['workspace']['tools'] is False\n"
        "assert p['sharing']['public_tools'] is False\n"
        "assert p['features']['direct_tool_servers'] is False\n"
        "assert p['features']['code_interpreter'] is False\n"
        "assert config.AUDIO_TTS_ENGINE.value == ''\n"
    )
    r = _run(code, REMOVED_ENV, tmp_path / "d")
    assert r.returncode == 0, r.stderr[-2000:]
    out = r.stdout + r.stderr
    for name in REMOVED_ENV:
        if name != "AUDIO_TTS_ENGINE":
            assert out.count(f"{name} ignorado") == 1, name
    assert out.count("AUDIO_TTS_ENGINE=kokoro ignorado") == 1


def test_persisted_values_are_ignored_at_startup(tmp_path):
    persisted = {
        "version": 0,
        "user": {
            "permissions": {
                "workspace": {"models": True, "tools": True},
                "sharing": {"public_tools": True},
                "features": {
                    "direct_tool_servers": True,
                    "code_interpreter": True,
                    "web_search": True,
                },
            }
        },
        "audio": {"tts": {"engine": "kokoro"}},
        "code_execution": {"enable": True},
        "code_interpreter": {"enable": True},
        "channels": {"enable": True},
        "direct": {"enable": True},
        "ollama": {"enable": True},
        "ldap": {"enable": True},
        "tool_server": {"connections": [{"url": "http://x"}]},
    }
    code = (
        "from open_webui import config\n"
        "from open_webui.utils.access_control import get_permissions\n"
        "v = config.USER_PERMISSIONS.value\n"
        "assert v['workspace']['tools'] is False, v\n"
        "assert v['workspace']['models'] is True\n"
        "assert v['sharing']['public_tools'] is False\n"
        "assert v['features']['direct_tool_servers'] is False\n"
        "assert v['features']['code_interpreter'] is False\n"
        "assert v['features']['web_search'] is True\n"
        "g = get_permissions('nobody', config.USER_PERMISSIONS.value)\n"
        "assert g['features']['code_interpreter'] is False\n"
        "assert config.AUDIO_TTS_ENGINE.value == ''\n"
        "assert config.ENABLE_CODE_EXECUTION is False\n"
        "assert config.ENABLE_CODE_INTERPRETER is False\n"
        "assert config.ENABLE_CHANNELS is False\n"
        "assert config.ENABLE_DIRECT_CONNECTIONS is False\n"
        "assert config.ENABLE_LDAP is False\n"
        "assert config.TOOL_SERVER_CONNECTIONS == []\n"
    )
    r = _run(code, {}, tmp_path / "d", persisted)
    assert r.returncode == 0, (r.stdout + r.stderr)[-3000:]
    assert "AUDIO_TTS_ENGINE (valor salvo)=kokoro ignorado" in r.stdout + r.stderr


def test_default_permissions_endpoint_reports_removed_features_false(client, admin):
    body = client.get("/api/v1/users/default/permissions", headers=admin.headers).json()
    assert body["workspace"]["tools"] is False
    assert body["sharing"]["public_tools"] is False
    assert body["features"]["direct_tool_servers"] is False
    assert body["features"]["code_interpreter"] is False


def test_default_permissions_update_cannot_enable_removed_features(client, admin):
    body = client.get("/api/v1/users/default/permissions", headers=admin.headers).json()
    body["workspace"]["tools"] = True
    body["features"]["code_interpreter"] = True
    r = client.post("/api/v1/users/default/permissions", json=body, headers=admin.headers)
    assert r.status_code == 200, r.text
    assert r.json()["workspace"]["tools"] is False
    assert r.json()["features"]["code_interpreter"] is False
    after = client.get("/api/v1/users/default/permissions", headers=admin.headers).json()
    assert after["features"]["code_interpreter"] is False


def test_user_permissions_never_report_removed_features(client, user_a):
    body = client.get("/api/v1/users/permissions", headers=user_a.headers).json()
    assert body["workspace"]["tools"] is False
    assert body["features"]["code_interpreter"] is False
    assert body["features"]["direct_tool_servers"] is False


@pytest.mark.parametrize("engine", ["kokoro", "browser-kokoro"])
def test_kokoro_tts_engine_is_rejected(client, admin, engine):
    cfg = client.get("/api/v1/audio/config", headers=admin.headers).json()
    cfg["tts"]["ENGINE"] = engine
    r = client.post("/api/v1/audio/config/update", json=cfg, headers=admin.headers)
    assert r.status_code == 400
    assert client.get("/api/v1/audio/config", headers=admin.headers).json()["tts"][
        "ENGINE"
    ] != engine


def test_sanitize_tts_engine_unit():
    from open_webui.config import sanitize_tts_engine

    assert sanitize_tts_engine("kokoro") == ""
    assert sanitize_tts_engine("Browser-Kokoro") == ""
    assert sanitize_tts_engine("openai") == "openai"
