"""Unit tests for open_webui.utils.rocket_safe_fetch (hardening task 9.1).

Offline: a loopback HTTP server stands in for the remote site, a stub resolver
makes the fake host look public, and ``_pin_address`` sends the connection to
the loopback server.
"""
import asyncio
import gzip
import ipaddress
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

import importlib.util
import pathlib
import sys

_spec = importlib.util.spec_from_file_location(
    "rocket_safe_fetch_under_test",
    pathlib.Path(__file__).resolve().parents[2]
    / "backend/open_webui/utils/rocket_safe_fetch.py",
)
rsf = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = rsf
_spec.loader.exec_module(rsf)

PUBLIC = str(ipaddress.ip_address("93.184.216.34"))
LOOP = str(ipaddress.ip_address(0x7F000001))
HOST = "site.example.test"
resolver = lambda h: [PUBLIC]  # noqa: E731


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        p = self.path
        if p.startswith("/loop/"):
            n = int(p.split("/")[2])
            self.send_response(302)
            self.send_header("Location", f"/loop/{n + 1}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if p == "/bomb":
            body = gzip.compress(b"\0" * (5 * 1024 * 1024))
            self.send_response(200)
            self.send_header("Content-Encoding", "gzip")
        elif p == "/big":
            body = b"x" * 5000
            self.send_response(200)
        elif p == "/host":
            body = self.headers.get("Host", "").encode()
            self.send_response(200)
        else:
            body = b"ok"
            self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


@pytest.fixture(scope="module")
def port():
    s = ThreadingHTTPServer((LOOP, 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s.server_address[1]
    s.shutdown()
    s.server_close()


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(rsf, "_pin_address", lambda ip: LOOP)


def get(url, **kw):
    return asyncio.run(rsf.safe_get(url, resolver=resolver, **kw))


def test_fetch_ok_and_host_header_keeps_original_name(port):
    r = get(f"http://{HOST}:{port}/host", timeout=5)
    assert r.status == 200 and r.content == f"{HOST}:{port}".encode()


def test_redirect_limit(port):
    with pytest.raises(rsf.UnsafeURLError):
        get(f"http://{HOST}:{port}/loop/0", max_redirects=3, timeout=5)


def test_max_bytes_plain(port):
    with pytest.raises(rsf.UnsafeURLError):
        get(f"http://{HOST}:{port}/big", max_bytes=1000, timeout=5)


def test_max_bytes_applies_after_decompression(port):
    with pytest.raises(rsf.UnsafeURLError):
        get(f"http://{HOST}:{port}/bomb", max_bytes=100_000, timeout=5)


@pytest.mark.parametrize(
    "url",
    ["file:///etc/passwd", "ftp://a.example.test/x", "gopher://a.example.test/", "javascript:alert(1)", ""],
)
def test_non_http_schemes_refused(url):
    with pytest.raises(rsf.UnsafeURLError):
        rsf.validate_destination(url, resolver=resolver)


@pytest.mark.parametrize("userinfo", ["user@", "user:pw@", ":pw@"])
def test_credentials_in_url_refused(userinfo):
    with pytest.raises(rsf.UnsafeURLError):
        rsf.validate_destination(f"http://{userinfo}{HOST}/", resolver=resolver)


def test_any_internal_address_among_resolved_refuses():
    with pytest.raises(rsf.UnsafeURLError):
        rsf.validate_destination(f"http://{HOST}/", resolver=lambda h: [PUBLIC, LOOP])


def test_host_allowed_examples():
    f = ["example.com", "!bad.example.com"]
    assert rsf.host_allowed("https://u:p@a.example.com:8080/x?y=1", f)
    assert not rsf.host_allowed("https://notexample.com/", f)
    assert not rsf.host_allowed("https://example.com.evil.net/", f)
    assert not rsf.host_allowed("https://x.bad.example.com/", f)
    assert rsf.host_allowed("https://anything.org/", [])
