"""Feature: quota-identity-hardening, Property 15: Key rotation and deletion
preserve exactly one valid key per user.

Runs the real `UsersTable` methods against an in-memory SQLite database.
"""

import uuid

import pytest
from hypothesis import HealthCheck, given, settings, strategies as st
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from open_webui.models import users as users_module
from open_webui.models.users import User, UsersTable
from open_webui.utils.auth import hash_api_key

OPERATIONS = st.lists(
    st.tuples(
        st.sampled_from(["generate", "delete"]),
        st.integers(min_value=1, max_value=2_000_000_000),
    ),
    min_size=1,
    max_size=15,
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
    return UsersTable()


def _new_user(table: UsersTable, id_: str):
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


# The test empties the user table at the start of every example, so the shared
# function-scoped fixture is safe here.
@settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(operations=OPERATIONS)
def test_property_15_rotation_and_deletion_keep_one_valid_key(
    users_table, operations
):
    """**Validates: Requirements 7.4, 8.1, 8.2, 8.3, 8.8**"""
    with users_module.get_db() as db:
        db.query(User).delete()
        db.commit()
    user_id = str(uuid.uuid4())
    _new_user(users_table, user_id)

    issued = []  # every key ever generated for this user
    current = None
    for action, at in operations:
        if action == "generate":
            key = f"sk-{uuid.uuid4().hex}"
            assert users_table.set_api_key(user_id, key, None, created_at=at)
            issued.append(key)
            current = key
        else:
            assert users_table.clear_api_key(user_id)
            current = None

        matching = [
            k
            for k in issued
            if users_table.get_user_by_api_key_hash(hash_api_key(k)) is not None
        ]
        assert matching == ([current] if current else [])
        info = users_table.get_api_key_info(user_id)
        if current:
            assert info["created_at"] == at
        else:
            assert info is None


def test_user_model_never_carries_key_or_hash(users_table):
    """**Validates: Requirements 7.6**"""
    user_id = str(uuid.uuid4())
    _new_user(users_table, user_id)
    users_table.set_api_key(user_id, "sk-secret-value")
    dumped = users_table.get_user_by_id(user_id).model_dump()
    assert not any(k.startswith("api_key") for k in dumped)
    assert "sk-secret-value" not in str(dumped)
