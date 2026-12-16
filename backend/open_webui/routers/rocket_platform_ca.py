"""Public download of the platform CA certificate.

``GET /api/v1/rocket/platform-ca.crt`` serves the public certificate found at ``ROCKET_PLATFORM_CA_FILE``
so users can trust the platform before signing in. It answers 404 when the setting is unset or the file
is missing or unusable (the sign-in screen uses ``HEAD`` to decide whether to show the instructions).

Only ``CERTIFICATE`` PEM blocks are ever sent. Any other block in the file (a private key, for example)
is dropped, and a file without a certificate is treated as absent.
"""

import base64
import binascii
import os
import re
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

router = APIRouter()

MAX_BYTES = 256 * 1024
_CERT_BLOCK = re.compile(
    r"-----BEGIN CERTIFICATE-----\s*([A-Za-z0-9+/=\s]+?)\s*-----END CERTIFICATE-----"
)
HEADERS = {
    "Content-Disposition": 'attachment; filename="platform-ca.crt"',
    "Cache-Control": "no-cache",
    "X-Content-Type-Options": "nosniff",
}


def public_certificates(path: str | os.PathLike | None) -> bytes | None:
    """PEM of the certificates in ``path``, or None when nothing can be served."""
    if not path or not str(path).strip():
        return None
    file = Path(str(path).strip())
    try:
        if not file.is_file() or file.stat().st_size > MAX_BYTES:
            return None
        text = file.read_text(encoding="ascii", errors="ignore")
    except OSError:
        return None
    blocks = []
    for match in _CERT_BLOCK.finditer(text):
        body = "".join(match.group(1).split())
        try:
            base64.b64decode(body, validate=True)
        except (binascii.Error, ValueError):
            return None
        lines = [body[i : i + 64] for i in range(0, len(body), 64)]
        blocks.append("-----BEGIN CERTIFICATE-----\n" + "\n".join(lines) + "\n-----END CERTIFICATE-----\n")
    if not blocks:
        return None
    return "".join(blocks).encode("ascii")


@router.api_route("/platform-ca.crt", methods=["GET", "HEAD"])
async def get_platform_ca():
    pem = public_certificates(os.environ.get("ROCKET_PLATFORM_CA_FILE"))
    if pem is None:
        raise HTTPException(status_code=404, detail="Not found")
    return Response(content=pem, media_type="application/x-x509-ca-cert", headers=HEADERS)
