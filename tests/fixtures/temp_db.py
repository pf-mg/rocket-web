"""Isolated temporary SQLite database for tests (file-based, like Open WebUI's test pattern)."""

from __future__ import annotations

import shutil
import sqlite3
import tempfile
from pathlib import Path


class TempSQLiteDB:
    """Creates a SQLite file in its own temp directory; removed on ``close``."""

    def __init__(self, name: str = "webui.db"):
        self._dir = Path(tempfile.mkdtemp(prefix="rocket-web-test-"))
        self.path = self._dir / name
        sqlite3.connect(self.path).close()

    @property
    def url(self) -> str:
        return f"sqlite:///{self.path.as_posix()}"

    def connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def close(self) -> None:
        shutil.rmtree(self._dir, ignore_errors=True)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
