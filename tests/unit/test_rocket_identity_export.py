"""Identity export command (Requirement 4.1): output matches the seeded users and
carries no key or password data."""
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[2] / "backend"
sys.path.insert(0, str(BACKEND))

from open_webui.utils.rocket_identity_export import (  # noqa: E402
    AmbiguousIdentity,
    build_identity_map,
)

RUNNER = """
import sys
from alembic import command
from alembic.config import Config
cfg = Config()
cfg.set_main_option("script_location", "open_webui/migrations")
command.upgrade(cfg, "head")
"""
SECRET_HASHES = {"u-1": "e" * 64, "u-2": "f" * 64}
SECRET_PASSWORD = "$2b$12$secretpasswordhashvalue"


def _env(db: Path):
    return {**os.environ, "DATA_DIR": str(db.parent), "DATABASE_URL": f"sqlite:///{db}"}


def test_map_lowercases_email_and_skips_users_without_email():
    rows = [("id-1", "Ana@Example.TEST"), ("id-2", "bob@example.test"), ("id-3", None)]
    assert build_identity_map(rows) == {
        "ana@example.test": "id-1",
        "bob@example.test": "id-2",
    }


def test_map_rejects_two_users_with_the_same_lowercase_email():
    with pytest.raises(AmbiguousIdentity):
        build_identity_map([("id-1", "A@x.test"), ("id-2", "a@X.test")])


def test_command_prints_exactly_the_seeded_users_and_no_key_or_password(tmp_path):
    db = tmp_path / "webui.db"
    done = subprocess.run(
        [sys.executable, "-c", RUNNER], cwd=BACKEND, env=_env(db),
        capture_output=True, text=True, timeout=300,
    )
    assert done.returncode == 0, done.stderr[-2000:]
    with sqlite3.connect(db) as con:
        for uid, email in [("u-1", "Ana@Example.test"), ("u-2", "bob@example.test")]:
            con.execute(
                'INSERT INTO "user" (id, name, email, role, profile_image_url, '
                "api_key_hash, api_key_hint, last_active_at, updated_at, created_at) "
                "VALUES (?,?,?,?,?,?,?,1,1,1)",
                (uid, uid, email, "user", "/u.png", SECRET_HASHES[uid], "sk-…abcd"),
            )
            con.execute(
                "INSERT INTO auth (id, email, password, active) VALUES (?,?,?,1)",
                (uid, email, SECRET_PASSWORD),
            )
    out = subprocess.run(
        [sys.executable, "-m", "open_webui.utils.rocket_identity_export"],
        cwd=BACKEND, env=_env(db), capture_output=True, text=True, timeout=300,
    )
    assert out.returncode == 0, out.stderr[-2000:]
    assert json.loads(out.stdout) == {
        "ana@example.test": "u-1",
        "bob@example.test": "u-2",
    }
    for secret in SECRET_HASHES.values():
        assert secret not in out.stdout + out.stderr
    assert SECRET_PASSWORD not in out.stdout + out.stderr
    assert "sk-" not in out.stdout
