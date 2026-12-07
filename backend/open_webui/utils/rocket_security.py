"""Funções de segurança próprias do Rocket Web (Own_Fix).

Escritas a partir da descrição dos problemas nos advisories, sem consultar nem
copiar código de versões posteriores à Base_Version (v0.6.5). Só usam a
biblioteca padrão, para poderem ser testadas sem as dependências do backend.

Cada função cita o advisory que trata; ver `web/docs/own-fixes.md`.
"""

import base64
import ipaddress
import re
import socket
from typing import Awaitable, Callable, Iterable, Optional, Tuple
from urllib.parse import urljoin, urlparse

ALLOWED_URL_SCHEMES = ("http", "https")

# Tipos de imagem aceitos para foto de perfil. SVG fica de fora de propósito
# (pode carregar script).
ALLOWED_PICTURE_MIME = ("image/png", "image/jpeg", "image/gif", "image/webp")
MAX_PICTURE_BYTES = 5 * 1024 * 1024
MAX_REDIRECTS = 3

# A classificação de endereços vive em rocket_safe_fetch (spec rocket-web-hardening).
try:
    from open_webui.utils.rocket_safe_fetch import is_blocked_ip  # noqa: E402,F401
except ImportError:  # carregado por caminho de arquivo, fora do pacote (testes)
    import importlib.util as _ilu
    import pathlib as _pl

    _spec = _ilu.spec_from_file_location(
        "_rocket_safe_fetch", _pl.Path(__file__).with_name("rocket_safe_fetch.py")
    )
    _mod = _ilu.module_from_spec(_spec)
    import sys as _sys

    _sys.modules["_rocket_safe_fetch"] = _mod
    _spec.loader.exec_module(_mod)
    is_blocked_ip = _mod.is_blocked_ip


def resolve_all(hostname: str) -> list:
    infos = socket.getaddrinfo(hostname, None)
    return sorted({info[4][0] for info in infos})


def validate_public_url(
    url: str, resolver: Optional[Callable[[str], Iterable[str]]] = None
) -> str:
    """Valida esquema e destino; levanta ValueError se não for seguro.

    Todos os endereços resolvidos precisam ser públicos. Devolve a URL.
    """
    if not isinstance(url, str) or not url:
        raise ValueError("URL inválida")
    parsed = urlparse(url)
    if parsed.scheme.lower() not in ALLOWED_URL_SCHEMES:
        raise ValueError("Esquema de URL não permitido")
    host = parsed.hostname
    if not host or parsed.username or parsed.password:
        raise ValueError("Destino de URL inválido")
    try:
        addresses = list((resolver or resolve_all)(host))
    except OSError:
        raise ValueError("Host não resolvido")
    if not addresses:
        raise ValueError("Host não resolvido")
    for addr in addresses:
        if is_blocked_ip(addr):
            raise ValueError("Destino de rede não permitido")
    return url


# fetch(url) -> (status, location_header_or_None, body_bytes_or_None)
FetchFn = Callable[[str], Awaitable[Tuple[int, Optional[str], Optional[bytes]]]]


async def fetch_with_validated_redirects(
    url: str,
    fetch: FetchFn,
    validate: Callable[[str], str] = validate_public_url,
    max_redirects: int = MAX_REDIRECTS,
) -> Optional[bytes]:
    """Segue redirecionamentos manualmente, revalidando cada destino.

    `fetch` não pode seguir redirecionamentos sozinho. Devolve o corpo da
    resposta 2xx ou None. Levanta ValueError se um destino for recusado ou se
    houver redirecionamentos demais.
    """
    current = url
    for _ in range(max_redirects + 1):
        validate(current)
        status, location, body = await fetch(current)
        if 300 <= status < 400 and location:
            current = urljoin(current, location)
            continue
        if 200 <= status < 300:
            return body
        return None
    raise ValueError("Redirecionamentos demais")


# --------------------------------------------------------------------------
# XSS por imagem de perfil: GHSA-3wgj-c2hg-vm6q
# --------------------------------------------------------------------------
def sniff_image_mime(data: bytes) -> Optional[str]:
    """Tipo de imagem pelo conteúdo (assinatura), nunca pela extensão."""
    if not data:
        return None
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def picture_data_uri(data: Optional[bytes]) -> Optional[str]:
    """Data URI de uma imagem raster aceita, ou None (usar a imagem padrão)."""
    if not data or len(data) > MAX_PICTURE_BYTES:
        return None
    mime = sniff_image_mime(data)
    if mime not in ALLOWED_PICTURE_MIME:
        return None
    return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"


# --------------------------------------------------------------------------
# GHSA-8jjp-r2w2-4v22: parar/listar tarefas de outros usuários
# --------------------------------------------------------------------------
def task_access_allowed(owners: dict, task_id: str, user_id: str, role: str) -> bool:
    """Dono da tarefa ou administrador. Tarefa sem dono registrado: só admin."""
    if role == "admin":
        return True
    owner = owners.get(task_id)
    return owner is not None and owner == user_id


def tasks_visible_to(owners: dict, task_ids: Iterable[str], user_id: str, role: str):
    return [t for t in task_ids if task_access_allowed(owners, t, user_id, role)]


# --- Pipelines (GHSA-j3fw-wc48-29g3 and path injection) ---------------------

_SAFE_PY_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}\.py$")


def safe_upload_filename(filename) -> Optional[str]:
    """Base name of an uploaded pipeline file, or None if it is not a plain .py name.

    Any directory part is rejected (not stripped), so "../x.py", "a/b.py" and
    "C:\\x.py" never reach the file system.
    """
    if not isinstance(filename, str) or not filename:
        return None
    if "/" in filename or "\\" in filename or "\x00" in filename:
        return None
    return filename if _SAFE_PY_NAME.match(filename) else None


def path_inside(base: str, candidate: str) -> bool:
    """True when candidate resolves to a path inside base."""
    import os

    base_real = os.path.realpath(base)
    cand_real = os.path.realpath(candidate)
    return (
        os.path.commonpath([base_real, cand_real]) == base_real
        and cand_real != base_real
    )


def safe_path_segment(value) -> Optional[str]:
    """URL-encoded single path segment, or None for empty, "." or ".." values."""
    from urllib.parse import quote

    if not isinstance(value, str) or value in ("", ".", "..") or "\x00" in value:
        return None
    return quote(value, safe="")


def connection_index(value, size: int) -> Optional[int]:
    """Validated index into the admin-configured connection list, or None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value < size else None
