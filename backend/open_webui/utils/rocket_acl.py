"""Autorização centralizada do Rocket Web (design, seção 4).

Toda checagem de dono ou permissão sobre arquivo, base de conhecimento,
pasta, modelo, memória e feedback passa por aqui. Regras:

- Dono sempre lê e escreve.
- Administrador lê e escreve arquivo, base de conhecimento, modelo e feedback.
  Pasta e memória são privadas: nem o administrador as acessa por estas funções.
- ``access_control`` (grupos e usuários) segue a semântica de
  ``utils.access_control.has_access``. Para modelo e base de conhecimento,
  ``access_control`` ``None`` significa leitura pública e escrita só do dono.
  Em arquivo, ``None`` significa privado (só o dono).
- Objeto desconhecido ou de outro tipo nunca é acessível.

Escrito a partir do bugfix.md e do design.md, sem código do Open WebUI v0.6.6
ou posterior.
"""

from __future__ import annotations

import logging
from typing import Any, Iterable, Optional

from fastapi import HTTPException, status

from open_webui.utils.access_control import has_access

log = logging.getLogger(__name__)

# Tipos de objeto conhecidos.
KINDS = ("file", "knowledge", "folder", "model", "memory", "feedback")

# Quem tem permissão de administrador sobre o tipo.
_ADMIN_KINDS = {"file", "knowledge", "model", "feedback"}
# Tipos cujo ``access_control`` ``None`` é leitura pública.
_PUBLIC_WHEN_NONE = {"knowledge", "model"}
# Tipos que usam ``access_control`` para compartilhar.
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
    """Devolve o objeto ou levanta 404 (não visível)."""
    if not can_read(user, obj_kind, obj):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Não encontrado")
    return obj


def require_write(user: Any, obj_kind: str, obj: Any) -> Any:
    """Devolve o objeto, 403 se só leitura, 404 se não visível."""
    if can_write(user, obj_kind, obj):
        return obj
    if can_read(user, obj_kind, obj):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Acesso negado")
    raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Não encontrado")


# --------------------------------------------------------------------------
# Buscas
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
    """Arquivo: dono, administrador, ``access_control`` do arquivo, ou
    pertence a uma base de conhecimento que o usuário lê."""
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
    """Subconjunto de ``ids`` que o usuário pode ler. Ids inexistentes saem."""
    accessible: set = set()
    for file_id in ids or []:
        if not isinstance(file_id, str) or file_id in accessible:
            continue
        file = _get_file(file_id)
        if file is not None and _file_readable(user, file):
            accessible.add(file_id)
    return accessible


def collection_accessible(user: Any, name: str, permission: str = "read") -> bool:
    """Mapeia o nome de uma coleção vetorial ao objeto dono.

    - ``file-<id>``: o arquivo.
    - ``user-memory-<user_id>``: só o próprio usuário.
    - ``knowledge-bases``: só administrador.
    - outro nome: id de base de conhecimento. Desconhecido: recusado.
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
    """Exige leitura de cada elo da cadeia ``base_model_id``.

    Termina em ciclos (elo repetido encerra a cadeia) e na profundidade máxima.
    Um id sem registro (modelo de backend) encerra a cadeia sem recusar.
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
# Modelos: conhecimento anexado, leitura sem escrita e referências a arquivos
# --------------------------------------------------------------------------


def filter_model_knowledge(user: Any, items: Any) -> list:
    """Mantém só os itens de ``meta.knowledge`` que ``user`` pode ler.

    Cada item aponta para uma base (``type: collection``, ``collection_name``
    ou ``collection_names``) ou para um arquivo (``type: file``). Item sem
    referência reconhecível, ou ilegível, sai da lista.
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
    """Remove de um ``ModelForm`` o que ``user`` não pode referenciar.

    ``meta.knowledge`` é filtrado por leitura. ``base_model_id`` que aponte
    para um modelo que o usuário não lê levanta 404.
    """
    base = getattr(form, "base_model_id", None)
    if base and not model_chain_accessible(user, base):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Não encontrado")
    meta = getattr(form, "meta", None)
    knowledge = getattr(meta, "knowledge", None) if meta is not None else None
    if knowledge is None and meta is not None:
        extra = getattr(meta, "model_extra", None) or {}
        knowledge = extra.get("knowledge")
    if knowledge is not None:
        setattr(meta, "knowledge", filter_model_knowledge(user, knowledge))


def model_for_viewer(user: Any, model: Any, as_dict: bool = False) -> Any:
    """Esconde prompt de sistema e ``params`` de quem só lê o modelo.

    Dono, administrador e quem tem escrita recebem o modelo inteiro.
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
    """Tira das mensagens as partes ``image_url`` que citam um arquivo do
    servidor (``/api/v1/files/<id>/...``) que ``user`` não pode ler."""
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
