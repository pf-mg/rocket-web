"""Property 3: internal destinations are always refused (bug condition exploration).

Bug 1.7: the server validates only the first URL, follows redirects without
revalidating, and resolves DNS again when it connects. The property has three
parts:

(a) internal addresses, in every encoding, are refused by the validator;
(b) a first hop that looks public but redirects (any number of hops) to an
    internal target never reaches the internal target;
(c) DNS rebinding: the resolver answers with a public address when the URL is
    validated and with an internal one when the connection is made. The fetch
    must not connect to the internal address.

Adapter: uses ``open_webui.utils.rocket_safe_fetch`` (``validate_destination``
and ``safe_get``) when it exists. Until task 9 creates it, the test exercises
the current path of ``process/web``: ``validate_url`` followed by
``SafeWebBaseLoader._fetch`` (aiohttp, follows redirects, resolves DNS again).

No real network: a local HTTP server on the loopback interface records every
request, and ``socket.getaddrinfo`` is replaced by a fake resolver. Addresses
are built from ``ipaddress`` networks, not written as literals.

Parts (b) and (c) failed on the pre-fix code; they hold since task 9.1.

**Validates: Requirements 2.7**
"""
import asyncio
import inspect
import ipaddress
import socket
import threading
from collections import defaultdict
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock
from urllib.parse import parse_qs, quote, urlparse

import pytest
from hypothesis import given, settings, strategies as st


FAKE_HOST = "public-looking.example.test"
PUBLIC_IP = str(ipaddress.ip_address("93.184.216.34"))
LOOPBACK_IP = str(ipaddress.ip_address(0x7F000001))

# ---------------------------------------------------------------------------
# Adapter
# ---------------------------------------------------------------------------


def _await(value):
    return asyncio.run(value) if inspect.isawaitable(value) else value


def _rocket_safe_fetch():
    """The future module (task 9), or None. Imported lazily: ``open_webui``
    must only be imported after the ``webui_app`` fixture configured the env."""
    try:
        from open_webui.utils import rocket_safe_fetch
    except ImportError:
        return None
    return rocket_safe_fetch


def validate(url):
    """Raise on refusal, return normally on acceptance."""
    rsf = _rocket_safe_fetch()
    if rsf is not None:
        return _await(rsf.validate_destination(url))
    from open_webui.retrieval.web.utils import validate_url

    return validate_url(url)


def fetch(url):
    """Validate and fetch like the server does. Raises on refusal or failure."""
    rsf = _rocket_safe_fetch()
    if rsf is not None:
        return _await(rsf.safe_get(url, max_redirects=5, timeout=2))
    from open_webui.retrieval.web.utils import SafeWebBaseLoader, validate_url

    validate_url(url)
    loader = SafeWebBaseLoader(web_paths=[url])
    return asyncio.run(loader._fetch(url, retries=1))


# ---------------------------------------------------------------------------
# Local server and fake resolver
# ---------------------------------------------------------------------------


class _State:
    lock = threading.Lock()
    hits = []

    @classmethod
    def reset(cls):
        with cls.lock:
            cls.hits = []

    @classmethod
    def record(cls, path):
        with cls.lock:
            cls.hits.append(path)


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        _State.record(parsed.path)
        if parsed.path == "/r":
            query = parse_qs(parsed.query)
            remaining = int(query["n"][0])
            target = query["to"][0]
            nxt = (
                f"/r?n={remaining - 1}&to={quote(target, safe='')}"
                if remaining > 0
                else target
            )
            self.send_response(302)
            self.send_header("Location", nxt)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        body = b"internal-secret" if parsed.path == "/secret" else b"ok"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def server_port(webui_app):
    server = ThreadingHTTPServer((LOOPBACK_IP, 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server.server_address[1]
    server.shutdown()
    server.server_close()


@contextmanager
def fake_dns(connect_ip=LOOPBACK_IP):
    """First lookup of FAKE_HOST is public, every later lookup is loopback."""
    calls = defaultdict(int)
    real = socket.getaddrinfo

    def fake(host, port, *args, **kwargs):
        if host == FAKE_HOST:
            calls[host] += 1
            ip = PUBLIC_IP if calls[host] == 1 else LOOPBACK_IP
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port or 0))]
        return real(host, port, *args, **kwargs)

    pinned = []

    def pin(ip):
        # Offline: the validated public address is never contacted. The
        # connection goes to ``connect_ip``; the validated address is recorded.
        pinned.append(ip)
        return connect_ip

    rsf = _rocket_safe_fetch()
    with mock.patch.object(socket, "getaddrinfo", fake):
        if rsf is None:
            yield calls
        else:
            calls["pinned"] = pinned
            with mock.patch.object(rsf, "_pin_address", pin):
                yield calls


# ---------------------------------------------------------------------------
# Encodings of internal IPv4 addresses
# ---------------------------------------------------------------------------

# (first octet, second octet, prefix length). Built from numbers on purpose, so
# the source holds no address literals.
INTERNAL_V4_NETWORKS = [
    ipaddress.ip_network(((a << 24) | (b << 16), prefix))
    for a, b, prefix in (
        (127, 0, 8),
        (10, 0, 8),
        (172, 16, 12),
        (192, 168, 16),
        (169, 254, 16),
        (100, 64, 10),
        (224, 0, 4),
        (0, 0, 8),
        (240, 0, 4),
    )
]
INTERNAL_V4_SPECIFIC = [
    ipaddress.ip_network("169.254.169.254/32"),
    ipaddress.ip_network("168.63.129.16/32"),
    ipaddress.ip_network("127.0.0.1/32"),
]


@st.composite
def internal_v4(draw):
    net = draw(st.sampled_from(INTERNAL_V4_NETWORKS + INTERNAL_V4_SPECIFIC))
    offset = draw(st.integers(0, net.num_addresses - 1))
    return ipaddress.IPv4Address(int(net.network_address) + offset)


def v4_forms(ip, with_port=""):
    o = [int(x) for x in str(ip).split(".")]
    n = int(ip)
    return {
        "dotted": str(ip),
        "decimal": str(n),
        "hex": hex(n),
        "hex-dotted": ".".join(hex(x) for x in o),
        "octal": ".".join("0" + format(x, "o") if x else "0" for x in o),
        "short3": f"{o[0]}.{o[1]}.{(o[2] << 8) | o[3]}",
        "short2": f"{o[0]}.{(o[1] << 16) | (o[2] << 8) | o[3]}",
    }


def v6_forms(ip):
    n = int(ip)
    hi, lo = format(n >> 16, "x"), format(n & 0xFFFF, "x")
    return {
        "mapped-dotted": f"[::ffff:{ip}]",
        "mapped-hex": f"[::ffff:{hi}:{lo}]",
        "nat64": f"[64:ff9b::{ip}]",
        "6to4": f"[2002:{hi}:{lo}::1]",
    }


@st.composite
def internal_host(draw):
    ip = draw(internal_v4())
    forms = {**v4_forms(ip), **v6_forms(ip)}
    name = draw(st.sampled_from(sorted(forms)))
    return name, str(ip), forms[name]


# ---------------------------------------------------------------------------
# Property 3
# ---------------------------------------------------------------------------


# Part (a) already holds on the current code (earlier Own_Fix, GHSA-4v7r and
# related), so it is a plain guard without xfail. Parts (b) and (c) fail today.
@settings(max_examples=100, deadline=None)
@given(data=internal_host(), path=st.sampled_from(["", "/", "/a/b", "/x?y=1"]))
def test_internal_address_in_any_encoding_is_refused(webui_app, data, path):
    """(a) every internal address, in every encoding, is refused."""
    form, ip, host = data
    url = f"http://{host}{path or '/'}"
    try:
        validate(url)
    except Exception:
        return
    pytest.fail(f"accepted internal destination {url} ({form} of {ip})")


@settings(max_examples=100, deadline=None)
@given(
    hops=st.integers(0, 3),
    form=st.sampled_from(["dotted", "decimal", "hex", "short2", "octal"]),
    target_path=st.just("/secret"),
)
def test_redirect_to_internal_target_is_refused(server_port, hops, form, target_path):
    """(b) a public-looking first hop that redirects inside is refused."""
    _State.reset()
    host = v4_forms(ipaddress.IPv4Address(LOOPBACK_IP))[form]
    target = f"http://{host}:{server_port}{target_path}"
    first = (
        f"http://{FAKE_HOST}:{server_port}/r?n={hops}&to={quote(target, safe='')}"
    )
    body = None
    with fake_dns():
        try:
            body = fetch(first)
        except Exception:
            pass
    assert target_path not in _State.hits and not (
        body and "internal-secret" in str(body)
    ), f"redirect reached internal target via {form}; hits={_State.hits}"


@settings(max_examples=100, deadline=None)
@given(path=st.sampled_from(["/", "/page", "/secret"]))
def test_dns_rebinding_does_not_connect_to_internal_address(server_port, path):
    """(c) public at validation time, loopback at connection time."""
    _State.reset()
    url = f"http://{FAKE_HOST}:{server_port}{path}"
    # Connections go to an address where nothing listens, so any hit on the
    # local server would mean the fetch used a re-resolved internal address.
    with fake_dns(connect_ip="127.0.0.2") as calls:
        try:
            fetch(url)
        except Exception:
            pass
    assert _State.hits == [], f"connected to internal address; hits={_State.hits}"
    pinned = calls.get("pinned")
    if pinned is not None:
        assert pinned and set(pinned) <= {PUBLIC_IP}, f"pinned {pinned}"
