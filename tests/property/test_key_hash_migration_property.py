"""Feature: quota-identity-hardening, Property 19: Rocket Web key migration
preserves authentication behavior.

**Validates: Requirements 10.1, 10.2**

For any set of existing plaintext keys, after migration ``a1c4e7d90b21`` each key
finds the same user it found before, through an exact match on its SHA-256 hash.
A string that was not a key, or only a prefix of one, finds nobody. The
migration runs in-process on a throwaway SQLite database with a legacy `user`
table (the shape before the migration).
"""
import hashlib
import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from hypothesis import given, settings
from hypothesis import strategies as st

MIGRATION = (
    Path(__file__).resolve().parents[2]
    / "backend/open_webui/migrations/versions/a1c4e7d90b21_hash_user_api_key.py"
)
spec = importlib.util.spec_from_file_location("key_hash_migration", MIGRATION)
migration = importlib.util.module_from_spec(spec)
spec.loader.exec_module(migration)

keys = st.text(
    alphabet=st.characters(min_codepoint=33, max_codepoint=0x2FF), min_size=4, max_size=40
)


def _legacy_engine(users):
    engine = sa.create_engine("sqlite://")
    with engine.begin() as conn:
        conn.execute(
            sa.text(
                'CREATE TABLE "user" (id VARCHAR PRIMARY KEY, email VARCHAR, '
                "api_key VARCHAR UNIQUE)"
            )
        )
        for user_id, key in users.items():
            conn.execute(
                sa.text('INSERT INTO "user" (id, email, api_key) VALUES (:i, :e, :k)'),
                {"i": user_id, "e": f"{user_id}@example.test", "k": key},
            )
    return engine


def _find(conn, key):
    row = conn.execute(
        sa.text('SELECT id FROM "user" WHERE api_key_hash = :h'),
        {"h": hashlib.sha256(key.encode()).hexdigest()},
    ).fetchone()
    return row[0] if row else None


@settings(max_examples=100, deadline=None)
@given(
    keys_by_user=st.dictionaries(
        st.uuids().map(str), st.one_of(st.none(), keys), min_size=1, max_size=8
    ),
    stranger=keys,
)
def test_property_19_migration_preserves_authentication(keys_by_user, stranger):
    # Two users cannot share a key in the legacy schema (unique column).
    seen, users = set(), {}
    for user_id, key in keys_by_user.items():
        if key is not None and key in seen:
            key = None
        if key is not None:
            seen.add(key)
        users[user_id] = key

    engine = _legacy_engine(users)
    with engine.begin() as conn:
        with Operations.context(MigrationContext.configure(conn)):
            migration.upgrade()

    with engine.connect() as conn:
        columns = [c["name"] for c in sa.inspect(conn).get_columns("user")]
        assert "api_key" not in columns
        for user_id, key in users.items():
            if key is not None:
                assert _find(conn, key) == user_id
        # Not a key, or a strict prefix of a key: nobody.
        for key in seen:
            assert _find(conn, key[:-1]) is None
        if stranger not in seen:
            assert _find(conn, stranger) is None
        # No stored value is a plaintext key.
        stored = {
            r[0] for r in conn.execute(sa.text('SELECT api_key_hash FROM "user"'))
        }
        assert not (stored & seen)
