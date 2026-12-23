"""Tasks 11.7, 11.9: unit tests of the key routes and of /rocket/key-status.

The fork's Postgres route fixture does not start on this tree (the image has no
pgvector and `test/util/mock_user.py` imports a router that no longer exists),
so these tests mount the real routers on a small FastAPI app over an in-memory
SQLite database.
"""

import os
import re
import sys
import time
import types
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Importing the routers loads the app config, which rejects VECTOR_DB=pgvector
# without a Postgres primary database. These tests do not use a vector store.
os.environ.setdefault("VECTOR_DB", "qdrant")
# The retrieval connector builds a vector client at import time; no vector
# store is available here and none of the routes under test uses one.
sys.modules.setdefault(
    "open_webui.retrieval.vector.connector",
    types.SimpleNamespace(VECTOR_DB_CLIENT=None),
)

from open_webui.models import users as users_module  # noqa: E402
from open_webui.models.users import User, UsersTable
from open_webui.routers import auths, rocket_key
from open_webui.utils import auth as auth_module
from open_webui.utils.auth import get_current_user, hash_api_key

KEY_RE = re.compile(r"sk-[0-9a-f]{32}")


@pytest.fixture()
def db(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    User.__table__.create(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr(users_module, "get_db", session_factory)
    table = UsersTable()
    for module in (auths, auth_module, rocket_key):
        monkeypatch.setattr(module, "Users", table)
    return table


def _add_user(id_="u1", role="user"):
    with users_module.get_db() as db:
        db.add(
            User(
                id=id_,
                name="Name",
                email=f"{id_}@example.test",
                role=role,
                profile_image_url="/user.png",
                last_active_at=0,
                updated_at=0,
                created_at=0,
            )
        )
        db.commit()


def _row(id_="u1"):
    with users_module.get_db() as db:
        return db.query(User).filter_by(id=id_).one()


def _make_client(enable_api_key=True, current_user_id="u1"):
    app = FastAPI()
    app.state.config = SimpleNamespace(
        ENABLE_API_KEY=enable_api_key,
        ENABLE_API_KEY_ENDPOINT_RESTRICTIONS=False,
        API_KEY_ALLOWED_ENDPOINTS="",
        API_KEY_DEFAULT_EXPIRY_DAYS=0,
    )
    app.include_router(auths.router, prefix="/api/v1/auths")
    app.include_router(rocket_key.router, prefix="/api/v1/rocket")
    app.dependency_overrides[get_current_user] = (
        lambda: auth_module.Users.get_user_by_id(current_user_id)
    )
    return TestClient(app)


@pytest.fixture()
def client(db):
    _add_user()
    return _make_client()


# ---------------------------------------------------------------- Task 11.7


def test_post_returns_full_key_hint_and_metadata_once(client):
    before = int(time.time())
    res = client.post("/api/v1/auths/api_key")
    assert res.status_code == 200
    body = res.json()
    assert KEY_RE.fullmatch(body["api_key"])
    assert body["api_key_hint"] == f"sk-…{body['api_key'][-4:]}"
    assert before <= body["created_at"] <= int(time.time())
    assert body["expires_at"] is None
    assert body["last_used_at"] is None


def test_post_stores_only_the_hash(client):
    key = client.post("/api/v1/auths/api_key").json()["api_key"]
    row = _row()
    assert row.api_key_hash == hash_api_key(key)
    assert key not in {str(v) for v in vars(row).values()}


def test_get_returns_hint_and_metadata_without_the_key(client):
    created = client.post("/api/v1/auths/api_key").json()
    res = client.get("/api/v1/auths/api_key")
    assert res.status_code == 200
    body = res.json()
    assert set(body) == {"api_key_hint", "created_at", "expires_at", "last_used_at"}
    assert body["api_key_hint"] == created["api_key_hint"]
    assert body["created_at"] == created["created_at"]
    assert created["api_key"] not in res.text


def test_get_without_a_key_is_404(client):
    assert client.get("/api/v1/auths/api_key").status_code == 404


def test_regenerate_replaces_the_key(client):
    first = client.post("/api/v1/auths/api_key").json()["api_key"]
    second = client.post("/api/v1/auths/api_key").json()["api_key"]
    assert first != second
    assert _row().api_key_hash == hash_api_key(second)


def test_delete_clears_hash_hint_and_metadata(client):
    client.post("/api/v1/auths/api_key")
    res = client.delete("/api/v1/auths/api_key")
    assert res.status_code == 200 and res.json() is True
    row = _row()
    assert row.api_key_hash is None
    assert row.api_key_hint is None
    assert row.api_key_created_at is None
    assert row.api_key_expires_at is None
    assert row.api_key_last_used_at is None
    assert client.get("/api/v1/auths/api_key").status_code == 404


def test_post_is_forbidden_when_api_keys_are_disabled(db):
    _add_user()
    res = _make_client(enable_api_key=False).post("/api/v1/auths/api_key")
    assert res.status_code == 403
    assert _row().api_key_hash is None


# ---------------------------------------------------------------- Task 11.9

INVALID = {"detail": "invalid key"}


def _status(client, key, **kwargs):
    return client.get(
        "/api/v1/rocket/key-status",
        headers={"Authorization": f"Bearer {key}"},
        **kwargs,
    )


def test_key_status_returns_identity_and_key_object_in_unix_seconds(client):
    created = client.post("/api/v1/auths/api_key").json()
    res = _status(client, created["api_key"])
    assert res.status_code == 200
    body = res.json()
    assert set(body) == {"id", "name", "email", "role", "key"}
    assert body["id"] == "u1" and body["role"] == "user"
    assert set(body["key"]) == {"created_at", "expires_at", "last_used_at"}
    assert body["key"]["created_at"] == created["created_at"]
    assert body["key"]["expires_at"] is None
    assert isinstance(body["key"]["last_used_at"], int)


def test_key_status_reports_the_expiry(client):
    key = client.post("/api/v1/auths/api_key").json()["api_key"]
    future = int(time.time()) + 3600
    with users_module.get_db() as db:
        db.query(User).filter_by(id="u1").update({"api_key_expires_at": future})
        db.commit()
    assert _status(client, key).json()["key"]["expires_at"] == future


def test_key_status_rejects_an_expired_key_with_the_generic_body(client):
    key = client.post("/api/v1/auths/api_key").json()["api_key"]
    with users_module.get_db() as db:
        db.query(User).filter_by(id="u1").update(
            {"api_key_expires_at": int(time.time()) - 1}
        )
        db.commit()
    res = _status(client, key)
    assert res.status_code == 401
    assert res.json() == INVALID


def test_key_status_401_is_the_same_for_every_failure(db):
    _add_user("ok")
    _add_user("pending", role="pending")
    ok = _make_client(current_user_id="ok")
    pending = _make_client(current_user_id="pending")
    key_ok = ok.post("/api/v1/auths/api_key").json()["api_key"]
    key_pending = pending.post("/api/v1/auths/api_key").json()["api_key"]
    replaced = ok.post("/api/v1/auths/api_key").json()["api_key"]
    deleted = pending.post("/api/v1/auths/api_key").json()["api_key"]
    pending.delete("/api/v1/auths/api_key")

    cases = {
        "unknown": _status(ok, "sk-" + "0" * 32),
        "replaced": _status(ok, key_ok),
        "deleted": _status(ok, deleted),
        "replaced and deleted": _status(ok, key_pending),
        "not a key": _status(ok, "token"),
        "missing": ok.get("/api/v1/rocket/key-status"),
    }
    # `key_pending` was replaced too; re-issue one that is current.
    current_pending = pending.post("/api/v1/auths/api_key").json()["api_key"]
    cases["pending user (current key)"] = _status(ok, current_pending)
    ok.app.state.config.ENABLE_API_KEY = False
    cases["api keys disabled"] = _status(ok, replaced)

    for name, res in cases.items():
        assert res.status_code == 401, name
        assert res.json() == INVALID, name


def test_key_status_refused_for_pending_user_does_not_count_as_use(db):
    _add_user("pending", role="pending")
    pending = _make_client(current_user_id="pending")
    key = pending.post("/api/v1/auths/api_key").json()["api_key"]

    res = _status(pending, key)

    assert res.status_code == 401
    assert res.json() == INVALID
    row = _row("pending")
    assert row.api_key_last_used_at is None
    assert row.last_active_at == 0


def _verified_route_client():
    """App whose route goes through the real get_current_user/get_verified_user."""
    from fastapi import Depends

    app = FastAPI()
    app.state.config = SimpleNamespace(
        ENABLE_API_KEY=True,
        ENABLE_API_KEY_ENDPOINT_RESTRICTIONS=False,
        API_KEY_ALLOWED_ENDPOINTS="",
    )

    @app.get("/verified")
    def verified(user=Depends(auth_module.get_verified_user)):
        return {"id": user.id}

    return TestClient(app)


@pytest.mark.parametrize("role,expected", [("pending", 401), ("user", 200)])
def test_verified_route_records_key_use_only_after_the_role_check(db, role, expected):
    _add_user("u1", role=role)
    key = _make_client().post("/api/v1/auths/api_key").json()["api_key"]

    res = _verified_route_client().get(
        "/verified", headers={"Authorization": f"Bearer {key}"}
    )

    assert res.status_code == expected
    row = _row("u1")
    if role == "pending":
        assert row.api_key_last_used_at is None
        assert row.last_active_at == 0
    else:
        assert isinstance(row.api_key_last_used_at, int)
        assert row.last_active_at > 0


# ---------------------------------------------------------------- Task 11.10


def _client_with_days(days, admin=False):
    c = _make_client()
    c.app.state.config.API_KEY_DEFAULT_EXPIRY_DAYS = days
    if admin:
        c.app.dependency_overrides[auth_module.get_admin_user] = (
            lambda: auth_module.Users.get_user_by_id("u1")
        )
        c.app.state.config.__dict__.update(
            SHOW_ADMIN_DETAILS=False,
            WEBUI_URL="http://x",
            ENABLE_SIGNUP=False,
            DEFAULT_USER_ROLE="user",
            JWT_EXPIRES_IN="-1",
            ENABLE_COMMUNITY_SHARING=False,
            ENABLE_MESSAGE_RATING=False,
            ENABLE_USER_WEBHOOKS=False,
        )
    return c


def test_generate_applies_the_default_expiry_days(db):
    _add_user()
    body = _client_with_days(30).post("/api/v1/auths/api_key").json()
    assert body["expires_at"] == body["created_at"] + 30 * 86400
    assert _row().api_key_expires_at == body["expires_at"]


def test_generate_without_default_expiry_leaves_the_expiry_empty(db):
    _add_user()
    body = _client_with_days(0).post("/api/v1/auths/api_key").json()
    assert body["expires_at"] is None


def _admin_form(**extra):
    return {
        "SHOW_ADMIN_DETAILS": False,
        "WEBUI_URL": "http://x",
        "ENABLE_SIGNUP": False,
        "ENABLE_API_KEY": True,
        "ENABLE_API_KEY_ENDPOINT_RESTRICTIONS": False,
        "API_KEY_ALLOWED_ENDPOINTS": "",
        "DEFAULT_USER_ROLE": "user",
        "JWT_EXPIRES_IN": "-1",
        "ENABLE_COMMUNITY_SHARING": False,
        "ENABLE_MESSAGE_RATING": False,
        "ENABLE_USER_WEBHOOKS": False,
        **extra,
    }


@pytest.mark.parametrize("days", [0, 1, 3650])
def test_admin_config_accepts_days_from_0_to_3650(db, days):
    _add_user(role="admin")
    c = _client_with_days(7, admin=True)
    res = c.post(
        "/api/v1/auths/admin/config", json=_admin_form(API_KEY_DEFAULT_EXPIRY_DAYS=days)
    )
    assert res.status_code == 200
    assert res.json()["API_KEY_DEFAULT_EXPIRY_DAYS"] == days
    assert (
        c.get("/api/v1/auths/admin/config").json()["API_KEY_DEFAULT_EXPIRY_DAYS"]
        == days
    )


@pytest.mark.parametrize("days", [-1, 3651])
def test_admin_config_rejects_days_out_of_range(db, days):
    _add_user(role="admin")
    c = _client_with_days(7, admin=True)
    res = c.post(
        "/api/v1/auths/admin/config", json=_admin_form(API_KEY_DEFAULT_EXPIRY_DAYS=days)
    )
    assert res.status_code == 422
    assert c.app.state.config.API_KEY_DEFAULT_EXPIRY_DAYS == 7


def test_admin_config_without_the_field_keeps_the_value(db):
    _add_user(role="admin")
    c = _client_with_days(7, admin=True)
    assert c.post("/api/v1/auths/admin/config", json=_admin_form()).status_code == 200
    assert c.app.state.config.API_KEY_DEFAULT_EXPIRY_DAYS == 7


@pytest.mark.parametrize(
    "raw,expected",
    [("45", 45), ("0", 0), ("3650", 3650), ("3651", 0), ("-1", 0), ("abc", 0)],
)
def test_default_days_from_env(monkeypatch, raw, expected):
    from open_webui import config

    monkeypatch.setenv("API_KEY_DEFAULT_EXPIRY_DAYS", raw)
    assert config._api_key_default_expiry_days_from_env() == expected
