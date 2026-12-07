"""Property 6: the owner keeps access (preservation).

For users and objects they own, or that are shared with them with write access
(``access_control``), the read and write operations of files, knowledge bases,
folders, models, memories, feedbacks and retrieval (own collections) must stay
allowed (2xx) and keep their effect (updated field changed, own content
returned, deleted row gone).

The normalized outcome of every operation (status code and response shape keys,
no ids or secrets) is compared with ``tests/fixtures/owner_preservation_baseline.json``,
recorded from the code before the hardening fixes. To regenerate it::

    ROCKET_UPDATE_BASELINE=1 python -m pytest tests/property/test_acl_owner_preservation_property.py

This test passes on the current code and must keep passing after task 10.

**Validates: Requirements 3.3**
"""

from __future__ import annotations

import copy
import json
import os
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional

import pytest
from hypothesis import given, settings, strategies as st

from test_acl_cross_user_property import (  # shared helpers from task 2.5
    NO_SHRINK,
    _fake_embedding,
    _make_world,
)

BASELINE_PATH = Path(__file__).resolve().parents[1] / "fixtures" / "owner_preservation_baseline.json"
UPDATE_BASELINE = os.environ.get("ROCKET_UPDATE_BASELINE") == "1"

# Recorded (key -> normalized outcome) during this run.
OBSERVED: dict[str, dict] = {}


@pytest.fixture(scope="module", autouse=True)
def _app_env(webui_app):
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


@pytest.fixture(scope="module", autouse=True)
def _baseline_io():
    yield
    if UPDATE_BASELINE and OBSERVED:
        BASELINE_PATH.parent.mkdir(parents=True, exist_ok=True)
        BASELINE_PATH.write_text(
            json.dumps(dict(sorted(OBSERVED.items())), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )


# --------------------------------------------------------------------------
# Operations
# --------------------------------------------------------------------------


@dataclass
class Op:
    scenario: str  # "owner" (caller owns the object) or "grantee" (write grant)
    area: str
    name: str
    method: str
    path: Callable[[Any], str]
    body: Optional[Callable[[Any, str], Any]] = None
    params: Optional[Callable[[Any], dict]] = None
    check: Optional[Callable[[Any, str, Any], None]] = None

    @property
    def key(self) -> str:
        return f"{self.scenario}:{self.area}/{self.name}"


def _files():
    from open_webui.models.files import Files

    return Files


def _kb(w):
    from open_webui.models.knowledge import Knowledges

    return Knowledges.get_knowledge_by_id(w.kb.id)


def _model(w):
    from open_webui.models.models import Models

    return Models.get_model_by_id(w.model.id)


def _folder(w):
    from open_webui.models.folders import Folders

    return Folders.get_folder_by_id_and_user_id(w.folder.id, w.a.id)


def _json(r):
    return r.json()


def _chk_json_id(attr):
    def check(w, v, r):
        assert _json(r)["id"] == getattr(w, attr).id

    return check


def _chk_contains_secret(w, v, r):
    assert w.secret in r.text


def _chk_deleted(getter):
    def check(w, v, r):
        assert getter(w) is None

    return check


def _chk(fn):
    return fn


OWN = "owner"
GRANT = "grantee"


def _kb_update_body(w, v):
    return {"name": v, "description": "d-" + v, "access_control": w.grant_ac}


def _model_form(w, v):
    return {
        "id": w.model.id,
        "base_model_id": "base-x",
        "name": v,
        "meta": {"description": "d-" + v},
        "params": {"system": "s-" + v},
        "access_control": w.grant_ac,
        "is_active": True,
    }


def _chk_kb_name(w, v, r):
    assert _kb(w).name == v


def _chk_model_name(w, v, r):
    assert _model(w).name == v


def _chk_model_toggled(w, v, r):
    assert _model(w).is_active is (not w.model.is_active)


def _chk_file_content(w, v, r):
    assert (_files().get_file_by_id(w.file.id).data or {}).get("content") == v


def _chk_memory_content(w, v, r):
    from open_webui.models.memories import Memories

    assert Memories.get_memory_by_id(w.memory.id).content == v


def _chk_memory_deleted(w, v, r):
    from open_webui.models.memories import Memories

    assert r.json() is True
    assert Memories.get_memory_by_id(w.memory.id) is None


def _chk_memory_added(w, v, r):
    assert _json(r)["content"] == v


def _chk_feedback_updated(w, v, r):
    from open_webui.models.feedbacks import Feedbacks

    fb = Feedbacks.get_feedback_by_id(w.feedback.id)
    assert (fb.meta or {}).get("note") == v


def _chk_feedback_deleted(w, v, r):
    from open_webui.models.feedbacks import Feedbacks

    assert Feedbacks.get_feedback_by_id(w.feedback.id) is None


def _chk_folder_name(w, v, r):
    assert _folder(w).name == v


def _chk_folder_deleted(w, v, r):
    assert _folder(w) is None


def _chk_folder_expanded(w, v, r):
    assert _folder(w).is_expanded is True


def _chk_file_deleted(w, v, r):
    assert _files().get_file_by_id(w.file.id) is None


def _chk_kb_created(w, v, r):
    assert _json(r)["name"] == v


def _chk_model_created(w, v, r):
    assert _json(r)["name"] == v


def _chk_folder_created(w, v, r):
    assert _json(r)["name"] == v + w.sfx


OPS: list[Op] = [
    # ---- files (owner only: files carry no access_control) ----
    Op(OWN, "files", "get", "GET", lambda w: f"/api/v1/files/{w.file.id}", check=_chk_json_id("file")),
    Op(OWN, "files", "data-content", "GET", lambda w: f"/api/v1/files/{w.file.id}/data/content", check=_chk_contains_secret),
    Op(OWN, "files", "data-content-update", "POST", lambda w: f"/api/v1/files/{w.file.id}/data/content/update", lambda w, v: {"content": v}, check=_chk_file_content),
    Op(OWN, "files", "delete", "DELETE", lambda w: f"/api/v1/files/{w.file.id}", check=_chk_file_deleted),
    # ---- knowledge ----
    *[
        op
        for s in (OWN, GRANT)
        for op in (
            Op(s, "knowledge", "get", "GET", lambda w: f"/api/v1/knowledge/{w.kb.id}", check=_chk_json_id("kb")),
            Op(s, "knowledge", "update", "POST", lambda w: f"/api/v1/knowledge/{w.kb.id}/update", _kb_update_body, check=_chk_kb_name),
            Op(s, "knowledge", "delete", "DELETE", lambda w: f"/api/v1/knowledge/{w.kb.id}/delete", check=_chk_deleted(_kb)),
        )
    ],
    Op(OWN, "knowledge", "reset", "POST", lambda w: f"/api/v1/knowledge/{w.kb.id}/reset"),
    Op(GRANT, "knowledge", "reset", "POST", lambda w: f"/api/v1/knowledge/{w.kb.id}/reset"),
    Op(OWN, "knowledge", "create", "POST", lambda w: "/api/v1/knowledge/create", lambda w, v: {"name": v, "description": "d"}, check=_chk_kb_created),
    # ---- models ----
    *[
        op
        for s in (OWN, GRANT)
        for op in (
            Op(s, "models", "get", "GET", lambda w: "/api/v1/models/model", params=lambda w: {"id": w.model.id}, check=_chk_json_id("model")),
            Op(s, "models", "toggle", "POST", lambda w: "/api/v1/models/model/toggle", params=lambda w: {"id": w.model.id}, check=_chk_model_toggled),
            Op(s, "models", "update", "POST", lambda w: "/api/v1/models/model/update", _model_form, params=lambda w: {"id": w.model.id}, check=_chk_model_name),
        )
    ],
    Op(OWN, "models", "delete", "DELETE", lambda w: "/api/v1/models/model/delete", params=lambda w: {"id": w.model.id}, check=_chk_deleted(_model)),
    Op(GRANT, "models", "delete", "DELETE", lambda w: "/api/v1/models/model/delete", params=lambda w: {"id": w.model.id}, check=_chk_deleted(_model)),
    Op(OWN, "models", "create", "POST", lambda w: "/api/v1/models/create", lambda w, v: {"id": f"m-{uuid.uuid4().hex[:10]}", "base_model_id": "base-x", "name": v, "meta": {}, "params": {}, "access_control": None}, check=_chk_model_created),
    # ---- folders ----
    Op(OWN, "folders", "get", "GET", lambda w: f"/api/v1/folders/{w.folder.id}", check=_chk_json_id("folder")),
    Op(OWN, "folders", "update-name", "POST", lambda w: f"/api/v1/folders/{w.folder.id}/update", lambda w, v: {"name": v}, check=_chk_folder_name),
    Op(OWN, "folders", "update-expanded", "POST", lambda w: f"/api/v1/folders/{w.folder.id}/update/expanded", lambda w, v: {"is_expanded": True}, check=_chk_folder_expanded),
    Op(OWN, "folders", "delete", "DELETE", lambda w: f"/api/v1/folders/{w.folder.id}", check=_chk_folder_deleted),
    Op(OWN, "folders", "create", "POST", lambda w: "/api/v1/folders/", lambda w, v: {"name": v + w.sfx}, check=_chk_folder_created),
    # ---- memories ----
    Op(OWN, "memories", "update", "POST", lambda w: f"/api/v1/memories/{w.memory.id}/update", lambda w, v: {"content": v}, check=_chk_memory_content),
    Op(OWN, "memories", "delete", "DELETE", lambda w: f"/api/v1/memories/{w.memory.id}", check=_chk_memory_deleted),
    Op(OWN, "memories", "add", "POST", lambda w: "/api/v1/memories/add", lambda w, v: {"content": v}, check=_chk_memory_added),
    Op(OWN, "memories", "query", "POST", lambda w: "/api/v1/memories/query", lambda w, v: {"content": "x", "k": 5}),
    # ---- feedbacks ----
    Op(OWN, "feedbacks", "get", "GET", lambda w: f"/api/v1/evaluations/feedback/{w.feedback.id}", check=_chk_json_id("feedback")),
    Op(OWN, "feedbacks", "update", "POST", lambda w: f"/api/v1/evaluations/feedback/{w.feedback.id}", lambda w, v: {"type": "rating", "meta": {"note": v}}, check=_chk_feedback_updated),
    Op(OWN, "feedbacks", "delete", "DELETE", lambda w: f"/api/v1/evaluations/feedback/{w.feedback.id}", check=_chk_feedback_deleted),
    Op(OWN, "feedbacks", "create", "POST", lambda w: "/api/v1/evaluations/feedback", lambda w, v: {"type": "rating", "meta": {"note": v}}),
    # ---- retrieval on own collections ----
    Op(OWN, "retrieval", "query-doc-kb", "POST", lambda w: "/api/v1/retrieval/query/doc", lambda w, v: {"collection_name": w.kb.id, "query": "x"}),
    Op(OWN, "retrieval", "query-doc-file", "POST", lambda w: "/api/v1/retrieval/query/doc", lambda w, v: {"collection_name": f"file-{w.file.id}", "query": "x"}),
    Op(OWN, "retrieval", "query-collection", "POST", lambda w: "/api/v1/retrieval/query/collection", lambda w, v: {"collection_names": [w.kb.id, f"file-{w.file.id}"], "query": "x"}),
    Op(GRANT, "retrieval", "query-doc-kb", "POST", lambda w: "/api/v1/retrieval/query/doc", lambda w, v: {"collection_name": w.kb.id, "query": "x"}),
    Op(OWN, "retrieval", "process-text-own-collection", "POST", lambda w: "/api/v1/retrieval/process/text", lambda w, v: {"name": "n-" + v, "content": "own text " + v, "collection_name": f"own-{uuid.uuid4().hex[:8]}"}),
]

assert len({op.key for op in OPS}) == len(OPS)

VALUES = st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789", min_size=1, max_size=20)


def _shape(payload: Any) -> Any:
    if isinstance(payload, dict):
        return sorted(payload.keys())
    if isinstance(payload, list):
        return "list"
    return type(payload).__name__


def _normalize(response) -> dict:
    try:
        shape = _shape(response.json())
    except ValueError:
        shape = "non-json"
    return {"status": response.status_code, "shape": shape}


def _grant_write(w, grantee):
    """Share A's knowledge base and model with ``grantee`` (write access)."""
    from open_webui.internal.db import get_db
    from open_webui.models.knowledge import Knowledge
    from open_webui.models.models import Model

    ac = {
        "read": {"group_ids": [], "user_ids": [grantee.id]},
        "write": {"group_ids": [], "user_ids": [grantee.id]},
    }
    with get_db() as db:
        db.query(Knowledge).filter_by(id=w.kb.id).update({"access_control": ac})
        db.query(Model).filter_by(id=w.model.id).update({"access_control": ac})
        db.commit()
    w.grant_ac = ac


def _run_op(client, factories, a, b, op: Op, v: str):
    w = _make_world(factories, a, b)
    w.grant_ac = None
    w.sfx = "-" + uuid.uuid4().hex[:8]
    caller = a
    if op.scenario == GRANT:
        _grant_write(w, b)
        caller = b
    w.model = _model(w)  # fresh copy (is_active before toggle)
    body = op.body(w, v) if op.body else None
    kwargs: dict[str, Any] = {"headers": caller.headers}
    if body is not None:
        kwargs["json"] = body
    elif op.method in ("POST", "PUT"):
        kwargs["json"] = {}
    if op.params:
        kwargs["params"] = op.params(w)
    response = client.request(op.method, op.path(w), **kwargs)
    return w, response


def _load_baseline() -> dict:
    if UPDATE_BASELINE or not BASELINE_PATH.exists():
        return {}
    return json.loads(BASELINE_PATH.read_text(encoding="utf-8"))


@pytest.mark.parametrize("area", ["files", "knowledge", "models", "folders", "memories", "feedbacks", "retrieval"])
def test_owner_keeps_access_and_effects(area, webui_app, client, user_a, user_b, factories):
    ops = [op for op in OPS if op.area == area]
    baseline = _load_baseline()
    if not UPDATE_BASELINE:
        assert baseline, f"missing baseline {BASELINE_PATH}; run with ROCKET_UPDATE_BASELINE=1"

    @settings(max_examples=60, deadline=None, phases=NO_SHRINK)
    @given(op=st.sampled_from(ops), v=VALUES)
    def run(op, v):
        w, response = _run_op(client, factories, user_a, user_b, op, v)
        assert 200 <= response.status_code < 300, (
            f"{op.key}: owner/write-grantee denied: {response.status_code} {response.text[:200]}"
        )
        if op.check:
            op.check(w, v, response)
        normalized = _normalize(response)
        if UPDATE_BASELINE:
            previous = OBSERVED.setdefault(op.key, normalized)
            assert previous == normalized, f"{op.key} is not deterministic"
        else:
            assert op.key in baseline, f"{op.key} missing from baseline"
            assert normalized == baseline[op.key], (
                f"{op.key}: {normalized} != baseline {baseline[op.key]}"
            )

    run()


@pytest.mark.parametrize("op", OPS, ids=lambda op: op.key)
def test_every_operation_matches_baseline(op, webui_app, client, user_a, user_b, factories):
    """Each operation runs at least once, so the baseline is complete."""
    baseline = _load_baseline()
    w, response = _run_op(client, factories, user_a, user_b, op, "fixedvalue")
    assert 200 <= response.status_code < 300, (
        f"{op.key}: denied: {response.status_code} {response.text[:200]}"
    )
    if op.check:
        op.check(w, "fixedvalue", response)
    normalized = _normalize(response)
    if UPDATE_BASELINE:
        OBSERVED[op.key] = normalized
    else:
        assert normalized == baseline.get(op.key), f"{op.key}: {normalized} != {baseline.get(op.key)}"
