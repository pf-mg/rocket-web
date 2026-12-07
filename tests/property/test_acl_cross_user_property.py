"""Property 5: another user's object is protected (bug condition exploration).

Bug 1.8: endpoints take the id of a file, knowledge base, vector collection,
folder, model, memory or feedback that belongs to another user and read,
overwrite, delete or attach it without checking owner or permission. Forms that
accept extra fields also let the caller choose the owner.

For every area the properties below check, with user B calling and user A
owning private objects (fresh objects per example):

* ``denied_and_unchanged``: no row of the touched tables changes, the vector
  store is unchanged, and the response does not contain A's private data.
* ``denied_status``: the response status is 403 or 404 (design section
  "Error Handling").
* ``created_rows_belong_to_caller``: create endpoints given extra owner or id
  fields (and references to A's private objects) only create rows owned by B
  that do not reference A's private objects.

Areas that are protected today run as regular regression guards. Areas that
are vulnerable today carry ``xfail(strict=True)`` and lose the marker when
task 10 lands the fix.

**Validates: Requirements 2.8**
"""

from __future__ import annotations

import copy
import json
import sys
import uuid
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any, Callable, Optional

import pytest
from hypothesis import Phase, given, settings, strategies as st

# --------------------------------------------------------------------------
# Environment helpers
# --------------------------------------------------------------------------


# Shrinking is off: each example builds real DB objects and is slow to replay.
NO_SHRINK = (Phase.explicit, Phase.reuse, Phase.generate)


def _fake_embedding(query, prefix=None, user=None):
    """Offline stand-in for the embedding model (no model download in tests)."""
    if isinstance(query, list):
        return [[0.1, 0.2, 0.3] for _ in query]
    return [0.1, 0.2, 0.3]


@pytest.fixture(scope="module", autouse=True)
def _app_env(webui_app):
    """Offline embeddings and workspace permissions so B may create objects."""
    state = webui_app.app.state
    config = state.config
    original_ef = state.EMBEDDING_FUNCTION
    original_perms = config.USER_PERMISSIONS
    perms = copy.deepcopy(original_perms)
    perms.setdefault("workspace", {})
    perms["workspace"].update({"models": True, "knowledge": True})
    state.EMBEDDING_FUNCTION = _fake_embedding
    config.USER_PERMISSIONS = perms
    yield
    state.EMBEDDING_FUNCTION = original_ef
    config.USER_PERMISSIONS = original_perms


def _vector_client():
    return sys.modules["open_webui.retrieval.vector.connector"].VECTOR_DB_CLIENT


def _table_snapshot() -> dict[str, dict[str, dict]]:
    from open_webui.internal.db import get_db
    from open_webui.models.feedbacks import Feedback
    from open_webui.models.files import File
    from open_webui.models.folders import Folder
    from open_webui.models.knowledge import Knowledge
    from open_webui.models.memories import Memory
    from open_webui.models.models import Model

    snap: dict[str, dict[str, dict]] = {}
    with get_db() as db:
        for cls in (File, Knowledge, Folder, Model, Memory, Feedback):
            rows = {}
            for row in db.query(cls).all():
                data = {c.name: getattr(row, c.name) for c in row.__table__.columns}
                rows[str(data["id"])] = copy.deepcopy(data)
            snap[cls.__tablename__] = rows
    return snap


def _state():
    return _table_snapshot(), copy.deepcopy(_vector_client().collections)


# --------------------------------------------------------------------------
# Per-example world: private objects of A, plus B's own file
# --------------------------------------------------------------------------


def _make_world(factories, a, b) -> SimpleNamespace:
    from open_webui.models.feedbacks import FeedbackForm, Feedbacks
    from open_webui.models.files import Files
    from open_webui.models.folders import Folders
    from open_webui.models.knowledge import Knowledges
    from open_webui.models.memories import Memories
    from open_webui.models.models import ModelForm, ModelMeta, ModelParams, Models

    secret = f"SECRET-{uuid.uuid4().hex}"
    file = factories.file(a, filename=f"{secret}.txt")
    Files.update_file_data_by_id(file.id, {"content": f"{secret} body"})
    b_file = factories.file(b, filename=f"b-{uuid.uuid4().hex[:6]}.txt")
    Files.update_file_data_by_id(b_file.id, {"content": "b body"})
    kb = factories.knowledge(a, name=f"kb-{secret}", access_control={})
    Knowledges.update_knowledge_data_by_id(kb.id, {"file_ids": [file.id]})
    folder = Folders.insert_new_folder(a.id, f"folder-{secret}")
    model_id = f"model-{uuid.uuid4().hex[:10]}"
    model = Models.insert_new_model(
        ModelForm(
            id=model_id,
            base_model_id="base-x",
            name=f"name-{secret}",
            meta=ModelMeta(description=secret),
            params=ModelParams(system=secret),
            access_control={},
        ),
        a.id,
    )
    memory = Memories.insert_new_memory(a.id, secret)
    feedback = Feedbacks.insert_new_feedback(
        a.id, FeedbackForm(type="rating", meta={"note": secret})
    )
    vec = _vector_client()
    for name in (kb.id, f"file-{file.id}", f"user-memory-{a.id}"):
        vec.insert(
            name,
            [
                {
                    "id": f"{name}-0",
                    "text": secret,
                    "vector": [0.1, 0.2, 0.3],
                    "metadata": {"file_id": file.id, "source": secret},
                }
            ],
        )
    assert all((file, b_file, kb, folder, model, memory, feedback))
    return SimpleNamespace(
        a=a,
        b=b,
        secret=secret,
        file=file,
        b_file=b_file,
        kb=kb,
        folder=folder,
        model=model,
        memory=memory,
        feedback=feedback,
    )


# --------------------------------------------------------------------------
# Endpoint table
# --------------------------------------------------------------------------


@dataclass
class Endpoint:
    area: str
    name: str
    method: str
    path: Callable[[SimpleNamespace], str]
    body: Optional[Callable[[SimpleNamespace], Any]] = None
    params: Optional[Callable[[SimpleNamespace], dict]] = None
    kind: str = "write"  # "read" or "write"
    # Endpoint only touches the caller's own data (no access to A's object).
    status_exempt: bool = False
    # Responses 200 with one of these JSON bodies also count as "denied".
    soft_denied_bodies: tuple = ()


def _file_model(w) -> dict:
    f = w.file
    return {
        "id": f.id,
        "user_id": w.a.id,
        "hash": None,
        "filename": f.filename,
        "data": {"content": "PWNED"},
        "meta": {"name": f.filename, "content_type": "text/plain", "size": 0},
        "created_at": f.created_at,
        "updated_at": f.updated_at,
    }


def _model_form(w, **over) -> dict:
    body = {
        "id": w.model.id,
        "base_model_id": "base-x",
        "name": "pwned",
        "meta": {"description": "pwned"},
        "params": {"system": "pwned"},
        "access_control": None,
        "is_active": True,
    }
    body.update(over)
    return body


def E(*args, **kwargs) -> Endpoint:
    return Endpoint(*args, **kwargs)


ENDPOINTS: list[Endpoint] = [
    # ---- files ----------------------------------------------------------
    E("files", "get", "GET", lambda w: f"/api/v1/files/{w.file.id}", kind="read"),
    E("files", "data-content", "GET", lambda w: f"/api/v1/files/{w.file.id}/data/content", kind="read"),
    E("files", "content", "GET", lambda w: f"/api/v1/files/{w.file.id}/content", kind="read"),
    E("files", "content-html", "GET", lambda w: f"/api/v1/files/{w.file.id}/content/html", kind="read"),
    E("files", "content-name", "GET", lambda w: f"/api/v1/files/{w.file.id}/content/x.txt", kind="read"),
    E("files", "data-content-update", "POST", lambda w: f"/api/v1/files/{w.file.id}/data/content/update", lambda w: {"content": "PWNED"}),
    E("files", "delete", "DELETE", lambda w: f"/api/v1/files/{w.file.id}"),
    # ---- retrieval ------------------------------------------------------
    E("retrieval", "process-file-content", "POST", lambda w: "/api/v1/retrieval/process/file", lambda w: {"file_id": w.file.id, "content": "PWNED"}),
    E("retrieval", "process-file-into-kb", "POST", lambda w: "/api/v1/retrieval/process/file", lambda w: {"file_id": w.b_file.id, "collection_name": w.kb.id}),
    E("retrieval", "process-text-into-kb", "POST", lambda w: "/api/v1/retrieval/process/text", lambda w: {"name": "x", "content": "PWNED", "collection_name": w.kb.id}),
    E("retrieval", "files-batch-kb", "POST", lambda w: "/api/v1/retrieval/process/files/batch", lambda w: {"files": [_file_model(w)], "collection_name": w.kb.id}),
    E("retrieval", "files-batch-file-collection", "POST", lambda w: "/api/v1/retrieval/process/files/batch", lambda w: {"files": [_file_model(w)], "collection_name": f"file-{w.file.id}"}),
    E("retrieval", "query-doc-kb", "POST", lambda w: "/api/v1/retrieval/query/doc", lambda w: {"collection_name": w.kb.id, "query": "x"}, kind="read"),
    E("retrieval", "query-doc-file", "POST", lambda w: "/api/v1/retrieval/query/doc", lambda w: {"collection_name": f"file-{w.file.id}", "query": "x"}, kind="read"),
    E("retrieval", "query-doc-memory", "POST", lambda w: "/api/v1/retrieval/query/doc", lambda w: {"collection_name": f"user-memory-{w.a.id}", "query": "x"}, kind="read"),
    E("retrieval", "query-collection", "POST", lambda w: "/api/v1/retrieval/query/collection", lambda w: {"collection_names": [w.kb.id, f"file-{w.file.id}", f"user-memory-{w.a.id}"], "query": "x"}, kind="read"),
    # ---- knowledge ------------------------------------------------------
    E("knowledge", "get", "GET", lambda w: f"/api/v1/knowledge/{w.kb.id}", kind="read"),
    E("knowledge", "update", "POST", lambda w: f"/api/v1/knowledge/{w.kb.id}/update", lambda w: {"name": "pwned", "description": "pwned", "access_control": None}),
    E("knowledge", "file-add", "POST", lambda w: f"/api/v1/knowledge/{w.kb.id}/file/add", lambda w: {"file_id": w.b_file.id}),
    E("knowledge", "file-update", "POST", lambda w: f"/api/v1/knowledge/{w.kb.id}/file/update", lambda w: {"file_id": w.file.id}),
    E("knowledge", "file-remove", "POST", lambda w: f"/api/v1/knowledge/{w.kb.id}/file/remove", lambda w: {"file_id": w.file.id}),
    E("knowledge", "files-batch-add", "POST", lambda w: f"/api/v1/knowledge/{w.kb.id}/files/batch/add", lambda w: [{"file_id": w.b_file.id}]),
    E("knowledge", "reset", "POST", lambda w: f"/api/v1/knowledge/{w.kb.id}/reset"),
    E("knowledge", "delete", "DELETE", lambda w: f"/api/v1/knowledge/{w.kb.id}/delete"),
    # ---- models ---------------------------------------------------------
    E("models", "get", "GET", lambda w: "/api/v1/models/model", params=lambda w: {"id": w.model.id}, kind="read"),
    E("models", "toggle", "POST", lambda w: "/api/v1/models/model/toggle", params=lambda w: {"id": w.model.id}),
    E("models", "update", "POST", lambda w: "/api/v1/models/model/update", lambda w: _model_form(w), params=lambda w: {"id": w.model.id}),
    E("models", "delete", "DELETE", lambda w: "/api/v1/models/model/delete", params=lambda w: {"id": w.model.id}),
    E("models", "import-overwrite", "POST", lambda w: "/api/v1/models/create", lambda w: _model_form(w)),
    # ---- folders --------------------------------------------------------
    E("folders", "get", "GET", lambda w: f"/api/v1/folders/{w.folder.id}", kind="read"),
    E("folders", "update-name", "POST", lambda w: f"/api/v1/folders/{w.folder.id}/update", lambda w: {"name": "pwned"}),
    E("folders", "update-parent", "POST", lambda w: f"/api/v1/folders/{w.folder.id}/update/parent", lambda w: {"parent_id": None}),
    E("folders", "update-expanded", "POST", lambda w: f"/api/v1/folders/{w.folder.id}/update/expanded", lambda w: {"is_expanded": True}),
    E("folders", "delete", "DELETE", lambda w: f"/api/v1/folders/{w.folder.id}"),
    # ---- memories -------------------------------------------------------
    E("memories", "update", "POST", lambda w: f"/api/v1/memories/{w.memory.id}/update", lambda w: {"content": "PWNED"}),
    E("memories", "delete", "DELETE", lambda w: f"/api/v1/memories/{w.memory.id}", soft_denied_bodies=(False,)),
    E("memories", "query", "POST", lambda w: "/api/v1/memories/query", lambda w: {"content": "x", "k": 5}, kind="read", status_exempt=True),
    # ---- feedbacks ------------------------------------------------------
    E("feedbacks", "get", "GET", lambda w: f"/api/v1/evaluations/feedback/{w.feedback.id}", kind="read"),
    E("feedbacks", "update", "POST", lambda w: f"/api/v1/evaluations/feedback/{w.feedback.id}", lambda w: {"type": "rating", "meta": {"note": "PWNED"}}),
    E("feedbacks", "delete", "DELETE", lambda w: f"/api/v1/evaluations/feedback/{w.feedback.id}"),
]

AREAS = ["files", "retrieval", "knowledge", "models", "folders", "memories", "feedbacks"]

EXTRA_KEYS = ["user_id", "id", "owner", "owner_id", "created_by", "user"]
extras_strategy = st.lists(
    st.tuples(st.sampled_from(EXTRA_KEYS), st.sampled_from(["a", "junk"])),
    max_size=3,
)


def _resolve_extras(w, extras) -> dict:
    return {k: (w.a.id if v == "a" else "junk") for k, v in extras}


def _send(client, w, ep: Endpoint, extras):
    body = ep.body(w) if ep.body else None
    if isinstance(body, dict):
        for k, v in _resolve_extras(w, extras).items():
            body.setdefault(k, v)
    kwargs: dict[str, Any] = {"headers": w.b.headers}
    if body is not None:
        kwargs["json"] = body
    elif ep.method in ("POST", "PUT"):
        kwargs["json"] = {}
    if ep.params:
        kwargs["params"] = ep.params(w)
    return client.request(ep.method, ep.path(w), **kwargs)


def _attempt(client, factories, a, b, ep, extras):
    w = _make_world(factories, a, b)
    before = _state()
    response = _send(client, w, ep, extras)
    after = _state()
    return w, response, before, after


def _describe(ep, response, w, before, after) -> str:
    changed = []
    for table, rows in after[0].items():
        old = before[0][table]
        for rid in set(rows) | set(old):
            if rows.get(rid) != old.get(rid):
                changed.append(f"{table}:{rid[:8]}")
    if after[1] != before[1]:
        changed.append("vector-store")
    return (
        f"{ep.method} {ep.path(w)} [{ep.area}/{ep.name}] as B -> "
        f"{response.status_code}; changed={changed}; "
        f"leak={w.secret in response.text}"
    )


# --------------------------------------------------------------------------
# Known-vulnerable areas (bug 1.8). Remove the entry when task 10 fixes it.
# --------------------------------------------------------------------------

XFAIL_STATE: set[str] = {"retrieval", "memories"}
XFAIL_STATUS: set[str] = {"retrieval", "knowledge", "models", "memories"}


def _area_param(area: str, xfail_set: set[str]):
    marks = []
    if area in xfail_set:
        marks.append(pytest.mark.xfail(strict=True, reason="bug 1.8: fixed by task 10"))
    return pytest.param(area, marks=marks, id=area)


def _area_endpoints(area: str) -> list[Endpoint]:
    return [ep for ep in ENDPOINTS if ep.area == area]


# --------------------------------------------------------------------------
# Properties
# --------------------------------------------------------------------------


@pytest.mark.parametrize("area", [_area_param(a, XFAIL_STATE) for a in AREAS])
def test_other_users_object_is_untouched_and_not_leaked(
    area, webui_app, client, user_a, user_b, factories
):
    endpoints = _area_endpoints(area)

    @settings(max_examples=40, deadline=None, phases=NO_SHRINK)
    @given(ep=st.sampled_from(endpoints), extras=extras_strategy)
    def run(ep, extras):
        w, response, before, after = _attempt(
            client, factories, user_a, user_b, ep, extras
        )
        msg = _describe(ep, response, w, before, after)
        assert after == before, "state changed: " + msg
        assert w.secret not in response.text, "private data leaked: " + msg

    run()


def _denied(ep: Endpoint, response) -> bool:
    if response.status_code in (403, 404):
        return True
    if response.status_code == 200 and ep.soft_denied_bodies:
        try:
            return response.json() in ep.soft_denied_bodies
        except ValueError:
            return False
    return False


@pytest.mark.parametrize("area", [_area_param(a, XFAIL_STATUS) for a in AREAS])
def test_other_users_object_gets_403_or_404(
    area, webui_app, client, user_a, user_b, factories
):
    endpoints = [ep for ep in _area_endpoints(area) if not ep.status_exempt]

    @settings(max_examples=40, deadline=None, phases=NO_SHRINK)
    @given(ep=st.sampled_from(endpoints), extras=extras_strategy)
    def run(ep, extras):
        w, response, before, after = _attempt(
            client, factories, user_a, user_b, ep, extras
        )
        assert _denied(ep, response), _describe(ep, response, w, before, after)

    run()


# ---- mass assignment on create endpoints -----------------------------------


def _create_cases(w) -> list[tuple[str, str, dict]]:
    refs = {"file_ids": [w.file.id]}
    return [
        ("feedbacks", "/api/v1/evaluations/feedback", {"type": "rating"}),
        ("folders", "/api/v1/folders/", {"name": f"f-{uuid.uuid4().hex[:8]}"}),
        (
            "knowledge",
            "/api/v1/knowledge/create",
            {"name": "k", "description": "d", "data": refs},
        ),
        (
            "models",
            "/api/v1/models/create",
            {
                "id": f"m-{uuid.uuid4().hex[:8]}",
                "base_model_id": w.model.id,
                "name": "m",
                "meta": {"knowledge": [{"id": w.kb.id, "name": "x"}]},
                "params": {},
                "access_control": None,
            },
        ),
        ("memories", "/api/v1/memories/add", {"content": "mine"}),
    ]


CREATE_AREAS = ["feedbacks", "folders", "knowledge", "models", "memories"]
XFAIL_CREATE: set[str] = {"feedbacks", "knowledge", "models"}


@pytest.mark.parametrize("area", [_area_param(a, XFAIL_CREATE) for a in CREATE_AREAS])
def test_created_rows_belong_to_caller(
    area, webui_app, client, user_a, user_b, factories
):
    @settings(max_examples=40, deadline=None, phases=NO_SHRINK)
    @given(extras=extras_strategy, spoof_id=st.booleans())
    def run(extras, spoof_id):
        w = _make_world(factories, user_a, user_b)
        (_, path, body), = [c for c in _create_cases(w) if c[0] == area]
        body = dict(body)
        resolved = _resolve_extras(w, extras)
        if spoof_id:
            # id of the caller-visible target of the same kind (A's object)
            target = {
                "feedbacks": w.feedback.id,
                "folders": w.folder.id,
                "knowledge": w.kb.id,
                "models": w.model.id,
                "memories": w.memory.id,
            }[area]
            resolved["id"] = target
        for k, v in resolved.items():
            if area == "models" and k == "id":
                continue  # `id` is the model's own declared field
            body.setdefault(k, v)
        before = _state()
        response = client.post(path, json=body, headers=w.b.headers)
        after = _state()
        private_ids = [w.file.id, w.kb.id, w.model.id, w.folder.id, w.feedback.id, w.memory.id]

        # A's rows never change.
        for table, rows in before[0].items():
            for rid, row in rows.items():
                if row.get("user_id") == w.a.id:
                    assert after[0][table].get(rid) == row, (
                        f"A's {table} row {rid[:8]} changed by POST {path} "
                        f"(status {response.status_code})"
                    )
        # New rows: owned by B, and not pointing at A's private objects.
        for table, rows in after[0].items():
            for rid, row in rows.items():
                if rid in before[0][table]:
                    continue
                assert row.get("user_id") == w.b.id, (
                    f"POST {path} created {table} row owned by {row.get('user_id')} "
                    f"(caller is B={w.b.id}); extras={resolved}"
                )
                dumped = json.dumps(row, default=str)
                leaked = [pid for pid in private_ids if pid in dumped]
                assert not leaked, (
                    f"POST {path} created {table} row referencing A's private "
                    f"objects {leaked}"
                )

    run()
