"""Unit tests for ``open_webui.utils.rocket_acl`` (task 10.1, requirements 2.8, 2.9)."""

from types import SimpleNamespace

import pytest
from fastapi import HTTPException


@pytest.fixture(scope="module")
def acl(webui_app):
    from open_webui.utils import rocket_acl

    return rocket_acl


@pytest.fixture(scope="module")
def users(webui_app, user_a, user_b, admin):
    from open_webui.models.users import Users

    return SimpleNamespace(
        a=Users.get_user_by_id(user_a.id),
        b=Users.get_user_by_id(user_b.id),
        admin=Users.get_user_by_id(admin.id),
    )


def _share(user_ids=(), group_ids=(), write=False):
    entry = {"group_ids": list(group_ids), "user_ids": list(user_ids)}
    return {"read": entry, "write": entry if write else {"group_ids": [], "user_ids": []}}


def _group(owner, member_ids):
    from open_webui.models.groups import GroupForm, Groups

    group = Groups.insert_new_group(owner.id, GroupForm(name="g", description="g", permissions={}))
    from open_webui.models.groups import GroupUpdateForm

    Groups.update_group_by_id(
        group.id, GroupUpdateForm(name="g", description="g", permissions={}, user_ids=member_ids)
    )
    return group


# ---- can_read / can_write ---------------------------------------------------


def test_owner_reads_and_writes_every_kind(acl, users, user_a, factories):
    objs = {
        "file": factories.file(user_a),
        "knowledge": factories.knowledge(user_a),
        "folder": factories.folder(user_a),
        "model": factories.model(user_a),
        "memory": factories.memory(user_a),
        "feedback": factories.feedback(user_a),
    }
    for kind, obj in objs.items():
        assert acl.can_read(users.a, kind, obj), kind
        assert acl.can_write(users.a, kind, obj), kind


def test_private_objects_hidden_from_other_user(acl, users, user_a, factories):
    objs = {
        "file": factories.file(user_a),
        "knowledge": factories.knowledge(user_a, access_control={}),
        "folder": factories.folder(user_a),
        "model": factories.model(user_a, access_control={}),
        "memory": factories.memory(user_a),
        "feedback": factories.feedback(user_a),
    }
    for kind, obj in objs.items():
        assert not acl.can_read(users.b, kind, obj), kind
        assert not acl.can_write(users.b, kind, obj), kind


def test_admin_bypass_only_for_non_private_kinds(acl, users, user_a, factories):
    for kind, obj in {
        "file": factories.file(user_a),
        "knowledge": factories.knowledge(user_a, access_control={}),
        "model": factories.model(user_a, access_control={}),
        "feedback": factories.feedback(user_a),
    }.items():
        assert acl.can_read(users.admin, kind, obj), kind
        assert acl.can_write(users.admin, kind, obj), kind
    for kind, obj in {
        "folder": factories.folder(user_a),
        "memory": factories.memory(user_a),
    }.items():
        assert not acl.can_read(users.admin, kind, obj), kind


def test_none_access_control_is_public_read_for_model_and_knowledge(
    acl, users, user_a, factories
):
    for kind, obj in {
        "model": factories.model(user_a, access_control=None),
        "knowledge": factories.knowledge(user_a, access_control=None),
    }.items():
        assert acl.can_read(users.b, kind, obj)
        assert not acl.can_write(users.b, kind, obj)


def test_none_access_control_on_file_is_private(acl, users, user_a, factories):
    assert not acl.can_read(users.b, "file", factories.file(user_a))


def test_user_share_read_and_write(acl, users, user_a, user_b, factories):
    read_only = factories.knowledge(user_a, access_control=_share([user_b.id]))
    read_write = factories.knowledge(user_a, access_control=_share([user_b.id], write=True))
    assert acl.can_read(users.b, "knowledge", read_only)
    assert not acl.can_write(users.b, "knowledge", read_only)
    assert acl.can_read(users.b, "knowledge", read_write)
    assert acl.can_write(users.b, "knowledge", read_write)


def test_group_share(acl, users, user_a, user_b, factories):
    group = _group(users.a, [user_b.id])
    model = factories.model(user_a, access_control=_share(group_ids=[group.id]))
    assert acl.can_read(users.b, "model", model)
    assert not acl.can_write(users.b, "model", model)


def test_unknown_kind_missing_object_and_no_user(acl, users, user_a, factories):
    f = factories.file(user_a)
    assert not acl.can_read(users.a, "banana", f)
    assert not acl.can_read(users.a, "file", None)
    assert not acl.can_read(None, "file", f)
    assert not acl.can_write(users.a, "channel", f)


def test_user_id_in_body_style_dict_object(acl, users):
    assert acl.can_write(users.a, "folder", {"user_id": users.a.id})
    assert not acl.can_read(users.b, "folder", {"user_id": users.a.id})


# ---- require_read / require_write -------------------------------------------


def test_require_read_404_when_not_visible(acl, users, user_a, factories):
    obj = factories.knowledge(user_a, access_control={})
    with pytest.raises(HTTPException) as exc:
        acl.require_read(users.b, "knowledge", obj)
    assert exc.value.status_code == 404
    assert acl.require_read(users.a, "knowledge", obj) is obj


def test_require_write_403_when_read_only_404_when_hidden(
    acl, users, user_a, user_b, factories
):
    shared = factories.knowledge(user_a, access_control=_share([user_b.id]))
    hidden = factories.knowledge(user_a, access_control={})
    with pytest.raises(HTTPException) as exc:
        acl.require_write(users.b, "knowledge", shared)
    assert exc.value.status_code == 403
    with pytest.raises(HTTPException) as exc:
        acl.require_write(users.b, "knowledge", hidden)
    assert exc.value.status_code == 404
    assert acl.require_write(users.a, "knowledge", hidden) is hidden


# ---- file_ids_accessible ----------------------------------------------------


def test_file_ids_accessible_filters(acl, users, user_a, user_b, factories):
    mine = factories.file(user_b)
    theirs = factories.file(user_a)
    shared = factories.file(user_a, access_control=_share([user_b.id]))
    got = acl.file_ids_accessible(
        users.b, [mine.id, theirs.id, shared.id, "does-not-exist", 42, mine.id]
    )
    assert got == {mine.id, shared.id}
    assert acl.file_ids_accessible(users.b, []) == set()


def test_file_readable_through_knowledge_base(acl, users, user_a, user_b, factories, monkeypatch):
    kb_open = factories.knowledge(user_a, access_control=_share([user_b.id]))
    kb_closed = factories.knowledge(user_a, access_control={})
    f1 = SimpleNamespace(id="f1", user_id=user_a.id, access_control=None,
                         meta={"collection_name": kb_open.id})
    f2 = SimpleNamespace(id="f2", user_id=user_a.id, access_control=None,
                         meta={"collection_name": kb_closed.id})
    files = {"f1": f1, "f2": f2}
    monkeypatch.setattr(acl, "_get_file", files.get)
    assert acl.file_ids_accessible(users.b, ["f1", "f2"]) == {"f1"}


# ---- collection_accessible --------------------------------------------------


def test_collection_file_prefix(acl, users, user_a, factories):
    f = factories.file(user_a)
    assert acl.collection_accessible(users.a, f"file-{f.id}")
    assert not acl.collection_accessible(users.b, f"file-{f.id}")
    assert not acl.collection_accessible(users.a, "file-missing")


def test_collection_knowledge_id(acl, users, user_a, user_b, factories):
    kb = factories.knowledge(user_a, access_control=_share([user_b.id]))
    assert acl.collection_accessible(users.b, kb.id)
    assert not acl.collection_accessible(users.b, kb.id, "write")
    assert acl.collection_accessible(users.a, kb.id, "write")
    hidden = factories.knowledge(user_a, access_control={})
    assert not acl.collection_accessible(users.b, hidden.id)


def test_collection_user_memory_only_owner(acl, users):
    assert acl.collection_accessible(users.a, f"user-memory-{users.a.id}")
    assert not acl.collection_accessible(users.b, f"user-memory-{users.a.id}")
    assert not acl.collection_accessible(users.admin, f"user-memory-{users.a.id}")


def test_collection_meta_knowledge_bases_admin_only(acl, users):
    assert acl.collection_accessible(users.admin, "knowledge-bases")
    assert not acl.collection_accessible(users.a, "knowledge-bases")


def test_collection_unknown_and_invalid_names(acl, users):
    for name in ("no-such-collection", "", None, 5):
        assert not acl.collection_accessible(users.a, name)
    assert not acl.collection_accessible(None, "knowledge-bases")


# ---- model_chain_accessible -------------------------------------------------


def test_chain_requires_every_link(acl, users, user_a, user_b, factories):
    base = factories.model(user_a, model_id="rc-base", access_control={})
    top = factories.model(user_a, model_id="rc-top", base_model_id=base.id, access_control=None)
    assert acl.model_chain_accessible(users.a, top.id)
    assert not acl.model_chain_accessible(users.b, top.id)
    assert acl.model_chain_accessible(users.admin, top.id)


def test_chain_cycle_terminates(acl, users, user_a, factories):
    factories.model(user_a, model_id="cyc-1", base_model_id="cyc-2", access_control=None)
    factories.model(user_a, model_id="cyc-2", base_model_id="cyc-1", access_control=None)
    assert acl.model_chain_accessible(users.b, "cyc-1")


def test_chain_cycle_with_private_link_refused(acl, users, user_a, factories):
    factories.model(user_a, model_id="cyp-1", base_model_id="cyp-2", access_control=None)
    factories.model(user_a, model_id="cyp-2", base_model_id="cyp-1", access_control={})
    assert not acl.model_chain_accessible(users.b, "cyp-1")


def test_chain_backend_model_and_empty_inputs(acl, users, user_a, factories):
    factories.model(user_a, model_id="rc-wrap", base_model_id="backend-only", access_control=None)
    assert acl.model_chain_accessible(users.b, "rc-wrap")
    assert acl.model_chain_accessible(users.b, "backend-only")
    assert not acl.model_chain_accessible(users.b, "")
    assert not acl.model_chain_accessible(None, "rc-wrap")
