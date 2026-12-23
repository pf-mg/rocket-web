"""Migration a1c4e7d90b21: plaintext api_key -> api_key_hash (Requirement 10).

Each Alembic run happens in a subprocess with DATA_DIR and DATABASE_URL pointing
at a temporary SQLite file, so no real database is touched.
"""

import hashlib
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[2] / "backend"
PREVIOUS = "3781e22d8b01"
KEY = "sk-" + "ab" * 16

RUNNER = """
import sys
from alembic import command
from alembic.config import Config
cfg = Config()
cfg.set_main_option("script_location", "open_webui/migrations")
command.upgrade(cfg, sys.argv[1])
"""

# Makes every key hash to the same value, so the backfill meets a duplicate.
COLLIDING_HASH = "import hashlib\nhashlib.sha256 = lambda b=b'': hashlib.md5(b'x')\n"


def _upgrade(db: Path, target: str, prelude: str = ""):
    env = {**os.environ, "DATA_DIR": str(db.parent), "DATABASE_URL": f"sqlite:///{db}"}
    return subprocess.run(
        [sys.executable, "-c", prelude + RUNNER, target],
        cwd=BACKEND, env=env, capture_output=True, text=True, timeout=300,
    )


def _insert_user(con, user_id, key):
    con.execute(
        'INSERT INTO "user" (id, name, email, role, profile_image_url, api_key, '
        "last_active_at, updated_at, created_at) VALUES (?,?,?,?,?,?,1,1,1)",
        (user_id, user_id, f"{user_id}@example.test", "user", "/u.png", key),
    )


def _columns(db):
    with sqlite3.connect(db) as con:
        return [r[1] for r in con.execute('PRAGMA table_info("user")')]


@pytest.fixture()
def legacy_db(tmp_path):
    db = tmp_path / "webui.db"
    result = _upgrade(db, PREVIOUS)
    assert result.returncode == 0, result.stderr[-2000:]
    with sqlite3.connect(db) as con:
        _insert_user(con, "u0", KEY)
        _insert_user(con, "u1", None)
    return db


def test_backfills_hash_and_hint_and_drops_plaintext(legacy_db):
    result = _upgrade(legacy_db, "head")
    assert result.returncode == 0, result.stderr[-2000:]
    cols = _columns(legacy_db)
    assert "api_key" not in cols and "api_key_hash" in cols
    with sqlite3.connect(legacy_db) as con:
        row = con.execute(
            "SELECT api_key_hash, api_key_hint, api_key_created_at, api_key_expires_at "
            "FROM \"user\" WHERE id = 'u0'"
        ).fetchone()
        assert row[0] == hashlib.sha256(KEY.encode()).hexdigest()
        assert row[1] == "sk-…" + KEY[-4:]
        assert row[2] is not None and row[3] is None
        assert con.execute(
            "SELECT api_key_hash FROM \"user\" WHERE id = 'u1'"
        ).fetchone() == (None,)
        unique = [r[1] for r in con.execute('PRAGMA index_list("user")') if r[2] == 1]
        assert any(
            [c[2] for c in con.execute(f'PRAGMA index_info("{name}")')] == ["api_key_hash"]
            for name in unique
        )


def test_row_failure_keeps_plaintext_column(legacy_db):
    with sqlite3.connect(legacy_db) as con:
        _insert_user(con, "u2", "sk-other")
    result = _upgrade(legacy_db, "head", prelude=COLLIDING_HASH)
    assert result.returncode != 0
    cols = _columns(legacy_db)
    assert "api_key" in cols and "api_key_hash" not in cols
