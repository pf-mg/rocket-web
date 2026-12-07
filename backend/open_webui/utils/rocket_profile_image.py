"""Validação de profile_image_url (Own_Fix, spec rocket-web-hardening, seção 5).

Fecha GHSA-6gh2-q7cp-9qf6, GHSA-j6w6-986j-2m2m e GHSA-v2qm-5wxj-qhj7 (lado do
servidor), escrito a partir da descrição dos advisories.

Valores aceitos:

- caminho local da própria origem (``/user.png``, ``/static/...``, ``/api/v1/...``);
- ``data:image/(png|jpeg|webp|gif);base64,...`` que seja mesmo uma imagem raster
  (verificada com Pillow);
- URL http(s) externa: baixada com ``safe_get``, verificada como raster pelo
  conteúdo, limitada em tamanho e convertida em data URI.

Todo o resto (``javascript:``, ``data:text/html``, ``data:image/svg+xml``,
``//host/x``) é recusado com 400.
"""

import base64
import binascii
import io
import logging
import re
from typing import Optional

from fastapi import HTTPException, status

from open_webui.utils.rocket_safe_fetch import UnsafeURLError, safe_get

log = logging.getLogger(__name__)

MAX_PROFILE_IMAGE_BYTES = 2 * 1024 * 1024
DEFAULT_PROFILE_IMAGE = "/user.png"
_RASTER_FORMATS = {"PNG": "png", "JPEG": "jpeg", "WEBP": "webp", "GIF": "gif"}
_DATA_RE = re.compile(
    r"^data:image/(png|jpeg|webp|gif);base64,([A-Za-z0-9+/=\s]+)$", re.IGNORECASE
)
_LOCAL_RE = re.compile(r"^/(?![/\\])[^\x00-\x1f\\]*$")
_EXTERNAL_RE = re.compile(r"^https?://", re.IGNORECASE)


def _bad(detail: str = "Imagem de perfil inválida") -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


def raster_data_uri(data: bytes) -> Optional[str]:
    """Data URI se ``data`` é PNG, JPEG, WebP ou GIF decodificável. Senão None."""
    if not data or len(data) > MAX_PROFILE_IMAGE_BYTES:
        return None
    try:
        from PIL import Image

        with Image.open(io.BytesIO(data)) as img:
            fmt = _RASTER_FORMATS.get(img.format or "")
            img.verify()
    except Exception:
        return None
    if fmt is None:
        return None
    return f"data:image/{fmt};base64,{base64.b64encode(data).decode('ascii')}"


async def normalize_profile_image_url(value: Optional[str]) -> Optional[str]:
    """Devolve o valor a gravar, ou levanta HTTPException 400."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise _bad()
    value = value.strip()
    if value == "":
        return DEFAULT_PROFILE_IMAGE

    if _LOCAL_RE.match(value):
        return value

    m = _DATA_RE.match(value)
    if m:
        try:
            raw = base64.b64decode(re.sub(r"\s", "", m.group(2)), validate=True)
        except (binascii.Error, ValueError):
            raise _bad()
        uri = raster_data_uri(raw)
        if uri is None:
            raise _bad()
        return uri

    if _EXTERNAL_RE.match(value):
        try:
            resp = await safe_get(
                value, timeout=10, max_bytes=MAX_PROFILE_IMAGE_BYTES
            )
        except UnsafeURLError:
            raise _bad("URL de imagem não permitida")
        except Exception as e:
            log.warning("profile image download failed: %s", type(e).__name__)
            raise _bad("Não foi possível baixar a imagem")
        uri = raster_data_uri(resp.content) if 200 <= resp.status < 300 else None
        if uri is None:
            raise _bad("A URL não é uma imagem válida")
        return uri

    raise _bad()
