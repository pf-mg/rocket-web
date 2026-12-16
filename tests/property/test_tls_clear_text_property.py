"""Clear text only on loopback or service names, Rocket Web helper.


``clear_text_allowed`` is true exactly for ``localhost``, loopback IPv4 and IPv6 addresses and the given
Docker service names.
"""
from __future__ import annotations

import importlib.util
import ipaddress
from pathlib import Path

from hypothesis import given, settings, strategies as st

_PATH = Path(__file__).resolve().parents[2] / "backend" / "open_webui" / "utils" / "rocket_tls.py"
_spec = importlib.util.spec_from_file_location("rocket_tls_property", _PATH)
_tls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_tls)
clear_text_allowed = _tls.clear_text_allowed

_LABEL = st.from_regex(r"[a-z][a-z0-9-]{0,10}[a-z0-9]", fullmatch=True)
_PORT = st.integers(min_value=1, max_value=65535)
_SCHEME = st.sampled_from(["http", "https", "ws", "wss"])

_loopback_host = st.one_of(
    st.integers(min_value=0, max_value=2**24 - 1).map(lambda n: str(ipaddress.IPv4Address((127 << 24) | n))),
    st.just("::1"),
    st.sampled_from(["localhost", "LOCALHOST", "LocalHost"]),
)
_remote_v4 = st.ip_addresses(v=4).filter(lambda a: not a.is_loopback).map(str)
_remote_v6 = (
    st.ip_addresses(v=6).filter(lambda a: not a.is_loopback and a.ipv4_mapped is None).map(str)
)
_remote_name = st.builds(lambda a, b: f"{a}.{b}", _LABEL, _LABEL).filter(lambda h: h.lower() != "localhost")
_remote_host = st.one_of(_remote_v4, _remote_v6, _remote_name)
_service_names = st.lists(_LABEL.filter(lambda n: n.lower() != "localhost"), max_size=5)


def _forms(host: str, port: int, scheme: str) -> list[str]:
    v6 = ":" in host
    bracketed = f"[{host}]" if v6 else host
    forms = [host, f"{scheme}://{bracketed}", f"{scheme}://{bracketed}:{port}/path?q=1"]
    if not v6:
        forms.append(f"{host}:{port}")
    return forms


@settings(max_examples=100, deadline=None)
@given(host=_loopback_host, port=_PORT, scheme=_SCHEME, services=_service_names)
def test_loopback_is_always_allowed(host, port, scheme, services):
    for form in _forms(host, port, scheme):
        assert clear_text_allowed(form, services), form


@settings(max_examples=100, deadline=None)
@given(host=_remote_host, port=_PORT, scheme=_SCHEME, services=_service_names)
def test_remote_host_is_refused_unless_a_service_name(host, port, scheme, services):
    for form in _forms(host, port, scheme):
        assert not clear_text_allowed(form, services), form


@settings(max_examples=100, deadline=None)
@given(
    service=_LABEL.filter(lambda n: n.lower() != "localhost"),
    others=_service_names,
    port=_PORT,
    scheme=st.sampled_from(["http", "ws"]),
    upper=st.booleans(),
)
def test_given_service_names_are_allowed_and_only_those(service, others, port, scheme, upper):
    written = service.upper() if upper else service
    for form in _forms(written, port, scheme):
        assert clear_text_allowed(form, [service, *others]), form
        if service.lower() not in {o.lower() for o in others}:
            assert not clear_text_allowed(form, others), form


@settings(max_examples=100, deadline=None)
@given(empty=st.sampled_from(["", "   ", "http://", "http:///path"]), services=_service_names)
def test_empty_host_is_refused(empty, services):
    assert not clear_text_allowed(empty, services)
