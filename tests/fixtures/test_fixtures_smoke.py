"""Smoke tests for the fixtures. **Validates: Requirements 10.1, 10.12, 12.4**"""

import base64
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fixtures import MockOIDC, MockOpenAI, TempSQLiteDB, verify_rs256  # noqa: E402

REDIRECT = "http://localhost/oauth/oidc/callback"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def _authorize(oidc, scenario=None):
    q = {"client_id": oidc.client_id, "redirect_uri": REDIRECT, "state": "s1", "nonce": "n1", "response_type": "code"}
    if scenario:
        q["scenario"] = scenario
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        opener.open(f"{oidc.issuer}/authorize?{urllib.parse.urlencode(q)}")
    except urllib.error.HTTPError as e:
        return dict(urllib.parse.parse_qsl(urllib.parse.urlparse(e.headers["Location"]).query))
    raise AssertionError("expected redirect")


def _token(oidc, code):
    data = urllib.parse.urlencode({
        "grant_type": "authorization_code", "code": code, "client_id": oidc.client_id,
        "client_secret": oidc.client_secret, "redirect_uri": REDIRECT}).encode()
    with urllib.request.urlopen(f"{oidc.issuer}/token", data) as r:
        return json.load(r)


def _claims(tok):
    p = tok.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4)))


def _jwk(oidc):
    with urllib.request.urlopen(f"{oidc.issuer}/jwks") as r:
        return json.load(r)["keys"][0]


def test_discovery_and_success():
    with MockOIDC() as oidc:
        with urllib.request.urlopen(oidc.discovery_url) as r:
            disc = json.load(r)
        assert disc["jwks_uri"] == f"{oidc.issuer}/jwks"
        params = _authorize(oidc)
        assert params["state"] == "s1"
        tok = _token(oidc, params["code"])["id_token"]
        assert verify_rs256(tok, _jwk(oidc))
        assert _claims(tok)["email"] == "user@example.com"
        assert _claims(tok)["nonce"] == "n1"


def test_error_and_denied_return_no_code():
    with MockOIDC() as oidc:
        assert _authorize(oidc, "error")["error"] == "server_error"
        assert _authorize(oidc, "denied")["error"] == "access_denied"


def test_invalid_token_fails_signature():
    with MockOIDC() as oidc:
        tok = _token(oidc, _authorize(oidc, "invalid_token")["code"])["id_token"]
        assert not verify_rs256(tok, _jwk(oidc))


def test_domain_outside_scenario():
    with MockOIDC() as oidc:
        tok = _token(oidc, _authorize(oidc, "domain_outside")["code"])["id_token"]
        assert verify_rs256(tok, _jwk(oidc))
        assert not _claims(tok)["email"].endswith("@example.com")


def test_mock_openai_models_chat_and_auth():
    with MockOpenAI(api_key="k") as api:
        req = urllib.request.Request(f"{api.base_url}/models", headers={"Authorization": "Bearer k"})
        with urllib.request.urlopen(req) as r:
            assert json.load(r)["data"][0]["id"] == "mock-model"
        try:
            urllib.request.urlopen(f"{api.base_url}/models")
            raise AssertionError("expected 401")
        except urllib.error.HTTPError as e:
            assert e.code == 401
        body = json.dumps({"model": "mock-model", "messages": [], "stream": True}).encode()
        req = urllib.request.Request(f"{api.base_url}/chat/completions", body,
                                     {"Authorization": "Bearer k", "Content-Type": "application/json"})
        with urllib.request.urlopen(req) as r:
            assert b"[DONE]" in r.read()


def test_temp_db_is_isolated_and_removed():
    with TempSQLiteDB() as a, TempSQLiteDB() as b:
        assert a.path != b.path
        c = a.connect()
        c.execute("create table t(x)")
        c.commit()
        c.close()
        assert not b.connect().execute("select name from sqlite_master").fetchall()
        path = a.path
    assert not path.exists()
