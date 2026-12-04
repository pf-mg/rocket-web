"""Optional organization branding (Org_Branding): welcome-screen slides.

The administrator drops photos in ``<ROCKET_ORG_BRANDING_DIR>/slides``. They are
never part of the repository. At first use each file is validated (real
JPEG/PNG/WebP by content, size and pixel limits), rotated by its EXIF tag,
stripped of metadata, resized to fit MAX_WIDTH x MAX_HEIGHT and re-encoded as
WebP into a private cache. Only the cached copies are served, under
content-hash names, so the browser can cache them forever.
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
import threading
from pathlib import Path
from typing import List, Optional

log = logging.getLogger(__name__)

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
ALLOWED_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}
MAX_INPUT_BYTES = 25 * 1024 * 1024
MAX_INPUT_PIXELS = 60_000_000
MAX_SLIDES = 10
MAX_WIDTH = 1920
MAX_HEIGHT = 1200
WEBP_QUALITY = 78
SLIDE_NAME = re.compile(r"^[0-9a-f]{16}\.webp$")


def source_dir() -> Optional[Path]:
    value = os.environ.get("ROCKET_ORG_BRANDING_DIR", "").strip()
    if not value:
        return None
    path = Path(value) / "slides"
    return path if path.is_dir() else None


def candidate_files(directory: Path) -> List[Path]:
    files = [
        p for p in sorted(directory.iterdir(), key=lambda p: p.name.lower())
        if p.is_file() and not p.is_symlink() and p.suffix.lower() in ALLOWED_SUFFIXES
    ]
    return files[:MAX_SLIDES]


def process_image(data: bytes) -> Optional[bytes]:
    """WebP bytes for a valid photo, or None when the input is rejected."""
    from io import BytesIO

    from PIL import Image, ImageOps

    if not data or len(data) > MAX_INPUT_BYTES:
        return None
    Image.MAX_IMAGE_PIXELS = MAX_INPUT_PIXELS
    try:
        with Image.open(BytesIO(data)) as probe:
            if probe.format not in ALLOWED_FORMATS:
                return None
            probe.verify()
        with Image.open(BytesIO(data)) as img:
            if img.width * img.height > MAX_INPUT_PIXELS:
                return None
            img = ImageOps.exif_transpose(img)
            img = img.convert("RGB")
            img.thumbnail((MAX_WIDTH, MAX_HEIGHT), Image.LANCZOS)
            out = BytesIO()
            img.save(out, format="WEBP", quality=WEBP_QUALITY, method=6)
            return out.getvalue()
    except Exception as exc:  # corrupt, truncated, decompression bomb, unsupported
        log.warning("org-branding: image rejected (%s)", type(exc).__name__)
        return None


def build_cache(src: Path, cache: Path) -> List[str]:
    """Process every candidate in ``src`` into ``cache``; return served names in order."""
    cache.mkdir(parents=True, exist_ok=True)
    names: List[str] = []
    for f in candidate_files(src):
        try:
            data = f.read_bytes() if f.stat().st_size <= MAX_INPUT_BYTES else b""
        except OSError:
            data = b""
        webp = process_image(data)
        if webp is None:
            log.warning("org-branding: ignored slide %s", f.name)
            continue
        name = hashlib.sha256(webp).hexdigest()[:16] + ".webp"
        target = cache / name
        if not target.exists():
            target.write_bytes(webp)
        if name not in names:
            names.append(name)
    for old in cache.glob("*.webp"):
        if old.name not in names:
            old.unlink(missing_ok=True)
    return names


_lock = threading.Lock()
_slides: Optional[List[str]] = None


def slides(cache: Path) -> List[str]:
    """Served slide names, processed once per process (restart to pick up changes)."""
    global _slides
    with _lock:
        if _slides is None:
            src = source_dir()
            _slides = build_cache(src, cache) if src else []
            log.info("org-branding: %d slide(s) available", len(_slides))
        return list(_slides)
