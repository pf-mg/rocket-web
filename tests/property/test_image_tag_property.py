"""Feature: rocket-web, Property 11: Tag da imagem segue o formato contratado

**Validates: Requirements 8.1**
"""
import importlib.util
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "image_tag.py"
_spec = importlib.util.spec_from_file_location("image_tag", SCRIPT)
image_tag = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(image_tag)

_num = st.integers(min_value=0, max_value=10**6)
_ident = st.from_regex(r"[0-9A-Za-z]{1,10}", fullmatch=True)


@st.composite
def valid_versions(draw):
    core = f"{draw(_num)}.{draw(_num)}.{draw(_num)}"
    if draw(st.booleans()):
        parts = draw(st.lists(_ident, min_size=1, max_size=3))
        seps = [draw(st.sampled_from([".", "-"])) for _ in parts[1:]]
        pre = parts[0] + "".join(s + p for s, p in zip(seps, parts[1:]))
        core += "-" + pre
    return core


@settings(max_examples=100, deadline=None)
@given(valid_versions())
def test_valid_semver_gives_exact_format(version):
    assert image_tag.compute_tag(version) == f"rocket-web:{version}-owui0.6.5"


@settings(max_examples=100, deadline=None)
@given(valid_versions(), st.text(max_size=12).filter(lambda s: s != "0.6.5"))
def test_wrong_base_version_raises(version, base):
    with pytest.raises(ValueError):
        image_tag.compute_tag(version, base)


_invalid = st.one_of(
    st.just(""),
    st.just("1.2"),
    st.just("v1.2.3"),
    st.just("01.2.3"),
    st.just("1.2.3+build"),
    st.just("1.2.3 "),
    st.just("1.2.3-"),
    st.integers().map(lambda n: n),
    st.none(),
    st.text(alphabet=" \t:/@_", min_size=1, max_size=10),
)


@settings(max_examples=100, deadline=None)
@given(_invalid)
def test_invalid_versions_raise(version):
    with pytest.raises(ValueError):
        image_tag.compute_tag(version)
