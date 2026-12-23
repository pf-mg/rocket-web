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
    )
    app.include_router(auths.router, prefix="/api/v1/auths")
    app.include_router(rocket_key.router, prefix="/api/v1/rocket")
    app.dependency_overrides[get_current_user] = lambda: auth_module.Users.get_user_by_id(
        current_user_id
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
