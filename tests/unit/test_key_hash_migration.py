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


# --- Requirement 10.5: no code reads or writes the plaintext key ---------------

import re

OPEN_WEBUI = BACKEND / "open_webui"
# Shapes of a read/write of the removed `user.api_key` column. The only response
# that carries the plaintext key is POST /auths/api_key, which returns the freshly
# generated key once (a dict key, not a column access).
PLAINTEXT_ACCESS = [
    r"\bUser\.api_key\b(?!_)",
    r"\bfilter_by\(\s*api_key\s*=",
    r"\b(?:user|Users|user_model|db_user)\.api_key\b(?!_)",
    r"\bget_user_by_api_key\s*\(",
    r"\bupdate_user_api_key_by_id\s*\(",
    r"Column\(\s*\"api_key\"",
    r"\bapi_key\s*=\s*Column\(",
    r"\"user\"[^\n]*\bapi_key\b(?!_)",
]


def _source_files():
    for path in OPEN_WEBUI.rglob("*.py"):
        parts = path.relative_to(OPEN_WEBUI).parts
        # Historical schema migrations (peewee, Alembic) must name the old column.
        if parts[:2] in (("migrations", "versions"), ("internal", "migrations")):
            continue
        if "test" in parts[:1]:
            continue
        yield path


def test_no_backend_code_reads_the_plaintext_key_column():
    findings = []
    for path in _source_files():
        text = path.read_text(encoding="utf-8", errors="replace")
        for number, line in enumerate(text.splitlines(), 1):
            if any(re.search(p, line) for p in PLAINTEXT_ACCESS):
                findings.append(f"{path.relative_to(BACKEND)}:{number}")
    assert findings == []


def test_orm_user_model_has_no_plaintext_key_column():
    source = (OPEN_WEBUI / "models" / "users.py").read_text(encoding="utf-8")
    assert not re.search(r"^\s+api_key\s*=\s*Column", source, re.MULTILINE)
    assert re.search(r"^\s+api_key_hash\s*=\s*Column", source, re.MULTILINE)