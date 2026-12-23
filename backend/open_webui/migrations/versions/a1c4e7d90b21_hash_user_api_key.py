"""Store only the hash of the user API key

Adds api_key_hash, api_key_hint and the key metadata columns, backfills them
from every existing plaintext api_key (creation time = migration time, no
expiry), creates a unique index on api_key_hash and drops api_key.

The migration cannot be reversed without a database backup, because the
plaintext key is dropped (downgrade raises).

Revision ID: a1c4e7d90b21
Revises: 3781e22d8b01
Create Date: 2025-01-15 00:00:00.000000
"""

import hashlib
import time

from alembic import op
import sqlalchemy as sa

revision = "a1c4e7d90b21"
down_revision = "3781e22d8b01"
branch_labels = None
depends_on = None

INDEX_NAME = "ix_user_api_key_hash"


def _hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def _hint(key: str) -> str:
    return f"sk-…{key[-4:]}"


def _backfill_values(rows) -> list:
    """Hash and hint of every existing key, computed before any schema change.

    A row that cannot be converted, or two keys with the same hash, aborts the
    migration here, while the schema is still untouched (Requirement 10.3).
    SQLite cannot roll back ALTER TABLE through Alembic, so this check is what
    keeps the plaintext column on SQLite; PostgreSQL also rolls back the DDL.
    """
    values, seen = [], set()
    for row_id, key in rows:
        if not isinstance(key, str) or not key:
            raise RuntimeError(f"user {row_id}: api_key is not a non-empty string")
        key_hash = _hash(key)
        if key_hash in seen:
            raise RuntimeError(f"user {row_id}: api_key hash is not unique")
        seen.add(key_hash)
        values.append((row_id, key_hash, _hint(key)))
    return values


def upgrade():
    conn = op.get_bind()
    user = sa.table(
        "user",
        sa.column("id", sa.String()),
        sa.column("api_key", sa.String()),
        sa.column("api_key_hash", sa.String()),
        sa.column("api_key_hint", sa.String()),
        sa.column("api_key_created_at", sa.BigInteger()),
    )
    rows = conn.execute(
        sa.select(user.c.id, user.c.api_key).where(user.c.api_key.isnot(None))
    ).fetchall()
    values = _backfill_values(rows)
    now = int(time.time())

    with op.batch_alter_table("user") as batch_op:
        batch_op.add_column(sa.Column("api_key_hash", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("api_key_hint", sa.String(), nullable=True))
        batch_op.add_column(
            sa.Column("api_key_created_at", sa.BigInteger(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("api_key_expires_at", sa.BigInteger(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("api_key_last_used_at", sa.BigInteger(), nullable=True)
        )

    # Creation time = migration time, expiry left empty (Requirement 10.1).
    for row_id, key_hash, hint in values:
        conn.execute(
            user.update()
            .where(user.c.id == row_id)
            .values(api_key_hash=key_hash, api_key_hint=hint, api_key_created_at=now)
        )

    op.create_index(INDEX_NAME, "user", ["api_key_hash"], unique=True)

    # SQLite rebuilds the table on drop_column and would recreate any index that
    # still names api_key, so drop those indexes first.
    for index in sa.inspect(conn).get_indexes("user"):
        if "api_key" in (index.get("column_names") or []) and index.get("name"):
            op.drop_index(index["name"], table_name="user")

    with op.batch_alter_table("user") as batch_op:
        batch_op.drop_column("api_key")


def downgrade():
    raise RuntimeError(
        "Irreversible: the plaintext api_key column is dropped. "
        "Restore a database backup taken before this migration."
    )
