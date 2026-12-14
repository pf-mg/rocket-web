"""Property 3: a sanitized SVG executes nothing.

For every generated SVG (with script, foreignObject, on* attributes, external
or javascript: href and xlink:href, style with an external url( and entities), the
output of sanitize_svg contains none of those elements or attributes, and the function is
idempotent: sanitize_svg(sanitize_svg(x)) == sanitize_svg(x).

**Validates: Requirements 13.16**
"""
from __future__ import annotations

import importlib.util
import pathlib
import re
import xml.etree.ElementTree as ET

import pytest
from hypothesis import given, settings, strategies as st

pytest.importorskip("defusedxml")

ROOT = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "rocket_branding_prop_svg", ROOT / "backend" / "open_webui" / "utils" / "rocket_branding.py"
)
rb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rb)

NS = 'xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"'
FRAGMENT = re.compile(r"#[A-Za-z0-9_.:-]+")

BAD_ELEMENTS = st.sampled_from([
    "<script>alert(1)</script>",
    "<script/>",
    "<foreignObject><div>x</div></foreignObject>",
    "<iframe src='x'/>",
    "<image href='http://evil.test/a.png'/>",
    "<animate attributeName='href' to='javascript:alert(1)'/>",
    "<set attributeName='onload' to='alert(1)'/>",
    "<a href='javascript:alert(1)'><rect width='1' height='1'/></a>",
    "<!-- <script>alert(1)</script> -->",
    "<?xml-stylesheet href='http://evil.test/x.css'?>",
    "<g><script>alert(1)</script><rect width='1' height='1'/></g>",
])
BAD_HREFS = st.sampled_from([
    "http://evil.test/x", "https://evil.test/x", "//evil.test/x",
    "javascript:alert(1)", "JaVaScRiPt:alert(1)", "data:text/html,<script>1</script>",
    "file:///etc/passwd", "#ok", "#a b",
])
BAD_STYLES = st.sampled_from([
    "fill:url(http://evil.test/x)", "fill: URL( 'https://evil.test/x' )",
    "background:url(javascript:alert(1))", "@import url(http://evil.test/x.css)",
    "fill:red", "fill:url(#g)", "behavior:url(x.htc)", "width:expression(alert(1))",
    "fill:red;stroke:url(//evil.test)",
])
EVENT_ATTRS = st.sampled_from([
    "onload", "onclick", "onerror", "onmouseover", "onfocus", "OnLoad", "ONCLICK",
])
SAFE_ELEMENTS = st.sampled_from([
    "<rect width='10' height='10'/>", "<circle cx='5' cy='5' r='4'/>",
    "<path d='M0 0L10 10'/>", "<text x='1' y='2'>Rocket &amp; Co</text>",
    "<defs><linearGradient id='g'><stop offset='0' stop-color='#fff'/></linearGradient></defs>",
])


@st.composite
def hostile_svg(draw) -> bytes:
    parts = []
    for _ in range(draw(st.integers(0, 4))):
        kind = draw(st.sampled_from(["bad_el", "event", "href", "xhref", "style", "safe", "use"]))
        if kind == "bad_el":
            parts.append(draw(BAD_ELEMENTS))
        elif kind == "event":
            parts.append(f"<rect width='5' height='5' {draw(EVENT_ATTRS)}='alert(1)'/>")
        elif kind == "href":
            parts.append(f"<use href=\"{draw(BAD_HREFS)}\"/>")
        elif kind == "xhref":
            parts.append(f"<use xlink:href=\"{draw(BAD_HREFS)}\"/>")
        elif kind == "style":
            css = draw(BAD_STYLES)
            if draw(st.booleans()):
                parts.append(f"<rect width='5' height='5' style=\"{css}\"/>")
            else:
                parts.append(f"<style>{css}</style>")
        elif kind == "use":
            parts.append(f"<linearGradient id='h' href=\"{draw(BAD_HREFS)}\"/>")
        else:
            parts.append(draw(SAFE_ELEMENTS))
    root_attrs = draw(st.sampled_from(["", " onload='alert(1)'", " xlink:href='http://evil.test'",
                                       " style='fill:url(http://evil.test)'"]))
    prefix = draw(st.sampled_from(["", "<!DOCTYPE svg [<!ENTITY x 'y'>]>",
                                   "<!DOCTYPE svg [<!ENTITY x SYSTEM 'file:///etc/passwd'>]>"]))
    return f"{prefix}<svg {NS} viewBox='0 0 100 50'{root_attrs}>{''.join(parts)}</svg>".encode()


def _assert_harmless(out: bytes) -> None:
    text = out.decode("utf-8")
    assert "<!DOCTYPE" not in text and "<!ENTITY" not in text and "<!--" not in text
    assert "<?" not in text
    assert "javascript:" not in text.lower()
    root = ET.fromstring(out)
    for el in root.iter():
        local = el.tag.rpartition("}")[2].lower()
        assert local not in {"script", "foreignobject", "iframe", "image", "a", "animate", "set"}
        for name, value in el.attrib.items():
            lname = name.rpartition("}")[2].lower()
            assert not lname.startswith("on"), (name, value)
            if lname == "href":
                assert FRAGMENT.fullmatch(value), (name, value)
            if lname == "style":
                _assert_css(value)
        if local == "style":
            _assert_css("".join(el.itertext()))


def _assert_css(css: str) -> None:
    low = css.lower()
    assert "@import" not in low and "expression(" not in low and "behavior" not in low
    for ref in re.findall(r"url\(\s*([^)]*)\)", css, flags=re.IGNORECASE):
        assert FRAGMENT.fullmatch(ref.strip().strip("'\"").strip()), ref


@settings(max_examples=300, deadline=None)
@given(hostile_svg())
def test_sanitized_svg_has_nothing_executable_and_is_idempotent(data: bytes):
    out = rb.sanitize_svg(data)
    if out is None:
        return  # refusing is safe (for example DOCTYPE/entities)
    _assert_harmless(out)
    assert rb.sanitize_svg(out) == out


def test_doctype_with_entities_is_rejected():
    data = f"<!DOCTYPE svg [<!ENTITY x 'y'>]><svg {NS}><text>&x;</text></svg>".encode()
    assert rb.sanitize_svg(data) is None


def test_safe_svg_is_preserved():
    out = rb.sanitize_svg(f"<svg {NS} viewBox='0 0 10 10'><rect width='10' height='10' fill='#fff'/></svg>".encode())
    assert out is not None and b"<ns0:" not in out and b"rect" in out
