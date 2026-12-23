"""Task 11.5: `get_current_user_by_api_key` hashes, checks expiry and writes
`api_key_last_used_at` at most once per 60 seconds.

Runs the real `UsersTable` against an in-memory SQLite database.
"""

import logging

import pytest
from fastapi import HTTPException
from hypothesis import HealthCheck, given, settings, strategies as st
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from open_webui.models import users as users_module
from open_webui.models.users import User, UsersTable
from open_webui.utils import auth as auth_module
from open_webui.utils.auth import (
    create_api_key,
    get_current_user_by_api_key,
    should_write_last_used,
)


@pytest.fixture()
def users_table(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    User.__table__.create(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr(users_module, "get_db", session_factory)
    monkeypatch.setattr(auth_module, "Users", UsersTable())
    return auth_module.Users


def _new_user(table: UsersTable, id_: str = "u1"):
    with users_module.get_db() as db:
        db.add(
            User(
                id=id_,
                name="n",
                email=f"{id_}@example.test",
                role="user",
                profile_image_url="/user.png",
                last_active_at=0,
                updated_at=0,
                created_at=0,
            )
        )
        db.commit()


def _last_used(id_: str = "u1"):
    with users_module.get_db() as db:
        return db.query(User).filter_by(id=id_).one().api_key_last_used_at


def test_valid_key_authenticates_and_sets_last_used(users_table):
    _new_user(users_table)
    key = create_api_key()
    users_table.set_api_key("u1", key, expires_at=None)
    assert _last_used() is None
    user = get_current_user_by_api_key(key)
    assert user.id == "u1"
    assert _last_used() is not None


def test_expired_key_is_rejected_and_does_not_touch_last_used(
    users_table, monkeypatch
):
    _new_user(users_table)
    key = create_api_key()
    users_table.set_api_key("u1", key, expires_at=1000)
    monkeypatch.setattr(auth_module.time, "time", lambda: 1001)
    with pytest.raises(HTTPException) as exc:
        get_current_user_by_api_key(key)
    assert exc.value.status_code == 401
    assert _last_used() is None


def test_key_is_valid_at_the_expiry_second(users_table, monkeypatch):
    _new_user(users_table)
    key = create_api_key()
    users_table.set_api_key("u1", key, expires_at=1000)
    monkeypatch.setattr(auth_module.time, "time", lambda: 1000)
    assert get_current_user_by_api_key(key).id == "u1"


def test_unknown_key_is_rejected(users_table):
    _new_user(users_table)
    with pytest.raises(HTTPException) as exc:
        get_current_user_by_api_key(create_api_key())
    assert exc.value.status_code == 401


def test_last_used_is_written_once_per_60_seconds(users_table):
    _new_user(users_table)
    users_table.set_api_key("u1", create_api_key(), expires_at=None)
    assert users_table.touch_api_key_last_used("u1", 10_000) is True
    assert users_table.touch_api_key_last_used("u1", 10_059) is False
    assert _last_used() == 10_000
    assert users_table.touch_api_key_last_used("u1", 10_060) is True
    assert _last_used() == 10_060


def test_authentication_logs_neither_key_nor_hash(users_table, caplog):
    _new_user(users_table)
    key = create_api_key()
    users_table.set_api_key("u1", key, expires_at=1)
    with caplog.at_level(logging.DEBUG):
        with pytest.raises(HTTPException):
            get_current_user_by_api_key(key)
        with pytest.raises(HTTPException):
            get_current_user_by_api_key(create_api_key())  # unknown
    text = caplog.text
    assert key not in text
    assert auth_module.hash_api_key(key) not in text


# Feature: quota-identity-hardening, Property 17 (task 11.5): last-used writes
# are throttled to one per 60 seconds per user.
# **Validates: Requirements 8.6**
@settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(
    deltas=st.lists(st.integers(min_value=0, max_value=200), min_size=1, max_size=20)
)
def test_last_used_throttle_matches_pure_decision(users_table, deltas):
    with users_module.get_db() as db:
        db.query(User).delete()
        db.commit()
    _new_user(users_table)
    users_table.set_api_key("u1", create_api_key(), expires_at=None)
    now = 1_000_000
    last_written = None
    for delta in deltas:
        now += delta
        expected = should_write_last_used(last_written, now)
        assert users_table.touch_api_key_last_used("u1", now) is expected
        if expected:
            last_written = now
        assert _last_used() == last_written
