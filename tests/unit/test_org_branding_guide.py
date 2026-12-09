"""docs/org-branding.md must state every limit of the loader, so doc and code cannot drift."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GUIDE = (ROOT / "docs" / "org-branding.md").read_text(encoding="utf-8")

_spec = importlib.util.spec_from_file_location(
    "rocket_branding_guide_mod", ROOT / "backend" / "open_webui" / "utils" / "rocket_branding.py"
)
rb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rb)


def _mib(n: int) -> str:
    return f"{n // (1024 * 1024)} MiB"


def _kib(n: int) -> str:
    return f"{n // 1024} KiB"


def test_guide_states_every_limit():
    expected = [
        _mib(rb.MAX_LOGO_RASTER_BYTES),
        str(rb.MAX_LOGO_RASTER_BYTES),
        str(rb.MIN_LOGO_DIM),
        str(rb.MAX_LOGO_INPUT_DIM),
        f"{rb.MAX_LOGO_RASTER_PIXELS // 1_000_000} milhões de pixels",
        f"{rb.MAX_LOGO_OUT[0]} × {rb.MAX_LOGO_OUT[1]}",
        _kib(rb.MAX_SVG_BYTES),
        str(rb.MAX_SVG_BYTES),
        str(rb.MAX_SVG_NODES),
        str(rb.MAX_SVG_DIM),
        _mib(rb.MAX_INPUT_BYTES),
        str(rb.MAX_INPUT_BYTES),
        f"{rb.MAX_INPUT_PIXELS // 1_000_000} milhões de pixels",
        f"{rb.MAX_WIDTH} × {rb.MAX_HEIGHT}",
        f"no máximo {rb.MAX_SLIDES}",
        _kib(rb.MAX_MANIFEST_BYTES),
        str(rb.MAX_MANIFEST_BYTES),
        f"{rb.MAX_DISPLAY_NAME} caracteres",
        f"{rb.MAX_ALT} caracteres",
        "4,5:1",
        rb.THEME_TEXT["light"],
        rb.THEME_TEXT["dark"],
        rb.DEFAULT_SLIDE_ALT,
    ]
    missing = [e for e in expected if e not in GUIDE]
    assert missing == []


def test_guide_mentions_every_required_file_name():
    names = [rb.MANIFEST_NAME, "slides/", "ROCKET_ORG_BRANDING_DIR", "org-branding-sample",
             "/api/v1/rocket/branding", "docker compose up -d --force-recreate app", "scripts/dev.ps1"]
    for kind in rb.LOGO_KINDS:
        names.append(kind)
        names.extend(rb.LOGO_SUFFIXES)
    names.extend(sorted(rb.ALLOWED_SUFFIXES))
    missing = [n for n in names if n not in GUIDE]
    assert missing == []


def test_guide_has_no_real_organization_names():
    assert "Organização Exemplo" in GUIDE
