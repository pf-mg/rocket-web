"""Keycloak realm: the public redirect URIs and web origins are https://.

The public hosts come from env-substituted
variables; the only literal hosts allowed are loopback ones.
"""
import json
import re
from pathlib import Path

REALM = Path(__file__).resolve().parents[2] / "local" / "keycloak" / "rocket-realm.json"
COMPOSE = REALM.parents[2] / "docker-compose.yaml"
LOOPBACK = ("localhost", "127.0.0.1")


def _client(client_id):
    data = json.loads(REALM.read_text(encoding="utf-8"))
    return next(c for c in data["clients"] if c["clientId"] == client_id)


def _public(entries, var):
    return [e for e in entries if e.startswith("${" + var + ":")]


def test_panel_public_urls_are_https_and_env_substituted():
    client = _client("pleiades-panel")
    for key in ("redirectUris", "webOrigins"):
        public = _public(client[key], "PLEIADES_PANEL_PUBLIC_URL")
        assert public and all(e.startswith("${PLEIADES_PANEL_PUBLIC_URL:https://") for e in public)


def test_rocket_web_public_urls_are_https_and_env_substituted():
    client = _client("rocket-web")
    for key in ("redirectUris", "webOrigins"):
        public = _public(client[key], "ROCKET_WEB_PUBLIC_URL")
        assert public and all(e.startswith("${ROCKET_WEB_PUBLIC_URL:https://") for e in public)


def test_panel_web_origins_not_empty_and_https():
    origins = _client("pleiades-panel")["webOrigins"]
    assert origins and all(o.startswith(("https://", "${")) for o in origins)


def test_no_literal_non_loopback_hosts_in_realm():
    text = REALM.read_text(encoding="utf-8")
    for host in re.findall(r"https?://([^/:\"$}]+)", text):
        assert host in LOOPBACK, host


def test_compose_default_for_rocket_web_public_url_is_https():
    assert "ROCKET_WEB_PUBLIC_URL:-https://" in COMPOSE.read_text(encoding="utf-8")
