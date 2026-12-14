"""Feature: rocket-web, Property 6: an authentication failure never creates a session

**Validates: Requirements 5.9, 5.11**

Limitation: the Open WebUI backend (authlib, FastAPI, SQLAlchemy) is not installed in
this environment, so ``open_webui.utils.oauth.handle_callback`` cannot be imported or run.
Instead the test drives the real Mock_OIDC fixture over HTTP (authorize -> token ->
JWKS/userinfo) and applies a reference callback (``reference_callback``) that mirrors the
checks of ``OAuthManager.handle_callback`` in ``backend/open_webui/utils/oauth.py``
(token exchange, signature/issuer/audience/expiry validation, userinfo fallback, e-mail
required, Allowed_Domains rule, 400 + ERROR_MESSAGES.INVALID_CRED, session only at the end).
The message is read from the real ``constants.py`` source, not hard-coded. The Svelte
login page fallback (``LOGIN_FAILURE_FALLBACK``) is read from its source too; both must
have a pt-BR translation (the default interface language).
This validates the fixture-level behaviour and the message contract, not the backend code.
"""
import base64
import http.client
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

import pytest
from hypothesis import given, settings, strategies as st

WEB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WEB / "tests"))

from fixtures.mock_oidc import (  # noqa: E402
    ALLOWED_DOMAIN,
    DEFAULT_CLIENT_ID,
    DEFAULT_CLIENT_SECRET,
    MockOIDC,
    RSAKey,
    _b64url,
    shared_key,
    verify_rs256,
)

REDIRECT_URI = "http://app.example.com/oauth/oidc/callback"
PT_BR = json.loads(
    (WEB / "src/lib/i18n/locales/pt-BR/translation.json").read_text(encoding="utf-8")
)


def _source_message(name: str) -> str:
    src = (WEB / "backend/open_webui/constants.py").read_text(encoding="utf-8")
    m = re.search(rf'^\s*{name}\s*=\s*"([^"]+)"', src, re.M)
    assert m, f"{name} not found in constants.py"
    return m.group(1)


INVALID_CRED = _source_message("INVALID_CRED")
FALLBACK = re.search(
    r"LOGIN_FAILURE_FALLBACK\s*=\s*'([^']+)'",
    (WEB / "src/routes/auth/+page.svelte").read_text(encoding="utf-8"),
).group(1)

_other_key = RSAKey(bits=1024)  # unrelated signer for the "wrong signature" case


class FaultyOIDC(MockOIDC):
    """Mock_OIDC plus token faults not covered by its built-in scenarios."""

    fault: str | None = None

    def make_id_token(self, email, nonce=None, corrupt=False):
        if self.fault is None or corrupt:
            return super().make_id_token(email, nonce, corrupt)
        now = int(time.time())
        claims = {
            "iss": self.issuer, "sub": "abc123", "aud": self.client_id,
            "iat": now, "exp": now + 3600, "email": email, "nonce": nonce,
        }
        key = self.key
        if self.fault == "missing_email":
            del claims["email"]
        elif self.fault == "wrong_issuer":
            claims["iss"] = "http://evil.example.org"
        elif self.fault == "wrong_audience":
            claims["aud"] = "another-client"
        elif self.fault == "expired":
            claims["exp"] = now - 10
        elif self.fault == "wrong_signature":
            key = _other_key
        header = {"alg": "RS256", "typ": "JWT", "kid": self.key.kid}
        h = _b64url(json.dumps(header, separators=(",", ":")).encode())
        p = _b64url(json.dumps(claims, separators=(",", ":")).encode())
        return f"{h}.{p}.{_b64url(key.sign(f'{h}.{p}'.encode()))}"

    def _handle(self, h, method):
        if self.fault == "missing_email" and urlparse(h.path).path == "/userinfo":
            return self._send(h, 200, {"sub": "abc123"})  # provider has no e-mail at all
        return super()._handle(h, method)


class AuthFailure(Exception):
    def __init__(self, status, detail):
        self.status, self.detail = status, detail


def _http(base, method, path, body=None, headers=None):
    u = urlparse(base)
    c = http.client.HTTPConnection(u.hostname, u.port, timeout=10)
    c.request(method, path, body=body, headers=headers or {})
    r = c.getresponse()
    data = r.read()
    out = (r.status, dict(r.getheaders()), data)
    c.close()
    return out


def _claims(token):
    pad = lambda s: s + "=" * (-len(s) % 4)  # noqa: E731
    return json.loads(base64.urlsafe_b64decode(pad(token.split(".")[1])))


def reference_callback(idp: MockOIDC, scenario: str, allowed_domains, sessions: list):
    """Mirror of OAuthManager.handle_callback; appends to ``sessions`` only on success."""
    nonce = "n-123"
    q = urlencode({"client_id": DEFAULT_CLIENT_ID, "redirect_uri": REDIRECT_URI, "state": "s1",
                   "nonce": nonce, "scenario": scenario, "response_type": "code"})
    status, headers, _ = _http(idp.issuer, "GET", f"/authorize?{q}")
    params = {k: v[0] for k, v in parse_qs(urlparse(headers["Location"]).query).items()}
    try:
        if "error" in params or "code" not in params:  # consent denied / provider error
            raise Exception("authorize error")
        form = urlencode({"grant_type": "authorization_code", "code": params["code"],
                          "client_id": DEFAULT_CLIENT_ID, "client_secret": DEFAULT_CLIENT_SECRET,
                          "redirect_uri": REDIRECT_URI})
        st_, _, data = _http(idp.issuer, "POST", "/token", form,
                             {"Content-Type": "application/x-www-form-urlencoded"})
        if st_ != 200:
            raise Exception("token endpoint error")
        token = json.loads(data)
        id_token = token["id_token"]
        jwks = json.loads(_http(idp.issuer, "GET", "/jwks")[2])["keys"]
        if not any(verify_rs256(id_token, k) for k in jwks):
            raise Exception("bad signature")
        c = _claims(id_token)
        if c.get("iss") != idp.issuer or c.get("aud") != DEFAULT_CLIENT_ID:
            raise Exception("bad iss/aud")
        if c.get("exp", 0) < time.time() or c.get("nonce") != nonce:
            raise Exception("expired or nonce")
    except Exception:
        raise AuthFailure(400, INVALID_CRED)
    user = c
    if "email" not in user:  # userinfo fallback, as in the backend
        st_, _, data = _http(idp.issuer, "GET", "/userinfo",
                             headers={"Authorization": f"Bearer {token['access_token']}"})
        user = json.loads(data) if st_ == 200 else {}
    email = user.get("email", "")
    if not email:
        raise AuthFailure(400, INVALID_CRED)
    email = email.lower()
    if "*" not in allowed_domains and email.split("@")[-1] not in allowed_domains:
        raise AuthFailure(400, INVALID_CRED)
    sessions.append(email)
    return email


# (name, builtin scenario, fault)
FAILURES = [
    ("denied", "denied", None),
    ("provider_error", "error", None),
    ("invalid_token", "invalid_token", None),
    ("domain_outside", "domain_outside", None),
    ("missing_email", "success", "missing_email"),
    ("wrong_signature", "success", "wrong_signature"),
    ("wrong_issuer", "success", "wrong_issuer"),
    ("wrong_audience", "success", "wrong_audience"),
    ("expired", "success", "expired"),
]

_local = st.from_regex(r"[a-z][a-z0-9._-]{0,15}", fullmatch=True)


@pytest.fixture(scope="module")
def idp():
    shared_key()
    with FaultyOIDC() as server:
        yield server


def test_positive_control_valid_login_creates_session(idp):
    idp.fault, idp.scenario, idp.email = None, "success", f"ok@{ALLOWED_DOMAIN}"
    sessions = []
    assert reference_callback(idp, "success", [ALLOWED_DOMAIN], sessions) == f"ok@{ALLOWED_DOMAIN}"
    assert sessions == [f"ok@{ALLOWED_DOMAIN}"]


@settings(max_examples=60, deadline=None)
@given(failure=st.sampled_from(FAILURES), local=_local, wildcard=st.booleans())
def test_auth_failure_never_creates_session(idp, failure, local, wildcard):
    _, scenario, fault = failure
    idp.fault, idp.scenario, idp.email = fault, scenario, f"{local}@{ALLOWED_DOMAIN}"
    # "*" would accept the outside domain, so that case always uses a restrictive list.
    allowed = ["*"] if wildcard and scenario != "domain_outside" else [ALLOWED_DOMAIN]
    sessions = []
    with pytest.raises(AuthFailure) as exc:
        reference_callback(idp, scenario, allowed, sessions)
    assert sessions == []  # no session created
    assert exc.value.status == 400
    assert exc.value.detail == INVALID_CRED


LOGIN_MESSAGES = (
    "EMAIL_MISMATCH",
    "EMAIL_TAKEN",
    "INVALID_TOKEN",
    "INVALID_CRED",
    "INVALID_EMAIL_FORMAT",
    "INVALID_PASSWORD",
    "INVALID_TRUSTED_HEADER",
    "ACCESS_PROHIBITED",
)


def test_failure_messages_are_translated_to_pt_br():
    page = (WEB / "src/routes/auth/+page.svelte").read_text(encoding="utf-8")
    for message in [FALLBACK] + [_source_message(n) for n in LOGIN_MESSAGES]:
        assert PT_BR.get(message, "").strip(), message
        assert PT_BR[message] != message, message
        if message != FALLBACK:
            assert f"'{message}'" in page, f"login page does not translate: {message}"
