"""Real Open WebUI (Rocket Web) app against a temporary SQLite database.

The environment is configured *before* ``open_webui`` is imported, so the
module is only imported lazily by ``build_webui_app``. One app per test
session (importing ``open_webui.main`` runs all migrations, which is slow).

Vector store choice
-------------------
Production uses pgvector, which needs PostgreSQL. ``chromadb`` is not
installed in the test venv either. Tests therefore replace
``open_webui.retrieval.vector.connector`` with ``InMemoryVectorClient``
(a dict-backed fake with the same method names) before the app is imported.
Tests that need real pgvector behavior belong in ``tests/e2e``.
`VECTOR_DB` is set to `test-stub` because `pgvector` is rejected on SQLite at config import.

Offline: ``OFFLINE_MODE=true`` and ``RAG_EMBEDDING_MODEL_AUTO_UPDATE=false``
keep the app from downloading embedding models.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import types
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
TEST_PASSWORD = "Test-Password-123"


class InMemoryVectorClient:
    """Minimal dict-backed stand-in for ``VECTOR_DB_CLIENT``."""

    def __init__(self) -> None:
        self.collections: dict[str, dict[str, dict[str, Any]]] = {}

    def has_collection(self, collection_name: str) -> bool:
        return collection_name in self.collections

    def delete_collection(self, collection_name: str) -> None:
        self.collections.pop(collection_name, None)

    def insert(self, collection_name: str, items: list) -> None:
        col = self.collections.setdefault(collection_name, {})
        for item in items:
            col[item["id"]] = item

    def upsert(self, collection_name: str, items: list) -> None:
        self.insert(collection_name, items)

    def _result(self, items: list[dict]):
        from open_webui.retrieval.vector.main import GetResult

        return GetResult(
            ids=[[i["id"] for i in items]],
            documents=[[i["text"] for i in items]],
            metadatas=[[i.get("metadata") for i in items]],
        )

    def get(self, collection_name: str):
        return self._result(list(self.collections.get(collection_name, {}).values()))

    def query(self, collection_name: str, filter: dict, limit: int | None = None):
        items = [
            i
            for i in self.collections.get(collection_name, {}).values()
            if all((i.get("metadata") or {}).get(k) == v for k, v in filter.items())
        ]
        return self._result(items[:limit] if limit else items)

    def search(self, collection_name: str, vectors: list, limit: int):
        from open_webui.retrieval.vector.main import SearchResult

        items = list(self.collections.get(collection_name, {}).values())[:limit]
        return SearchResult(
            ids=[[i["id"] for i in items]],
            documents=[[i["text"] for i in items]],
            metadatas=[[i.get("metadata") for i in items]],
            distances=[[0.0 for _ in items]],
        )

    def delete(self, collection_name: str, ids=None, filter=None) -> None:
        col = self.collections.get(collection_name, {})
        for key in list(col):
            meta = col[key].get("metadata") or {}
            if (ids and key in ids) or (
                filter and all(meta.get(k) == v for k, v in filter.items())
            ):
                del col[key]

    def reset(self) -> None:
        self.collections.clear()


@dataclass
class TestUser:
    __test__ = False  # not a pytest test class

    id: str
    email: str
    role: str
    token: str

    @property
    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}


@dataclass
class WebUIApp:
    """Handle to the real app plus its temporary resources."""

    app: Any
    data_dir: Path
    db_url: str
    _tmp: Path
    users: dict[str, TestUser] = field(default_factory=dict)

    def close(self) -> None:
        shutil.rmtree(self._tmp, ignore_errors=True)


def build_webui_app() -> WebUIApp:
    if "open_webui.main" in sys.modules:
        raise RuntimeError(
            "open_webui was imported before the test environment was configured"
        )
    tmp = Path(tempfile.mkdtemp(prefix="rocket-web-app-"))
    data_dir = tmp / "data"
    data_dir.mkdir()
    db_url = f"sqlite:///{(data_dir / 'webui.db').as_posix()}"
    os.environ.update(
        {
            "DATA_DIR": str(data_dir),
            "DATABASE_URL": db_url,
            "WEBUI_SECRET_KEY": "test-secret-key-not-for-production",
            "OFFLINE_MODE": "true",
            "RAG_EMBEDDING_MODEL_AUTO_UPDATE": "false",
            "RAG_RERANKING_MODEL_AUTO_UPDATE": "false",
            "VECTOR_DB": "test-stub",
            "WEBUI_URL": "http://localhost:8080",
            "CORS_ALLOW_ORIGIN": "http://localhost:8080",
            "ENABLE_OAUTH_SIGNUP": "false",
            "ENABLE_OLLAMA_API": "false",
            "SCARF_NO_ANALYTICS": "true",
            "DO_NOT_TRACK": "true",
            "ANONYMIZED_TELEMETRY": "false",
        }
    )
    # Fake SPA build so the index.html fallback is always exercised, whether
    # or not a real ``build/`` exists on the machine running the tests.
    build_dir = tmp / "build"
    build_dir.mkdir()
    (build_dir / "index.html").write_text(
        "<!doctype html><html><body>rocket-web-test-spa</body></html>",
        encoding="utf-8",
    )
    os.environ["FRONTEND_BUILD_DIR"] = str(build_dir)
    backend = str(BACKEND_DIR)
    if backend not in sys.path:
        sys.path.insert(0, backend)

    stub = types.ModuleType("open_webui.retrieval.vector.connector")
    stub.VECTOR_DB_CLIENT = InMemoryVectorClient()
    sys.modules["open_webui.retrieval.vector.connector"] = stub

    from open_webui.main import app  # noqa: E402

    handle = WebUIApp(app=app, data_dir=data_dir, db_url=db_url, _tmp=tmp)
    for name, role in (("user_a", "user"), ("user_b", "user"), ("admin", "admin")):
        handle.users[name] = create_user(name, role)
    return handle


def create_user(label: str, role: str = "user") -> TestUser:
    from open_webui.models.auths import Auths
    from open_webui.utils.auth import create_token, get_password_hash

    email = f"{label}-{uuid.uuid4().hex[:8]}@example.test"
    user = Auths.insert_new_auth(
        email=email,
        password=get_password_hash(TEST_PASSWORD),
        name=label,
        role=role,
    )
    assert user is not None, f"could not create user {label}"
    return TestUser(id=user.id, email=email, role=role, token=create_token({"id": user.id}))


class ObjectFactories:
    """Create objects owned by a given user through the models layer."""

    @staticmethod
    def file(owner: TestUser, filename: str = "doc.txt", access_control: dict | None = None):
        from open_webui.models.files import FileForm, Files

        fid = str(uuid.uuid4())
        return Files.insert_new_file(
            owner.id,
            FileForm(
                id=fid,
                filename=filename,
                path=f"/nonexistent/{fid}-{filename}",
                meta={"name": filename, "content_type": "text/plain", "size": 0},
                access_control=access_control,
            ),
        )

    @staticmethod
    def knowledge(owner: TestUser, name: str = "kb", access_control: dict | None = None):
        from open_webui.models.knowledge import KnowledgeForm, Knowledges

        return Knowledges.insert_new_knowledge(
            owner.id,
            KnowledgeForm(name=name, description="test", access_control=access_control),
        )

    @staticmethod
    def folder(owner: TestUser, name: str = "folder"):
        from open_webui.models.folders import Folders

        return Folders.insert_new_folder(owner.id, name)

    @staticmethod
    def model(
        owner: TestUser,
        model_id: str | None = None,
        base_model_id: str | None = None,
        access_control: dict | None = None,
    ):
        from open_webui.models.models import ModelForm, ModelMeta, ModelParams, Models

        mid = model_id or f"model-{uuid.uuid4().hex[:8]}"
        return Models.insert_new_model(
            ModelForm(
                id=mid,
                base_model_id=base_model_id,
                name=mid,
                meta=ModelMeta(),
                params=ModelParams(),
                access_control=access_control,
            ),
            owner.id,
        )

    @staticmethod
    def memory(owner: TestUser, content: str = "remember this"):
        from open_webui.models.memories import Memories

        return Memories.insert_new_memory(owner.id, content)

    @staticmethod
    def feedback(owner: TestUser, type: str = "rating"):
        from open_webui.models.feedbacks import FeedbackForm, Feedbacks

        return Feedbacks.insert_new_feedback(owner.id, FeedbackForm(type=type))
