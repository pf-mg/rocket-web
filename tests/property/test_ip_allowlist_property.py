"""Feature: rocket-web, Property 16: IP_Allowlist decide acesso por pertencimento a faixa CIDR
For the SSO return path (/oauth/*/callback), with the feature on, a request is
allowed iff the client IP belongs to at least one configured CIDR range. Invalid
configuration or client IP fails closed. With the feature off, or on other
paths, nothing is blocked.
The pure functions are loaded straight from the module file (no open_webui
package import needed; the module only depends on the stdlib).
**Validates: Requirements 13.7, 13.8**
"""
import importlib.util
import ipaddress
from pathlib import Path

from hypothesis import assume, given, settings, strategies as st

_SRC = (
    Path(__file__).resolve().parents[2]
    / "backend" / "open_webui" / "utils" / "rocket_ip_allowlist.py"
)
_spec = importlib.util.spec_from_file_location("rocket_ip_allowlist_under_test", _SRC)
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)

SETTINGS = settings(max_examples=200, deadline=None)

ipv4_addr = st.integers(0, 2**32 - 1).map(ipaddress.IPv4Address)
ipv6_addr = st.integers(0, 2**128 - 1).map(ipaddress.IPv6Address)
any_addr = st.one_of(ipv4_addr, ipv6_addr)


@st.composite
def networks(draw):
    if draw(st.booleans()):
        addr, bits = draw(ipv4_addr), draw(st.integers(0, 32))
    else:
        addr, bits = draw(ipv6_addr), draw(st.integers(0, 128))
    return ipaddress.ip_network(f"{addr}/{bits}", strict=False)


net_lists = st.lists(networks(), min_size=0, max_size=5)
callback_paths = st.from_regex(r"/oauth/[A-Za-z0-9_-]{1,12}/(login/)?callback/?", fullmatch=True)


def _expected(addr, nets):
    return any(addr.version == n.version and addr in n for n in nets)


@SETTINGS
@given(addr=any_addr, nets=net_lists)
def test_membership_matches_cidr(addr, nets):
    assert mod.is_ip_allowed(str(addr), nets) == _expected(addr, nets)


@SETTINGS
@given(net=networks(), data=st.data())
def test_ip_inside_range_allowed_outside_denied(net, data):
    inside = data.draw(
        st.integers(int(net.network_address), int(net.broadcast_address)).map(
            lambda i: ipaddress.ip_address(i) if net.version == 4 else ipaddress.IPv6Address(i)
        )
    )
    # IPv4-mapped IPv6 addresses are deliberately treated as IPv4 (see
    # test_ipv4_mapped_ipv6_treated_as_ipv4), so they are not "inside" an IPv6 range.
    assume(not (inside.version == 6 and inside.ipv4_mapped is not None))
    assert mod.is_ip_allowed(str(inside), [net]) is True
    outside_pool = ipv4_addr if net.version == 4 else ipv6_addr
    outside = data.draw(outside_pool.filter(lambda a: a not in net))
    assert mod.is_ip_allowed(str(outside), [net]) is False


@SETTINGS
@given(addr=any_addr)
def test_empty_ranges_deny_everything(addr):
    assert mod.is_ip_allowed(str(addr), []) is False


@SETTINGS
@given(nets=net_lists, junk=st.one_of(st.none(), st.text(max_size=20)))
def test_invalid_or_missing_client_ip_denied(nets, junk):
    try:
        ipaddress.ip_address((junk or "").strip())
        return  # happens to be a valid IP; not this property
    except ValueError:
        pass
    assert mod.is_ip_allowed(junk, nets) is False


@SETTINGS
@given(nets=net_lists)
def test_parse_ranges_roundtrip(nets):
    raw = ", ".join(str(n) for n in nets)
    assert mod.parse_ranges(raw) == nets


@SETTINGS
@given(bad=st.text(alphabet="abcxyz!/ ", min_size=1, max_size=10).filter(
    lambda s: s.strip() != ""), nets=net_lists)
def test_invalid_config_raises_and_empty_ranges_fail_closed(bad, nets):
    raw = ",".join([str(n) for n in nets] + [bad])
    try:
        parsed = mod.parse_ranges(raw)
    except ValueError:
        # Middleware turns this into an empty list: every callback denied.
        assert mod.should_block("/oauth/oidc/callback", "10.0.0.1", True, []) is True
    else:
        # Only possible if `bad` happened to be a valid CIDR.
        assert len(parsed) == len(nets) + 1


@SETTINGS
@given(path=callback_paths, addr=any_addr, nets=net_lists)
def test_enabled_callback_blocked_iff_not_in_range(path, addr, nets):
    assert mod.should_block(path, str(addr), True, nets) == (not _expected(addr, nets))


@SETTINGS
@given(path=st.text(max_size=40), addr=any_addr, nets=net_lists)
def test_feature_off_never_blocks(path, addr, nets):
    assert mod.should_block(path, str(addr), False, nets) is False


@SETTINGS
@given(
    path=st.text(max_size=40).filter(lambda p: not mod.is_callback_path(p)),
    addr=st.one_of(any_addr.map(str), st.none()),
    nets=net_lists,
)
def test_non_callback_paths_never_blocked(path, addr, nets):
    assert mod.should_block(path, addr, True, nets) is False


@SETTINGS
@given(path=callback_paths, nets=net_lists)
def test_enabled_callback_without_client_ip_blocked(path, nets):
    assert mod.should_block(path, None, True, nets) is True


@SETTINGS
@given(v4=ipv4_addr, nets=net_lists)
def test_ipv4_mapped_ipv6_treated_as_ipv4(v4, nets):
    mapped = f"::ffff:{v4}"
    assert mod.is_ip_allowed(mapped, nets) == _expected(v4, nets)
