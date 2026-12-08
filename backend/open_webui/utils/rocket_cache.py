"""Contained file serving for /cache (GHSA-j2c8 hardening)."""

import mimetypes
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse

# Types a browser would execute or render as a document: always a download.
_ATTACHMENT_TYPES = {
    "text/html",
    "application/xhtml+xml",
    "image/svg+xml",
    "text/xml",
    "application/xml",
}


def resolve_cache_path(cache_dir: Path, rel_path: str) -> Optional[Path]:
    """Return the resolved file for ``rel_path`` only if it is a regular file
    that lives inside ``cache_dir`` once symlinks/junctions are resolved."""
    if not rel_path or "\x00" in rel_path or "\\" in rel_path:
        return None
    root = Path(cache_dir).resolve()
    try:
        resolved = (root / rel_path).resolve()
    except (OSError, ValueError, RuntimeError):
        return None
    if resolved == root or not resolved.is_relative_to(root):
        return None
    if not resolved.is_file():
        return None
    return resolved


def build_cache_router(cache_dir: Path) -> APIRouter:
    router = APIRouter()

    @router.api_route("/{path:path}", methods=["GET", "HEAD"])
    async def serve_cache(path: str, request: Request):
        target = resolve_cache_path(cache_dir, path)
        if target is None:
            raise HTTPException(status_code=404, detail="Not Found")

        media_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        headers = {"X-Content-Type-Options": "nosniff"}
        if media_type in _ATTACHMENT_TYPES:
            headers["Content-Disposition"] = "attachment"
            media_type = "application/octet-stream"
        return FileResponse(target, media_type=media_type, headers=headers)

    return router
