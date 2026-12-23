"""Deleting or replacing a key invalidates the old key

After a key is deleted or replaced by a new one, GET /key-status with the old
key returns 401 and the error carries no user data; the replacement key (if
any) still resolves to its owner.

LIMITATION: fastapi, pydantic, SQLAlchemy and the rest of the ``open_webui``
package are not installed here, so the modules cannot be imported. Instead:
  * ``create_api_key``, ``get_http_authorization_cred`` and
    ``get_current_user_by_api_key`` are extracted by ``ast`` from the real
    backend/open_webui/utils/auth.py and executed unchanged;
  * the real ``rocket_key.py`` source is executed unchanged;
  * only their dependencies are stand-ins: fastapi, HTTPAuthorizationCredentials,
    ERROR_MESSAGES and the ``Users`` table (in-memory dict key -> user, one key
    per user). The delete/replace operations of the auths router and the
    Users model are NOT executed; they are modelled as "remove the key" and
    "remove the old key and store create_api_key() for the user". So this test
    proves the endpoint rejects keys that are absent from the store, not that
    the real DB operations actually remove them.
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

import pytest
from hypothesis import given, settings, strategies as st

BACKEND = Path(__file__).resolve().parents[2] / "backend" / "open_webui"
AUTH_SRC = BACKEND / "utils" / "auth.py"
KEY_SRC = BACKEND / "routers" / "rocket_key.py"
WANTED = {"find_user_by_api_key", "record_api_key_use", "hash_api_key", "is_api_key_expired", "create_api_key", "get_http_authorization_cred", "get_current_user_by_api_key", "extract_header_credential"}


class HTTPException(Exception):
    def __init__(self, status_code, detail=None):
        self.status_code, self.detail = status_code, detail


class HTTPAuthorizationCredentials:
    def __init__(self, scheme, credentials):
        self.scheme, self.credentials = scheme, credentials


class FakeUsers:
    """Stand-in for the Users table: api_key -> user, one key per user."""

    def __init__(self):
        self.by_key = {}

    def set_key(self, user, key):
        self.delete_key(user)
        self.by_key[key] = user

    def delete_key(self, user):
        self.by_key = {k: u for k, u in self.by_key.items() if u.id != user.id}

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
    return env["create_api_key"], ns["get_key_status"], users


create_api_key, get_key_status, USERS = _load()


def _request(key):
    return SimpleNamespace(
        headers={"Authorization": f"Bearer {key}"},
        cookies={},
        app=SimpleNamespace(state=SimpleNamespace(config=SimpleNamespace(ENABLE_API_KEY=True))),
    )


def _status(key):
    return asyncio.run(get_key_status(_request(key)))


def _assert_rejected_without_data(key, users):
    with pytest.raises(HTTPException) as exc:
        _status(key)
    assert exc.value.status_code == 401
    blob = f"{exc.value.detail!r} {exc.value.args!r}"
    for u in users:
        for field in (u.id, u.name, u.email):
            assert field not in blob


emails = st.builds(
    lambda local, n: f"{local}{n}@example.com",
    st.from_regex(r"[a-z]{1,8}", fullmatch=True), st.integers(0, 10**6),
)
user_lists = st.lists(emails, min_size=1, max_size=5, unique=True)


def _make_users(addresses):
    USERS.by_key.clear()
    users = [
        SimpleNamespace(id=f"u{i}", name=f"User {i}", email=e, role="user")
        for i, e in enumerate(addresses)
    ]
    keys = {}
    for u in users:
        keys[u.id] = create_api_key()
        USERS.set_key(u, keys[u.id])
    return users, keys


@settings(max_examples=100, deadline=None)
@given(user_lists, st.data())
def test_deleted_key_is_rejected(addresses, data):
    users, keys = _make_users(addresses)
    victim = data.draw(st.sampled_from(users))
    old = keys[victim.id]
    assert _status(old)["email"] == victim.email  # valid before deletion

    USERS.delete_key(victim)

    _assert_rejected_without_data(old, users)
    for u in users:  # other users are unaffected
        if u.id != victim.id:
            assert _status(keys[u.id])["email"] == u.email


@settings(max_examples=100, deadline=None)
@given(user_lists, st.data())
def test_replaced_key_is_rejected_and_new_key_works(addresses, data):
    users, keys = _make_users(addresses)
    owner = data.draw(st.sampled_from(users))
    old = keys[owner.id]
    assert _status(old)["email"] == owner.email

    new = create_api_key()
    USERS.set_key(owner, new)

    _assert_rejected_without_data(old, users)
    assert _status(new)["email"] == owner.email
    assert _status(new)["id"] == owner.id
