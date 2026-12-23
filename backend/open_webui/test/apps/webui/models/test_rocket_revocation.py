"""Revocation_Signal sender (quota-identity-hardening, Requirement 9.1, 9.2, 9.5)."""

import logging

import pytest
import requests
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from open_webui.models import users as users_module
from open_webui.models.users import User, UsersTable
from open_webui.utils import auth as auth_module
from open_webui.utils import rocket_revocation as rev

USER_ID = "3f2b8c1e-5a4d-4e7b-9c10-2d6f8a1b7e55"
SERVICE_KEY = "svc-secret-value"


@pytest.fixture()
def sent(monkeypatch):
    calls = []
    monkeypatch.setattr(rev, "send_revocation", lambda user_id: calls.append(user_id))
    monkeypatch.setattr(users_module, "send_revocation", lambda user_id: calls.append(user_id))
    rev._expiry_sent.clear()
    return calls


@pytest.fixture()
def users_table(monkeypatch):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    User.__table__.create(engine)
    monkeypatch.setattr(
        users_module, "get_db", sessionmaker(bind=engine, expire_on_commit=False)
    )
    with users_module.get_db() as db:
        db.add(
            User(
                id=USER_ID,
                name="n",
                email="u@example.test",
                role="user",
                profile_image_url="/user.png",
                last_active_at=0,
                updated_at=0,
                created_at=0,
            )
        )
        db.commit()
    return UsersTable()


def test_revocation_url_from_base_url():
    assert rev.revocation_url("https://gw.example.test:4000/v1") == (
        "https://gw.example.test:4000/v1/pleiades/key-revocations"
    )
    assert rev.revocation_url("https://gw.example.test:4000/") == (
        "https://gw.example.test:4000/v1/pleiades/key-revocations"
    )


def test_generate_regenerate_delete_each_send_one_revocation(users_table, sent):
    assert users_table.set_api_key(USER_ID, "sk-" + "a" * 32)
    assert sent == [USER_ID]
    assert users_table.set_api_key(USER_ID, "sk-" + "b" * 32)
    assert sent == [USER_ID, USER_ID]
    assert users_table.clear_api_key(USER_ID)
    assert sent == [USER_ID] * 3


def test_pending_and_removal_send_revocation(users_table, sent):
    users_table.update_user_role_by_id(USER_ID, "user")
    assert sent == []
    users_table.update_user_role_by_id(USER_ID, "pending")
    assert sent == [USER_ID]
    users_table.delete_user_by_id(USER_ID)
    assert sent == [USER_ID, USER_ID]


def test_expired_key_sends_one_revocation_per_interval(users_table, sent):
    key = "sk-" + "c" * 32
    users_table.set_api_key(USER_ID, key, expires_at=1)
    sent.clear()
    for _ in range(3):
        with pytest.raises(Exception):
            auth_module.find_user_by_api_key(key)
    assert sent == [USER_ID]


def test_delivery_posts_user_id_with_service_key(monkeypatch):
    captured = {}

    class Response:
        status_code = 204

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return Response()

    monkeypatch.setattr(rev, "_gateway_settings", lambda: ("https://gw.example.test:4000/v1", SERVICE_KEY))
    monkeypatch.setattr(requests, "post", fake_post)
    assert rev._deliver(USER_ID) is True
    assert captured["url"] == "https://gw.example.test:4000/v1/pleiades/key-revocations"
    assert captured["json"] == {"user_id": USER_ID}
    assert captured["headers"] == {"Authorization": f"Bearer {SERVICE_KEY}"}
    assert captured["timeout"] <= 5


def test_delivery_failure_is_logged_without_key_and_does_not_raise(monkeypatch, caplog, users_table):
    def boom(url, **kwargs):
        raise requests.ConnectionError(f"cannot reach {url} with {SERVICE_KEY}")

    monkeypatch.setattr(rev, "_gateway_settings", lambda: ("https://gw.example.test:4000/v1", SERVICE_KEY))
    monkeypatch.setattr(requests, "post", boom)
    with caplog.at_level(logging.WARNING, logger=rev.__name__):
        assert rev._deliver(USER_ID) is False
    assert USER_ID in caplog.text
    assert SERVICE_KEY not in caplog.text
    # The key operation itself still completes when delivery fails.
    key = "sk-" + "d" * 32
    monkeypatch.setattr(users_module, "send_revocation", rev.send_revocation)
    assert users_table.set_api_key(USER_ID, key)


def test_clear_text_to_remote_gateway_is_refused(monkeypatch):
    called = []
    monkeypatch.setattr(rev, "_gateway_settings", lambda: ("http://gw.example.test:4000/v1", SERVICE_KEY))
    monkeypatch.setattr(requests, "post", lambda *a, **k: called.append(1))
    assert rev._deliver(USER_ID) is False
    assert called == []
