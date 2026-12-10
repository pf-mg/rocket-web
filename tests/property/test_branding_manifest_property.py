"""Property 4: manifesto inválido nunca derruba o loader.
Para qualquer texto usado como `branding.json` (JSON inválido, tipos errados,
campos extras, textos longos demais), `parse_manifest` não levanta exceção.
Cada campo válido é preservado e cada campo inválido assume o padrão (None, {}).
**Validates: Requirements 13.17**
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import re

from hypothesis import given, settings, strategies as st

ROOT = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "rocket_branding_prop_manifest", ROOT / "backend" / "open_webui" / "utils" / "rocket_branding.py"
)
rb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rb)

# Cores com contraste conhecido (>= 4,5:1 contra o texto do tema) e abaixo dele.
GOOD_LIGHT = ["#f0c040", "#ffffff", "#cccccc", "#9ad0ff"]
GOOD_DARK = ["#1a3a6b", "#0b5c3a", "#7a1f1f", "#000000"]
BAD_LIGHT = ["#1a3a6b", "#000000", "#333333"]
BAD_DARK = ["#ffffff", "#f0c040", "#f5f1e8"]

PLAIN = st.text(alphabet=st.characters(whitelist_categories=("Lu", "Ll"), max_codepoint=0x17F), min_size=1, max_size=20)
JSON_VALUES = st.recursive(
    st.none() | st.booleans() | st.integers() | st.floats(allow_nan=False) | st.text(max_size=30),
    lambda c: st.lists(c, max_size=4) | st.dictionaries(st.text(max_size=8), c, max_size=4),
    max_leaves=10,
)
FIELD_NAMES = st.sampled_from(["display_name", "accent_light", "accent_dark", "alt", "extra"])


def _valid_hex(color: str) -> bool:
    return bool(re.fullmatch(r"#[0-9a-fA-F]{6}", color))


@settings(max_examples=200, deadline=None)
@given(st.one_of(st.binary(max_size=300), st.text(max_size=300), st.none(), st.integers(), st.lists(st.integers())))
def test_arbitrary_input_never_raises(raw):
    m = rb.parse_manifest(raw)
    assert isinstance(m, rb.Manifest)
    for accent in (m.accent_light, m.accent_dark):
        assert accent is None or _valid_hex(accent)
    assert isinstance(m.alt, dict)


@settings(max_examples=200, deadline=None)
@given(st.dictionaries(FIELD_NAMES, JSON_VALUES, max_size=5))
def test_wrong_types_never_raise_and_keep_defaults(data):
    m = rb.parse_manifest(json.dumps(data), {"a.webp"})
    if not isinstance(data.get("display_name"), str):
        assert m.display_name is None
    if not isinstance(data.get("accent_light"), str):
        assert m.accent_light is None
    if not isinstance(data.get("accent_dark"), str):
        assert m.accent_dark is None
    if not isinstance(data.get("alt"), dict):
        assert m.alt == {}
    if m.display_name is not None:
        assert 0 < len(m.display_name) <= rb.MAX_DISPLAY_NAME


@settings(max_examples=100, deadline=None)
@given(
    name=st.one_of(PLAIN.map(lambda s: s[:60]), st.text(alphabet="abcdef", min_size=61, max_size=200), st.integers()),
    light=st.sampled_from(GOOD_LIGHT + BAD_LIGHT + ["red", "#12345", "#gggggg"]),
    dark=st.sampled_from(GOOD_DARK + BAD_DARK + ["#12345g", ""]),
    alt_text=st.one_of(PLAIN, st.text(alphabet="abcdef", min_size=201, max_size=300), st.just("<b>x</b>")),
    extra=st.dictionaries(st.text(min_size=1, max_size=6).filter(
        lambda k: k not in ("display_name", "accent_light", "accent_dark", "alt")), JSON_VALUES, max_size=3),
)
def test_each_field_is_judged_independently(name, light, dark, alt_text, extra):
    data = {"display_name": name, "accent_light": light, "accent_dark": dark,
            "alt": {"a.webp": alt_text}, **extra}
    m = rb.parse_manifest(json.dumps(data), {"a.webp"})

    name_ok = isinstance(name, str) and 0 < len(name.strip()) <= 60
    assert m.display_name == (name.strip() if name_ok else None)
    assert m.accent_light == (light if light in GOOD_LIGHT else None)
    assert m.accent_dark == (dark if dark in GOOD_DARK else None)
    alt_ok = isinstance(alt_text, str) and 0 < len(alt_text.strip()) <= 200 and "<" not in alt_text
    assert m.alt == ({"a.webp": alt_text.strip()} if alt_ok else {})


@settings(max_examples=50, deadline=None)
@given(st.text(min_size=1, max_size=100))
def test_oversized_manifest_gives_defaults(pad):
    raw = json.dumps({"display_name": "Org", "pad": pad * (rb.MAX_MANIFEST_BYTES // len(pad.encode()) + 2)})
    assert len(raw.encode()) > rb.MAX_MANIFEST_BYTES
    assert rb.parse_manifest(raw) == rb.Manifest()


