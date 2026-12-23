"""Every input that is not a valid key is rejected without data

GET /api/v1/rocket/key-status answers 401 with a body that carries no user data
for: missing or empty Authorization header, wrong scheme, a token that does not
start with ``sk-``, random strings, unknown ``sk-`` keys, a valid key owned by a
``pending`` user, a valid key while ENABLE_API_KEY is off, and a valid key sent
only in a cookie.

LIMITATION: fastapi, pydantic, SQLAlchemy and the rest of the ``open_webui``
package are not installed here, so the modules cannot be imported. Instead:
  * ``get_http_authorization_cred`` and ``get_current_user_by_api_key`` are
    extracted by ``ast`` from the real backend/open_webui/utils/auth.py and
    executed unchanged;
  * the real ``rocket_key.py`` source is executed unchanged;
  * only their dependencies are stand-ins: fastapi (APIRouter, HTTPException,
    Request, status), HTTPAuthorizationCredentials, ERROR_MESSAGES and the
    ``Users`` table (in-memory dict key -> user).
Not covered: the FastAPI routing/serialisation layer (the HTTPException is
inspected directly, not the rendered HTTP response) and the real database.
"""
import ast
import hashlib
import asyncio
import sys
import time
import types
import uuid
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from hypothesis import given, settings, strategies as st

BACKEND = Path(__file__).resolve().parents[2] / "backend" / "open_webui"
AUTH_SRC = BACKEND / "utils" / "auth.py"
KEY_SRC = BACKEND / "routers" / "rocket_key.py"
WANTED = {"find_user_by_api_key", "record_api_key_use", "hash_api_key", "is_api_key_expired", "get_http_authorization_cred", "get_current_user_by_api_key", "extract_header_credential"}


class HTTPException(Exception):
    def __init__(self, status_code, detail=None):
        self.status_code, self.detail = status_code, detail


class HTTPAuthorizationCredentials:
    def __init__(self, scheme, credentials):
        self.scheme, self.credentials = scheme, credentials


class FakeUsers:
    def __init__(self):
        self.by_key = {}

    def get_user_by_api_key(self, key):
        return self.by_key.get(key)

    def get_user_by_api_key_hash_with_expiry(self, key_hash):
        for key, user in self.by_key.items():
            if hashlib.sha256(key.encode()).hexdigest() == key_hash:
                return user, None
        return None

    def touch_api_key_last_used(self, _id, _now=None):
        return True

    def get_api_key_info(self, _id):
        return {"created_at": 0, "expires_at": None, "last_used_at": 0}

    def update_user_last_active_by_id(self, _id):
        pass


def _load():
    tree = ast.parse(AUTH_SRC.read_text(encoding="utf-8"))
    fns = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in WANTED]
    assert {f.name for f in fns} == WANTED
    users = FakeUsers()
    status = SimpleNamespace(HTTP_401_UNAUTHORIZED=401, HTTP_403_FORBIDDEN=403)
    env = {
        "uuid": uuid, "time": time, "hashlib": hashlib, "Optional": Optional, "Request": object, "HTTPException": HTTPException,
        "HTTPAuthorizationCredentials": HTTPAuthorizationCredentials,
        "status": status, "Users": users,
        "ERROR_MESSAGES": SimpleNamespace(INVALID_TOKEN="invalid token"),
    }
    exec(compile(ast.Module(fns, []), str(AUTH_SRC), "exec"), env)

    auth_mod = types.ModuleType("open_webui.utils.auth")
    for name in WANTED:
        setattr(auth_mod, name, env[name])
    users_mod = types.ModuleType("open_webui.models.users")
    users_mod.Users = users
    fastapi = types.ModuleType("fastapi")
    fastapi.APIRouter = lambda: SimpleNamespace(get=lambda *_a, **_k: (lambda f: f))
    fastapi.HTTPException, fastapi.Request, fastapi.status = HTTPException, object, status
    saved = {k: sys.modules.get(k) for k in ("fastapi", "open_webui", "open_webui.utils", "open_webui.utils.auth",
                                    "open_webui.models", "open_webui.models.users")}
    for k, m in (("fastapi", fastapi), ("open_webui", types.ModuleType("open_webui")),
                 ("open_webui.utils", types.ModuleType("open_webui.utils")),
                 ("open_webui.utils.auth", auth_mod),
                 ("open_webui.models", types.ModuleType("open_webui.models")),
                 ("open_webui.models.users", users_mod)):
        sys.modules[k] = m
    try:
        ns = {"__name__": "rocket_key"}
        exec(compile(KEY_SRC.read_text(encoding="utf-8"), str(KEY_SRC), "exec"), ns)
    finally:
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
    return ns["get_key_status"], users


get_key_status, USERS = _load()

GOOD_KEY = "sk-" + "ab" * 16
ACTIVE = SimpleNamespace(id="u-active", name="Zelda Quux", email="zelda.quux@example.com", role="user")
PENDING = SimpleNamespace(id="u-pending", name="Pat Pending", email="pat.pending@example.com", role="pending")
PENDING_KEY = "sk-" + "cd" * 16


def _request(headers=None, cookies=None, enabled=True):
    return SimpleNamespace(
        headers=headers or {},
        cookies=cookies or {},
        app=SimpleNamespace(state=SimpleNamespace(config=SimpleNamespace(ENABLE_API_KEY=enabled))),
    )


def _assert_rejected(request):
    USERS.by_key.clear()
    USERS.by_key.update({GOOD_KEY: ACTIVE, PENDING_KEY: PENDING})
    try:
        result = asyncio.run(get_key_status(request))
    except HTTPException as exc:
        assert exc.status_code == 401
        text = str(exc.detail)
        for u in (ACTIVE, PENDING):
            for value in (u.id, u.name, u.email):
                assert value not in text
        return
    raise AssertionError(f"expected 401, got body {result!r}")


# Any text, including spaces, empties and non-ASCII.
free_text = st.text(max_size=60)
unknown_keys = st.text(alphabet="0123456789abcdef", max_size=40).map(lambda s: "sk-" + s).filter(
    lambda k: k not in (GOOD_KEY, PENDING_KEY)
)
wrong_schemes = st.sampled_from(["Basic", "Token", "basic", "Digest", "sk", ""])
non_sk_tokens = free_text.filter(lambda s: not s.startswith("sk-"))


@settings(max_examples=100, deadline=None)
@given(st.one_of(st.none(), st.just(""), free_text))
def test_missing_or_random_header_gives_401(header):
    # A random header may by chance be exactly "Bearer <good key>"; that is a valid input.
    if header in (f"Bearer {GOOD_KEY}", f"bearer {GOOD_KEY}", f"BEARER {GOOD_KEY}"):
        return
    if header and header.split(" ")[:1] and header.lower().startswith("bearer ") and header[7:] in (GOOD_KEY, PENDING_KEY):
        return
    _assert_rejected(_request({"Authorization": header} if header is not None else {}))


@settings(max_examples=100, deadline=None)
@given(wrong_schemes, st.sampled_from([GOOD_KEY, PENDING_KEY]))
def test_wrong_scheme_with_valid_key_gives_401(scheme, key):
    _assert_rejected(_request({"Authorization": f"{scheme} {key}"}))


@settings(max_examples=100, deadline=None)
@given(non_sk_tokens)
def test_bearer_non_sk_token_gives_401(token):
    _assert_rejected(_request({"Authorization": f"Bearer {token}"}))


@settings(max_examples=100, deadline=None)
@given(unknown_keys)
def test_unknown_sk_key_gives_401(key):
    _assert_rejected(_request({"Authorization": f"Bearer {key}"}))


def test_pending_user_key_gives_401():
    _assert_rejected(_request({"Authorization": f"Bearer {PENDING_KEY}"}))


@settings(max_examples=50, deadline=None)
@given(st.sampled_from([GOOD_KEY, PENDING_KEY]), unknown_keys | st.just("anything"))
def test_enable_api_key_off_gives_401(key, other):
    _assert_rejected(_request({"Authorization": f"Bearer {key}"}, enabled=False))
    _assert_rejected(_request({"Authorization": f"Bearer {other}"}, enabled=False))


@settings(max_examples=50, deadline=None)
@given(st.sampled_from([GOOD_KEY, PENDING_KEY]))
def test_key_only_in_cookie_gives_401(key):
    _assert_rejected(_request(cookies={"token": key}))


def test_valid_key_control_is_accepted():
    """Control: the harness does accept the one valid input, so the 401s above are meaningful."""
    USERS.by_key.clear()
    USERS.by_key[GOOD_KEY] = ACTIVE
    body = asyncio.run(get_key_status(_request({"Authorization": f"Bearer {GOOD_KEY}"})))
    assert body["email"] == ACTIVE.email
