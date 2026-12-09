"""Optional organization branding (Org_Branding): welcome-screen slides and logos.

The administrator drops photos in ``<ROCKET_ORG_BRANDING_DIR>/slides``. They are
never part of the repository. At first use each file is validated (real
JPEG/PNG/WebP by content, size and pixel limits), rotated by its EXIF tag,
stripped of metadata, resized to fit MAX_WIDTH x MAX_HEIGHT and re-encoded as
WebP into a private cache. Only the cached copies are served, under
content-hash names, so the browser can cache them forever.

Logos (``logo-light`` and ``logo-dark`` in the Org_Branding root, as SVG, PNG or
WebP) follow the same rules. Raster logos keep transparency. SVG logos are parsed
with defusedxml (DOCTYPE and entities are rejected) and rebuilt from an allowlist
of elements and attributes by ``sanitize_svg``; scripts, ``foreignObject``,
event attributes, external references and non-local ``url()`` never survive.
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
import threading
from pathlib import Path
from typing import List, NamedTuple, Optional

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

# Logo limits (documented in docs/org-branding.md and docs/svelte5-migration.md).
LOGO_KINDS = ("logo-light", "logo-dark")
LOGO_SUFFIXES = (".svg", ".png", ".webp")
MAX_LOGO_RASTER_BYTES = 5 * 1024 * 1024
MAX_LOGO_RASTER_PIXELS = 16_000_000
MIN_LOGO_DIM = 32
MAX_LOGO_INPUT_DIM = 4096
MAX_LOGO_OUT = (1024, 512)
LOGO_WEBP_QUALITY = 90
MAX_SVG_BYTES = 256 * 1024
MAX_SVG_NODES = 5000
MAX_SVG_DIM = 10000
LOGO_NAME = re.compile(r"^logo-(light|dark)-[0-9a-f]{16}\.(svg|webp)$")


def source_dir() -> Optional[Path]:
    value = os.environ.get("ROCKET_ORG_BRANDING_DIR", "").strip()
    if not value:
        return None
    path = Path(value) / "slides"
    return path if path.is_dir() else None


def root_dir() -> Optional[Path]:
    value = os.environ.get("ROCKET_ORG_BRANDING_DIR", "").strip()
    if not value:
        return None
    path = Path(value)
    return path if path.is_dir() else None


def candidate_files(directory: Path) -> List[Path]:
    files = [
        p for p in sorted(directory.iterdir(), key=lambda p: p.name.lower())
        if p.is_file() and not p.is_symlink() and p.suffix.lower() in ALLOWED_SUFFIXES
    ]
    return files[:MAX_SLIDES]


def process_image(
    data: bytes,
    *,
    formats=None,
    keep_alpha: bool = False,
    max_size=(MAX_WIDTH, MAX_HEIGHT),
    min_size=(1, 1),
) -> Optional[bytes]:
    """WebP bytes for a valid image, or None when the input is rejected."""
    from io import BytesIO

    from PIL import Image, ImageOps

    if not data or len(data) > MAX_INPUT_BYTES:
        return None
    Image.MAX_IMAGE_PIXELS = MAX_INPUT_PIXELS
    try:
        with Image.open(BytesIO(data)) as probe:
            if probe.format not in (formats or ALLOWED_FORMATS):
                return None
            probe.verify()
        with Image.open(BytesIO(data)) as img:
            if img.width * img.height > MAX_INPUT_PIXELS:
                return None
            if img.width < min_size[0] or img.height < min_size[1]:
                return None
            img = ImageOps.exif_transpose(img)
            img = img.convert("RGBA" if keep_alpha else "RGB")
            img.thumbnail(max_size, Image.LANCZOS)
            out = BytesIO()
            quality = LOGO_WEBP_QUALITY if keep_alpha else WEBP_QUALITY
            img.save(out, format="WEBP", quality=quality, method=6)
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


# ---------------------------------------------------------------- SVG logos

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"

_TEXT_ELEMENTS = {"text", "tspan", "title", "desc", "style"}
_SVG_ELEMENTS = {
    "svg", "g", "defs", "path", "rect", "circle", "ellipse", "line", "polyline",
    "polygon", "text", "tspan", "title", "desc", "lineargradient", "radialgradient",
    "stop", "clippath", "mask", "symbol", "use", "style",
}
_COMMON_ATTRS = {
    "id", "class", "transform", "fill", "fill-opacity", "fill-rule", "stroke",
    "stroke-width", "stroke-opacity", "stroke-linecap", "stroke-linejoin",
    "stroke-miterlimit", "stroke-dasharray", "stroke-dashoffset", "opacity",
    "clip-path", "clip-rule", "mask", "style", "display", "visibility",
    "color", "stop-color", "stop-opacity", "offset",
}
_FONT_ATTRS = {"x", "y", "dx", "dy", "font-family", "font-size", "font-weight",
               "font-style", "text-anchor", "letter-spacing", "dominant-baseline"}
_ELEMENT_ATTRS = {
    "svg": {"width", "height", "viewbox", "preserveaspectratio", "version", "x", "y"},
    "path": {"d", "pathlength"},
    "rect": {"x", "y", "width", "height", "rx", "ry"},
    "circle": {"cx", "cy", "r"},
    "ellipse": {"cx", "cy", "rx", "ry"},
    "line": {"x1", "y1", "x2", "y2"},
    "polyline": {"points"},
    "polygon": {"points"},
    "text": _FONT_ATTRS,
    "tspan": _FONT_ATTRS,
    "lineargradient": {"x1", "y1", "x2", "y2", "gradientunits", "gradienttransform",
                       "spreadmethod", "href"},
    "radialgradient": {"cx", "cy", "r", "fx", "fy", "gradientunits",
                       "gradienttransform", "spreadmethod", "href"},
    "clippath": {"clippathunits"},
    "mask": {"x", "y", "width", "height", "maskunits", "maskcontentunits"},
    "symbol": {"viewbox", "preserveaspectratio", "x", "y", "width", "height"},
    "use": {"x", "y", "width", "height", "href"},
    "style": {"type"},
}
_FRAGMENT = re.compile(r"#[A-Za-z0-9_.:-]+")
_URL_FUNC = re.compile(r"url\(\s*([^)]*)\)", re.IGNORECASE)
_BAD_CSS = re.compile(r"@import|expression\s*\(|javascript:|behavior\s*:|-moz-binding|<|&", re.IGNORECASE)
_PLAIN_LEN = re.compile(r"^\s*([0-9]*\.?[0-9]+)\s*(px)?\s*$")


def _safe_css(value: str) -> bool:
    """True when a CSS or presentation value has no import, script or non-local url()."""
    if _BAD_CSS.search(value):
        return False
    for ref in _URL_FUNC.findall(value):
        ref = ref.strip().strip("'\"").strip()
        if not _FRAGMENT.fullmatch(ref):
            return False
    return True


def _split_tag(tag):
    if not isinstance(tag, str) or not tag.startswith("{"):
        return None
    ns, _, local = tag[1:].partition("}")
    return ns, local


def _dimension_ok(root) -> bool:
    for attr in ("width", "height"):
        raw = root.get(attr)
        if raw is None:
            continue
        m = _PLAIN_LEN.match(raw)
        if m and float(m.group(1)) > MAX_SVG_DIM:
            return False
    vb = root.get("viewBox")
    if vb is not None:
        try:
            parts = [float(x) for x in re.split(r"[\s,]+", vb.strip())]
        except ValueError:
            return False
        if len(parts) != 4 or parts[2] <= 0 or parts[3] <= 0:
            return False
        if parts[2] > MAX_SVG_DIM or parts[3] > MAX_SVG_DIM:
            return False
    return True


def _clean_attrs(src, key: str) -> dict:
    allowed = _COMMON_ATTRS | _ELEMENT_ATTRS.get(key, set())
    attrs = {}
    for name, value in src.attrib.items():
        if name.startswith("{"):
            ns, _, local = name[1:].partition("}")
            if not (ns == XLINK_NS and local == "href"):
                continue
            lname, out_name = "href", name
        else:
            lname, out_name = name.lower(), name
        if lname.startswith("on") or lname not in allowed:
            continue
        if lname == "href":
            if not _FRAGMENT.fullmatch(value.strip()):
                continue
            value = value.strip()
        elif not _safe_css(value):
            continue
        attrs[out_name] = value
    return attrs


def sanitize_svg(data: bytes) -> Optional[bytes]:
    """Rebuild an SVG from an allowlist, or return None when it must be rejected.

    Rejected outright: oversized input, malformed XML, DOCTYPE or entities, a
    root that is not ``<svg>`` in the SVG namespace, too many nodes, absurd
    dimensions. Everything else not on the allowlist is dropped silently
    (comments and processing instructions never reach the output).
    """
    import xml.etree.ElementTree as ET

    if not data or len(data) > MAX_SVG_BYTES:
        return None
    try:
        from defusedxml import ElementTree as safe_et

        root = safe_et.fromstring(data, forbid_dtd=True)
    except Exception:  # malformed, DTD, entities
        return None
    if _split_tag(root.tag) != (SVG_NS, "svg"):
        return None
    if sum(1 for _ in root.iter()) > MAX_SVG_NODES or not _dimension_ok(root):
        return None

    def clean(src, parent):
        parts = _split_tag(src.tag)
        if parts is None or parts[0] != SVG_NS:
            return None
        local = parts[1]
        key = local.lower()
        if key not in _SVG_ELEMENTS:
            return None
        attrs = _clean_attrs(src, key)
        if key == "use" and not any(k == "href" or k.endswith("}href") for k in attrs):
            return None
        if key == "style" and not _safe_css("".join(src.itertext())):
            return None
        tag = f"{{{SVG_NS}}}{local}"
        el = ET.SubElement(parent, tag, attrs) if parent is not None else ET.Element(tag, attrs)
        if key in _TEXT_ELEMENTS:
            el.text = src.text
        for child in src:
            made = clean(child, el)
            if made is not None and key in {"text", "tspan"}:
                made.tail = child.tail
        return el

    new_root = clean(root, None)
    if new_root is None:
        return None
    ET.register_namespace("", SVG_NS)
    ET.register_namespace("xlink", XLINK_NS)
    return ET.tostring(new_root, encoding="utf-8")


# ------------------------------------------------------------------- logos


class Valid(NamedTuple):
    data: bytes
    suffix: str  # ".svg" or ".webp" (what is served)
    media_type: str


class Invalid(NamedTuple):
    reason: str


def classify_file(path: Path):
    """Validate one logo candidate by content, size and dimensions: Valid or Invalid."""
    suffix = path.suffix.lower()
    if suffix not in LOGO_SUFFIXES:
        return Invalid("unsupported extension")
    if path.is_symlink() or not path.is_file():
        return Invalid("not a regular file")
    try:
        limit = MAX_SVG_BYTES if suffix == ".svg" else MAX_LOGO_RASTER_BYTES
        if path.stat().st_size > limit:
            return Invalid("file too large")
        data = path.read_bytes()
    except OSError:
        return Invalid("unreadable")
    if suffix == ".svg":
        clean = sanitize_svg(data)
        if clean is None:
            return Invalid("invalid or unsafe SVG")
        return Valid(clean, ".svg", "image/svg+xml")
    expected = "PNG" if suffix == ".png" else "WEBP"
    try:
        from io import BytesIO

        from PIL import Image

        Image.MAX_IMAGE_PIXELS = MAX_LOGO_RASTER_PIXELS
        with Image.open(BytesIO(data)) as probe:
            if probe.format != expected:
                return Invalid("content does not match extension")
            if max(probe.size) > MAX_LOGO_INPUT_DIM:
                return Invalid("dimensions too large")
    except Exception:
        return Invalid("not a valid image")
    webp = process_image(
        data, formats={expected}, keep_alpha=True,
        max_size=MAX_LOGO_OUT, min_size=(MIN_LOGO_DIM, MIN_LOGO_DIM),
    )
    if webp is None:
        return Invalid("image rejected (dimensions or corrupt)")
    return Valid(webp, ".webp", "image/webp")


def build_logo_cache(root: Path, cache: Path) -> dict:
    """Return ``{"light": name|None, "dark": name|None}`` and fill ``cache``.

    For each theme the first valid file among ``.svg``, ``.png``, ``.webp`` wins.
    """
    cache.mkdir(parents=True, exist_ok=True)
    result = {"light": None, "dark": None}
    files = {p.name.lower(): p for p in root.iterdir()} if root.is_dir() else {}
    for kind in LOGO_KINDS:
        variant = kind.split("-")[1]
        for suffix in LOGO_SUFFIXES:
            f = files.get(kind + suffix)
            if f is None:
                continue
            verdict = classify_file(f)
            if isinstance(verdict, Invalid):
                log.warning("org-branding: ignored logo %s (%s)", f.name, verdict.reason)
                continue
            name = f"{kind}-{hashlib.sha256(verdict.data).hexdigest()[:16]}{verdict.suffix}"
            target = cache / name
            if not target.exists():
                target.write_bytes(verdict.data)
            result[variant] = name
            break
    keep = {v for v in result.values() if v}
    for old in list(cache.glob("logo-*")):
        if old.name not in keep:
            old.unlink(missing_ok=True)
    return result


_lock = threading.Lock()
_slides: Optional[List[str]] = None
_logos: Optional[dict] = None


def slides(cache: Path) -> List[str]:
    """Served slide names, processed once per process (restart to pick up changes)."""
    global _slides
    with _lock:
        if _slides is None:
            src = source_dir()
            _slides = build_cache(src, cache) if src else []
            log.info("org-branding: %d slide(s) available", len(_slides))
        return list(_slides)


def logos(cache: Path) -> dict:
    """Served logo names per theme, processed once per process."""
    global _logos
    with _lock:
        if _logos is None:
            root = root_dir()
            try:
                _logos = build_logo_cache(root, cache) if root else {"light": None, "dark": None}
            except OSError as exc:
                log.warning("org-branding: logos unavailable (%s)", type(exc).__name__)
                _logos = {"light": None, "dark": None}
        return dict(_logos)
