"""Property 4: the session created by the OAuth callback belongs to the e-mail
returned by the provider.

Feature: rocket-web, Property 4: for any valid e-mail returned by Mock_OIDC inside
the allowed domain, the created session belongs exactly to that e-mail.

**Validates: Requirements 5.5**

Environment limitation: the Open WebUI backend (authlib, fastapi, peewee/sqlalchemy,
...) is not installed here, so ``open_webui`` cannot be imported. To stay faithful, the
test extracts the *real* ``OAuthManager.handle_callback`` source from
``backend/open_webui/utils/oauth.py`` with ``ast`` and executes it unchanged,
against:
  * a real Mock_OIDC server over HTTP (authorize -> code -> token exchange, with the
    id_token RS256 signature, issuer and audience verified by the stub client);
  * in-memory stand-ins for ``Users``/``Auths``, ``create_token``, HTTPException,
    RedirectResponse and the config object.
Not covered: authlib's own token validation, the real DB layer and FastAPI wiring.
"""
import ast
import asyncio
import base64
import contextlib
import http.client
import json
import sys
import types
import uuid
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

import pytest
from hypothesis import HealthCheck, given, settings, strategies as st

WEB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WEB / "tests"))
from fixtures.mock_oidc import (  # noqa: E402
    ALLOWED_DOMAIN,
    DEFAULT_CLIENT_ID,
    DEFAULT_CLIENT_SECRET,
    MockOIDC,
    verify_rs256,
)

OAUTH_PY = WEB / "backend" / "open_webui" / "utils" / "oauth.py"
REDIRECT_URI = "http://127.0.0.1:8080/oauth/oidc/callback"


class FakeHTTPException(Exception):
    def __init__(self, status_code, detail=None):
        self.status_code, self.detail = status_code, detail


class FakeRedirect:
    def __init__(self, url, headers=None):
        self.url, self.headers = url, headers


class FakeResponse:
    def __init__(self):
        self.cookies = {}
        self.headers = {}

    def set_cookie(self, key, value, **kw):
        self.cookies[key] = value


class FakeUser:
    def __init__(self, email, name, role, oauth_sub):
        self.id = str(uuid.uuid4())
        self.email, self.name, self.role, self.oauth_sub = email, name, role, oauth_sub

    def model_dump_json(self, **kw):
        return json.dumps({"id": self.id})


class FakeUsers:
    def __init__(self):
        self.by_id = {}

    def get_user_by_oauth_sub(self, sub):
        return next((u for u in self.by_id.values() if u.oauth_sub == sub), None)

    def get_user_by_email(self, email):
        return next((u for u in self.by_id.values() if u.email == email), None)

    def get_num_users(self):
        return len(self.by_id)

    def update_user_role_by_id(self, uid, role):
        self.by_id[uid].role = role

    def update_user_oauth_sub_by_id(self, uid, sub):
        self.by_id[uid].oauth_sub = sub


class FakeAuths:
    def __init__(self, users):
        self.users = users

    def insert_new_auth(self, email, password, name, profile_image_url, role, oauth_sub):
        u = FakeUser(email, name, role, oauth_sub)
        self.users.by_id[u.id] = u
        return u


class OidcClient:
    """Stands in for authlib's client: performs the real code exchange with Mock_OIDC."""

    def __init__(self, mock: MockOIDC):
        self.mock = mock

    def _http(self, method, url, body=None, headers=None):
        u = urlparse(url)
        c = http.client.HTTPConnection(u.hostname, u.port, timeout=10)
        c.request(method, u.path + (f"?{u.query}" if u.query else ""), body, headers or {})
        r = c.getresponse()
        data = r.read()
        c.close()
        return r.status, dict(r.getheaders()), data

    async def authorize_access_token(self, request):
        m = self.mock
        q = urlencode({"client_id": m.client_id, "redirect_uri": REDIRECT_URI,
                       "state": "s", "response_type": "code", "scope": "openid email profile"})
        status, hdrs, _ = self._http("GET", f"{m.issuer}/authorize?{q}")
        assert status == 302
        code = parse_qs(urlparse(hdrs["Location"]).query)["code"][0]
        body = urlencode({"grant_type": "authorization_code", "code": code,
                          "client_id": m.client_id, "client_secret": m.client_secret,
                          "redirect_uri": REDIRECT_URI})
        status, _, data = self._http("POST", f"{m.issuer}/token", body,
                                     {"Content-Type": "application/x-www-form-urlencoded"})
        if status != 200:
            raise ValueError("token exchange failed")
        tok = json.loads(data)
        jwks = json.loads(self._http("GET", f"{m.issuer}/jwks")[2])
        if not verify_rs256(tok["id_token"], jwks["keys"][0]):
            raise ValueError("bad id_token signature")
        payload = tok["id_token"].split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        assert claims["iss"] == m.issuer and claims["aud"] == m.client_id
        tok["userinfo"] = claims
        return tok


def _load_real_handle_callback():
    tree = ast.parse(OAUTH_PY.read_text(encoding="utf-8"))
    for cls in (n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "OAuthManager"):
        for fn in cls.body:
            if isinstance(fn, ast.AsyncFunctionDef) and fn.name == "handle_callback":
                mod = ast.Module(body=[fn], type_ignores=[])
                ast.fix_missing_locations(mod)
                return compile(mod, str(OAUTH_PY), "exec")
    raise AssertionError("OAuthManager.handle_callback not found")


_CODE = _load_real_handle_callback()


def _run_callback(mock: MockOIDC, allowed_domains):
    users = FakeUsers()
    cfg = types.SimpleNamespace(
        OAUTH_EMAIL_CLAIM="email", OAUTH_ALLOWED_DOMAINS=allowed_domains,
        OAUTH_MERGE_ACCOUNTS_BY_EMAIL=False, ENABLE_OAUTH_SIGNUP=True,
        OAUTH_PICTURE_CLAIM="", OAUTH_USERNAME_CLAIM="name", WEBHOOK_URL="",
        JWT_EXPIRES_IN="-1", ENABLE_OAUTH_GROUP_MANAGEMENT=False,
    )
    ns = {
        "OAUTH_PROVIDERS": {"oidc": {"redirect_uri": REDIRECT_URI}},
        "HTTPException": FakeHTTPException,
        "ERROR_MESSAGES": types.SimpleNamespace(
            INVALID_CRED="invalid", EMAIL_TAKEN="taken", ACCESS_PROHIBITED="prohibited"),
        "status": types.SimpleNamespace(HTTP_403_FORBIDDEN=403),
        "log": types.SimpleNamespace(warning=lambda *a, **k: None, error=lambda *a, **k: None),
        "auth_manager_config": cfg,
        "Users": users, "Auths": FakeAuths(users),
        "uuid": uuid, "get_password_hash": lambda p: "hash",
        "create_token": lambda data, expires_delta=None: f"jwt:{data['id']}",
        "parse_duration": lambda s: None,
        "WEBUI_AUTH_COOKIE_SAME_SITE": "lax", "WEBUI_AUTH_COOKIE_SECURE": False,
        "ENABLE_OAUTH_SIGNUP": types.SimpleNamespace(value=True),
        "RedirectResponse": FakeRedirect,
        "first_user_lock": contextlib.nullcontext,
    }
    exec(_CODE, ns)
    self_stub = types.SimpleNamespace(
        get_client=lambda provider: OidcClient(mock),
        get_user_role=lambda user, data: "pending",
        update_user_groups=lambda **k: None,
    )
    request = types.SimpleNamespace(base_url="http://127.0.0.1:8080/", app=None)
    response = FakeResponse()
    result = asyncio.run(ns["handle_callback"](self_stub, request, "oidc", response))
    return users, response, result


@pytest.fixture(scope="module")
def mock_oidc():
    with MockOIDC(scenario="success") as m:
        yield m


# Valid e-mails inside the allowed domain; mixed case checks the lower-casing rule.
_local = st.text(alphabet="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-",
                 min_size=1, max_size=20).filter(lambda s: s[0].isalnum() and s[-1].isalnum())
emails = _local.map(lambda l: f"{l}@{ALLOWED_DOMAIN}")


@settings(max_examples=40, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(email=emails)
def test_session_belongs_to_returned_email(mock_oidc, email):
    mock_oidc.email = email
    users, response, result = _run_callback(mock_oidc, [ALLOWED_DOMAIN])

    # Exactly one user exists, with exactly the provider's e-mail (normalized to lower case).
    assert len(users.by_id) == 1
    (user,) = users.by_id.values()
    assert user.email == email.lower()

    # The session token (cookie and redirect fragment) identifies that user, nobody else.
    token = response.cookies["token"]
    assert token == f"jwt:{user.id}"
    assert result.url.endswith(f"auth#token={token}")
    assert users.by_id[token.split(":", 1)[1]].email == email.lower()


def test_wildcard_domain_also_binds_session_to_email(mock_oidc):
    mock_oidc.email = f"someone@{ALLOWED_DOMAIN}"
    users, response, _ = _run_callback(mock_oidc, ["*"])
    (user,) = users.by_id.values()
    assert response.cookies["token"] == f"jwt:{user.id}"
    assert user.email == f"someone@{ALLOWED_DOMAIN}"
