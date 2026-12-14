"""Central authorization of Rocket Web.

Every owner or permission check on files, knowledge bases, folders, models,
memories and feedback goes through here. Rules:

- The owner always reads and writes.
- Admins read and write files, knowledge bases, models and feedback.
  Folders and memories are private: not even admins reach them through these functions.
- ``access_control`` (groups and users) follows the semantics of
  ``utils.access_control.has_access``. For models and knowledge bases,
  ``access_control`` ``None`` means public read and owner-only write.
  For files, ``None`` means private (owner only).
- Unknown objects or kinds are never accessible.

Written from the problem descriptions, without code from Open WebUI v0.6.6 or later.
"""

from __future__ import annotations

import logging
from typing import Any, Iterable, Optional

from fastapi import HTTPException, status

from open_webui.utils.access_control import has_access

log = logging.getLogger(__name__)

# Known object kinds.
KINDS = ("file", "knowledge", "folder", "model", "memory", "feedback")

# Kinds on which admins have full access.
_ADMIN_KINDS = {"file", "knowledge", "model", "feedback"}
# Kinds whose ``access_control`` ``None`` means public read.
_PUBLIC_WHEN_NONE = {"knowledge", "model"}
# Kinds shared through ``access_control``.
_SHAREABLE = {"file", "knowledge", "model"}

KNOWLEDGE_META_COLLECTION = "knowledge-bases"
MAX_CHAIN_DEPTH = 10_000


def _is_admin(user: Any) -> bool:
    return getattr(user, "role", None) == "admin"


def _owner_id(obj: Any) -> Optional[str]:
    if isinstance(obj, dict):
        return obj.get("user_id")
    return getattr(obj, "user_id", None)


def _access_control(obj: Any) -> Optional[dict]:
    if isinstance(obj, dict):
        return obj.get("access_control")
    return getattr(obj, "access_control", None)


def _allowed(user: Any, kind: str, obj: Any, permission: str) -> bool:
    if user is None or obj is None or kind not in KINDS:
        return False
    user_id = getattr(user, "id", None)
    if not user_id:
        return False

    owner = _owner_id(obj)
    if owner is not None and owner == user_id:
        return True
    if _is_admin(user) and kind in _ADMIN_KINDS:
        return True
    if kind not in _SHAREABLE:
        return False

    access_control = _access_control(obj)
    if access_control is None:
        return permission == "read" and kind in _PUBLIC_WHEN_NONE
    if not isinstance(access_control, dict):
        return False
    return has_access(user_id, permission, access_control)


def can_read(user: Any, obj_kind: str, obj: Any) -> bool:
    return _allowed(user, obj_kind, obj, "read") or _allowed(
        user, obj_kind, obj, "write"
    )


def can_write(user: Any, obj_kind: str, obj: Any) -> bool:
    return _allowed(user, obj_kind, obj, "write")


def require_read(user: Any, obj_kind: str, obj: Any) -> Any:
    """Returns the object or raises 404 (not visible)."""
    if not can_read(user, obj_kind, obj):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    return obj


def require_write(user: Any, obj_kind: str, obj: Any) -> Any:
    """Returns the object; 403 if read-only, 404 if not visible."""
    if can_write(user, obj_kind, obj):
        return obj
    if can_read(user, obj_kind, obj):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Access denied")
    raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")


# --------------------------------------------------------------------------
# Lookups
# --------------------------------------------------------------------------


def _get_file(file_id: str):
    from open_webui.models.files import Files

    return Files.get_file_by_id(file_id)


def _get_knowledge(knowledge_id: str):
    from open_webui.models.knowledge import Knowledges

    return Knowledges.get_knowledge_by_id(knowledge_id)


def _get_model(model_id: str):
    from open_webui.models.models import Models

    return Models.get_model_by_id(model_id)


def _file_readable(user: Any, file: Any) -> bool:
    """File: owner, admin, the file ``access_control``, or it belongs to a
    knowledge base the user can read."""
    if can_read(user, "file", file):
        return True
    meta = getattr(file, "meta", None) or {}
    knowledge_id = meta.get("collection_name") if isinstance(meta, dict) else None
    if knowledge_id:
        knowledge = _get_knowledge(knowledge_id)
        if knowledge is not None and can_read(user, "knowledge", knowledge):
            return True
    return False


def file_ids_accessible(user: Any, ids: Iterable[str]) -> set:
    """Subset of ``ids`` the user can read. Unknown ids are dropped."""
    accessible: set = set()
    for file_id in ids or []:
        if not isinstance(file_id, str) or file_id in accessible:
            continue
        file = _get_file(file_id)
        if file is not None and _file_readable(user, file):
            accessible.add(file_id)
    return accessible


def collection_accessible(user: Any, name: str, permission: str = "read") -> bool:
    """Maps a vector collection name to the object that owns it.

    - ``file-<id>``: the file.
    - ``user-memory-<user_id>``: only that user.
    - ``knowledge-bases``: admins only.
    - any other name: a knowledge base id. Unknown: refused.
    """
    if user is None or not isinstance(name, str) or not name:
        return False
    user_id = getattr(user, "id", None)
    if not user_id:
        return False

    if name == KNOWLEDGE_META_COLLECTION:
        return _is_admin(user)

    if name.startswith("user-memory-"):
        return name == f"user-memory-{user_id}"

    write = permission == "write"
    check = can_write if write else can_read

    if name.startswith("file-"):
        file = _get_file(name[len("file-") :])
        if file is None:
            return False
        if write:
            return can_write(user, "file", file)
        return _file_readable(user, file)

    knowledge = _get_knowledge(name)
    if knowledge is None:
        return False
    return check(user, "knowledge", knowledge)


def model_chain_accessible(user: Any, model_id: str) -> bool:
    """Requires read access to every link of the ``base_model_id`` chain.

    Stops on cycles (a repeated link ends the chain) and at the maximum depth.
    An id without a record (a backend model) ends the chain without refusing.
    """
    if user is None or not model_id:
        return False
    seen: set = set()
    current: Optional[str] = model_id
    depth = 0
    while current and current not in seen:
        if depth >= MAX_CHAIN_DEPTH:
            log.warning("model chain too deep: %s", model_id)
            return False
        seen.add(current)
        depth += 1
        model = _get_model(current)
        if model is None:
            return True
        if not can_read(user, "model", model):
            return False
        current = getattr(model, "base_model_id", None)
    return True


# --------------------------------------------------------------------------
# Models: attached knowledge, read-only viewers and file references
# --------------------------------------------------------------------------


def filter_model_knowledge(user: Any, items: Any) -> list:
    """Keeps only the ``meta.knowledge`` items that ``user`` can read.

    Each item points to a knowledge base (``type: collection``, ``collection_name``
    or ``collection_names``) or to a file (``type: file``). Items without a
    recognizable reference, or unreadable ones, are dropped.
    """
    if not isinstance(items, list):
        return []
    kept: list = []
    for item in items:
        if not isinstance(item, dict):
            continue
        names = item.get("collection_names")
        if isinstance(names, list) and names:
            allowed = [
                n for n in names if isinstance(n, str) and collection_accessible(user, n)
            ]
            if allowed:
                kept.append({**item, "collection_names": allowed})
            continue
        name = item.get("collection_name")
        if isinstance(name, str) and name:
            if collection_accessible(user, name):
                kept.append(item)
            continue
        ref = item.get("id")
        if not isinstance(ref, str) or not ref:
            continue
        if item.get("type") == "file":
            if collection_accessible(user, f"file-{ref}"):
                kept.append(item)
        elif collection_accessible(user, ref):
            kept.append(item)
    return kept


def sanitize_model_form_references(user: Any, form: Any) -> None:
    """Removes from a ``ModelForm`` what ``user`` may not reference.

    ``meta.knowledge`` is filtered by read access. A ``base_model_id`` that
    points to a model the user cannot read raises 404.
    """
    base = getattr(form, "base_model_id", None)
    if base and not model_chain_accessible(user, base):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    meta = getattr(form, "meta", None)
    knowledge = getattr(meta, "knowledge", None) if meta is not None else None
    if knowledge is None and meta is not None:
        extra = getattr(meta, "model_extra", None) or {}
        knowledge = extra.get("knowledge")
    if knowledge is not None:
        setattr(meta, "knowledge", filter_model_knowledge(user, knowledge))


def model_for_viewer(user: Any, model: Any, as_dict: bool = False) -> Any:
    """Hides the system prompt and ``params`` from read-only viewers.

    Owner, admins and writers get the whole model.
    """
    if can_write(user, "model", model):
        return model
    if isinstance(model, dict):
        return {**model, "params": {}}
    return model.model_copy(update={"params": type(model.params)()})


_FILE_URL = None


def _file_id_from_url(url: str) -> Optional[str]:
    global _FILE_URL
    if _FILE_URL is None:
        import re

        _FILE_URL = re.compile(r"/files/([^/?#\s]+)")
    match = _FILE_URL.search(url or "")
    return match.group(1) if match else None


def filter_message_file_refs(user: Any, messages: Any) -> Any:
    """Drops the ``image_url`` parts of messages that reference a server file
    (``/api/v1/files/<id>/...``) that ``user`` cannot read."""
    if not isinstance(messages, list):
        return messages
    refs: dict = {}
    for message in messages:
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, list):
            continue
        for part in content:
            if isinstance(part, dict) and part.get("type") == "image_url":
                image = part.get("image_url")
                url = image.get("url") if isinstance(image, dict) else image
                file_id = _file_id_from_url(url) if isinstance(url, str) else None
                if file_id:
                    refs[file_id] = True
    if not refs:
        return messages
    allowed = file_ids_accessible(user, list(refs))
    cleaned = []
    for message in messages:
        content = message.get("content") if isinstance(message, dict) else None
        if isinstance(content, list):
            parts = []
            for part in content:
                if isinstance(part, dict) and part.get("type") == "image_url":
                    image = part.get("image_url")
                    url = image.get("url") if isinstance(image, dict) else image
                    file_id = _file_id_from_url(url) if isinstance(url, str) else None
                    if file_id and file_id not in allowed:
                        continue
                parts.append(part)
            message = {**message, "content": parts}
        cleaned.append(message)
    return cleaned
