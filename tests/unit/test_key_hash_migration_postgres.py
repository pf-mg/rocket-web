"""Migration a1c4e7d90b21 on PostgreSQL (Requirement 10.3: all or nothing).

Skipped unless KEYHASH_PG_ADMIN_URL points at a disposable PostgreSQL server
(``postgresql://user:password@host:port/postgres``). Each test creates and drops
its own database.
"""
import hashlib
import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

psycopg2 = pytest.importorskip("psycopg2")

ADMIN_URL = os.environ.get("KEYHASH_PG_ADMIN_URL")
pytestmark = pytest.mark.skipif(not ADMIN_URL, reason="KEYHASH_PG_ADMIN_URL not set")

BACKEND = Path(__file__).resolve().parents[2] / "backend"
PREVIOUS = "3781e22d8b01"
KEY = "sk-" + "cd" * 16
RUNNER = """
import sys
from alembic import command
from alembic.config import Config
cfg = Config()
cfg.set_main_option("script_location", "open_webui/migrations")
command.upgrade(cfg, sys.argv[1])
"""


def _url(database: str) -> str:
    return ADMIN_URL.rsplit("/", 1)[0] + "/" + database


def _upgrade(url: str, data_dir: Path, target: str):
    env = {**os.environ, "DATA_DIR": str(data_dir), "DATABASE_URL": url}
    return subprocess.run(
        [sys.executable, "-c", RUNNER, target],
        cwd=BACKEND, env=env, capture_output=True, text=True, timeout=600,
    )


@pytest.fixture()
def pg(tmp_path):
    name = "keyhash_" + uuid.uuid4().hex[:12]
    admin = psycopg2.connect(ADMIN_URL)
    admin.autocommit = True
    admin.cursor().execute(f'CREATE DATABASE "{name}"')
    url = _url(name)
    result = _upgrade(url, tmp_path, PREVIOUS)
    assert result.returncode == 0, result.stderr[-2000:]
    con = psycopg2.connect(url)
    con.autocommit = True
    yield url, con, tmp_path
    con.close()
    admin.cursor().execute(f'DROP DATABASE "{name}" WITH (FORCE)')
    admin.close()


def _insert_user(cur, user_id, key):
    cur.execute(
        'INSERT INTO "user" (id, name, email, role, profile_image_url, api_key, '
        "last_active_at, updated_at, created_at) VALUES (%s,%s,%s,'user','/u.png',%s,1,1,1)",
        (user_id, user_id, f"{user_id}@example.test", key),
    )


def _columns(cur):
    cur.execute(
        "SELECT column_name FROM information_schema.columns WHERE table_name = 'user'"
    )
    return {r[0] for r in cur.fetchall()}


def _version(cur):
    cur.execute("SELECT version_num FROM alembic_version")
    return cur.fetchone()[0]


def test_postgres_backfills_indexes_and_drops_plaintext(pg):
    url, con, data_dir = pg
    cur = con.cursor()
    _insert_user(cur, "u0", KEY)
    _insert_user(cur, "u1", None)
    result = _upgrade(url, data_dir, "head")
    assert result.returncode == 0, result.stderr[-2000:]
    cols = _columns(cur)
    assert "api_key" not in cols and "api_key_hash" in cols
    cur.execute('SELECT api_key_hash, api_key_hint FROM "user" WHERE id = %s', ("u0",))
    assert cur.fetchone() == (hashlib.sha256(KEY.encode()).hexdigest(), "sk-…" + KEY[-4:])
    cur.execute(
        "SELECT indexdef FROM pg_indexes WHERE tablename = 'user' "
        "AND indexname = 'ix_user_api_key_hash'"
    )
    assert "UNIQUE" in cur.fetchone()[0]


def test_postgres_failure_after_schema_change_rolls_back_everything(pg):
    url, con, data_dir = pg
    cur = con.cursor()
    _insert_user(cur, "u0", KEY)
    # The unique index of the migration cannot be created: the name is taken. This
    # fails after ADD COLUMN and the backfill, so only a transaction undoes them.
    cur.execute('CREATE INDEX ix_user_api_key_hash ON "user" (email)')
    before = _version(cur)
    result = _upgrade(url, data_dir, "head")
    assert result.returncode != 0
    cols = _columns(cur)
    assert "api_key" in cols and "api_key_hash" not in cols
    assert "api_key_created_at" not in cols
    assert _version(cur) == before == PREVIOUS
    cur.execute('SELECT api_key FROM "user" WHERE id = %s', ("u0",))
    assert cur.fetchone() == (KEY,)


def test_postgres_unconvertible_row_keeps_plaintext_column(pg):
    url, con, data_dir = pg
    cur = con.cursor()
    _insert_user(cur, "u0", KEY)
    _insert_user(cur, "u1", "")
    result = _upgrade(url, data_dir, "head")
    assert result.returncode != 0
    cols = _columns(cur)
    assert "api_key" in cols and "api_key_hash" not in cols
    assert _version(cur) == PREVIOUS
