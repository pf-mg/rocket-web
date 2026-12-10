"""Property 5: cor de destaque só passa com contraste suficiente.
Para qualquer cor `#rrggbb`, `accent_ok` aceita a cor para um tema se e somente se
a razão de contraste WCAG 2.1 com o texto do tema é de pelo menos 4,5:1, segundo um
modelo de referência independente neste teste. `parse_manifest` segue o mesmo critério.
**Validates: Requirements 13.18**
"""
from __future__ import annotations

import importlib.util
import json
import pathlib

from hypothesis import given, settings, strategies as st

ROOT = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "rocket_branding_prop_contrast", ROOT / "backend" / "open_webui" / "utils" / "rocket_branding.py"
)
rb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rb)

TEXT = {"light": "#1A1B1E", "dark": "#F5F1E8"}
THEMES = st.sampled_from(["light", "dark"])
COLORS = st.tuples(*[st.integers(0, 255)] * 3).map(lambda t: "#%02x%02x%02x" % t)
# Cores perto do limite 4,5:1: tons de cinza e matizes variados.
GRAYS = st.integers(0, 255).map(lambda v: "#%02x%02x%02x" % (v, v, v))


def _lin(v: int) -> float:
    c = v / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _ref_ratio(a: str, b: str) -> float:
    def lum(h):
        r, g, bl = (int(h[i:i + 2], 16) for i in (1, 3, 5))
        return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(bl)

    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _near_threshold(ratio: float) -> bool:
    # Os dois usam constantes de corte sRGB distintas (0.03928 e 0.04045); só
    # a diferença de arredondamento muito perto de 4,5 pode divergir.
    return abs(ratio - 4.5) < 1e-3


@settings(max_examples=500, deadline=None)
@given(color=st.one_of(COLORS, GRAYS), theme=THEMES)
def test_accent_accepted_iff_contrast_at_least_4_5(color, theme):
    ratio = _ref_ratio(color, TEXT[theme])
    if _near_threshold(ratio):
        return
    assert rb.accent_ok(color, theme) == (ratio >= 4.5)


@settings(max_examples=300, deadline=None)
@given(color=st.one_of(COLORS, GRAYS), theme=THEMES)
def test_contrast_ratio_matches_reference(color, theme):
    assert abs(rb.contrast_ratio(color, TEXT[theme]) - _ref_ratio(color, TEXT[theme])) < 1e-6


@settings(max_examples=300, deadline=None)
@given(light=st.one_of(COLORS, GRAYS), dark=st.one_of(COLORS, GRAYS))
def test_manifest_keeps_accent_only_with_enough_contrast(light, dark):
    m = rb.parse_manifest(json.dumps({"accent_light": light, "accent_dark": dark}))
    for theme, color, got in (("light", light, m.accent_light), ("dark", dark, m.accent_dark)):
        ratio = _ref_ratio(color, TEXT[theme])
        if _near_threshold(ratio):
            continue
        assert got == (color.lower() if ratio >= 4.5 else None)


@settings(max_examples=200, deadline=None)
@given(color=st.one_of(st.text(max_size=12), st.integers(), st.none()), theme=st.one_of(THEMES, st.text(max_size=6)))
def test_malformed_color_or_theme_is_rejected(color, theme):
    valid = isinstance(color, str) and rb.ACCENT_COLOR.match(color) and theme in TEXT
    if not valid:
        assert rb.accent_ok(color, theme) is False


def test_known_boundaries():
    assert rb.accent_ok("#ffffff", "dark") is False
    assert rb.accent_ok("#000000", "dark") is True
    assert rb.accent_ok("#ffffff", "light") is True
    assert rb.accent_ok("#000000", "light") is False
    assert rb.MIN_CONTRAST == 4.5 and {k: v.upper() for k, v in rb.THEME_TEXT.items()} == {k: v.upper() for k, v in TEXT.items()}
