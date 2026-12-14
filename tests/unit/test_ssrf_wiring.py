"""Task 9.2: the user-supplied URL paths go through the safe client.

GHSA-c6xv, GHSA-rh5x, GHSA-jrfp, GHSA-82r6, GHSA-h6x2, GHSA-qg3f (new) and
GHSA-4v7r, GHSA-8w7q, GHSA-34r3 (completed).

No real network: a local HTTP server on loopback records every request, a fake
resolver makes ``FAKE_HOST`` look public, and ``_pin_address`` sends the pinned
connection to the local server.

**Validates: Requirements 2.7**
"""

import asyncio
import ipaddress
import socket
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock
from urllib.parse import quote

import pytest

FAKE_HOST = "public-looking.example.test"
PUBLIC_IP = str(ipaddress.ip_address("93.184.216.34"))
LOOPBACK_IP = str(ipaddress.ip_address(0x7F000001))

HITS: list = []
_LOCK = threading.Lock()


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?", 1)[0]
        with _LOCK:
            HITS.append(path)
        if path == "/r":
            target = self.path.split("to=", 1)[1]
            from urllib.parse import unquote

            self.send_response(302)
            self.send_header("Location", unquote(target))
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if path == "/img.png":
            body, ctype = b"\x89PNG\r\n\x1a\nxxxx", "image/png"
        else:
            body, ctype = (
                b"internal-secret" if path == "/secret" else b"<html>ok</html>",
                "text/html",
            )
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def port(webui_app):
    server = ThreadingHTTPServer((LOOPBACK_IP, 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server.server_address[1]
    server.shutdown()
    server.server_close()


@contextmanager
def offline_public_host():
    from open_webui.utils import rocket_safe_fetch as rsf

    real = socket.getaddrinfo

    def fake(host, p, *args, **kwargs):
        if host == FAKE_HOST:
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (PUBLIC_IP, p or 0))]
        return real(host, p, *args, **kwargs)

    with mock.patch.object(socket, "getaddrinfo", fake), mock.patch.object(
        rsf, "_pin_address", lambda ip: LOOPBACK_IP
    ):
        yield


def _redirect_url(port, target_path="/secret"):
    target = f"http://{LOOPBACK_IP}:{port}{target_path}"
    return f"http://{FAKE_HOST}:{port}/r?to={quote(target, safe='')}"


def test_process_web_redirect_to_internal_target_is_400_and_never_fetched(
    client, user_a, port
):
    """GHSA-c6xv / GHSA-rh5x: the redirect hop is revalidated."""
    HITS.clear()
    with offline_public_host():
        r = client.post(
            "/api/v1/retrieval/process/web",
            json={"url": _redirect_url(port)},
            headers=user_a.headers,
        )
    assert r.status_code == 400, r.text
    assert "/secret" not in HITS


@pytest.mark.parametrize(
    "url",
    [
        "http://169.254.169.254/latest/meta-data/",
        "http://127.0.0.1:1/",
        "http://2130706433/",
        "file:///etc/passwd",
    ],
)
@pytest.mark.parametrize("route", ["web", "youtube"])
def test_process_url_routes_refuse_internal_destinations_with_generic_message(
    client, user_a, route, url
):
    r = client.post(
        f"/api/v1/retrieval/process/{route}",
        json={"url": url},
        headers=user_a.headers,
    )
    assert r.status_code == 400
    assert "URL not allowed" in r.text
    assert url not in r.text


def test_web_loader_fetch_follows_public_page_and_blocks_redirect(webui_app, port):
    from open_webui.retrieval.web.utils import SafeWebBaseLoader
    from open_webui.utils.rocket_safe_fetch import UnsafeURLError

    HITS.clear()
    loader = SafeWebBaseLoader(web_paths=[f"http://{FAKE_HOST}:{port}/page"])
    with offline_public_host():
        text = asyncio.run(loader._fetch(f"http://{FAKE_HOST}:{port}/page", retries=1))
        assert "ok" in text
        with pytest.raises(UnsafeURLError):
            asyncio.run(loader._fetch(_redirect_url(port), retries=1))
    assert "/secret" not in HITS


def test_image_url_download_uses_safe_client(webui_app, port):
    """GHSA-c6xv: remote image URLs (image generation) are not fetched blindly."""
    from open_webui.routers.images import load_url_image_data

    HITS.clear()
    with offline_public_host():
        ok = load_url_image_data(f"http://{FAKE_HOST}:{port}/img.png")
        assert ok is not None and ok[1] == "image/png"
        assert load_url_image_data(_redirect_url(port)) is None
        assert load_url_image_data("http://169.254.169.254/x.png") is None

        # Also works when called from inside a running event loop.
        async def inside_loop():
            return load_url_image_data(f"http://{FAKE_HOST}:{port}/img.png")

        assert asyncio.run(inside_loop()) is not None
    assert "/secret" not in HITS


def test_playwright_route_guard_aborts_internal_requests(webui_app):
    from open_webui.retrieval.web.utils import _sync_route_guard

    class Req:
        def __init__(self, url):
            self.url = url

    class Route:
        def __init__(self):
            self.action = None

        def continue_(self):
            self.action = "continue"

        def abort(self):
            self.action = "abort"

    with offline_public_host():
        for url, expected in [
            (f"http://{FAKE_HOST}/a", "continue"),
            ("data:text/plain,hi", "continue"),
            ("http://169.254.169.254/", "abort"),
            ("http://127.0.0.1:8080/x", "abort"),
            ("http://[::ffff:a00:1]/", "abort"),
        ]:
            route = Route()
            _sync_route_guard(route, Req(url))
            assert route.action == expected, url


def test_safe_requests_checks_destination_before_ssl_probe(webui_app):
    """The certificate check (a raw socket connect) is preceded by validation."""
    from open_webui.retrieval.web.utils import URLProcessingMixin

    class L(URLProcessingMixin):
        verify_ssl = True

        def _verify_ssl_cert(self, url):  # would connect: must not be reached
            raise AssertionError("connected before validation")

    with pytest.raises(ValueError):
        L()._safe_process_url_sync("https://169.254.169.254/")


def test_filtered_results_compare_whole_labels(webui_app):
    """GHSA-qg3f: ``example.com`` does not cover look-alike hosts."""
    from open_webui.retrieval.web.main import get_filtered_results

    results = [
        {"url": "https://example.com/a"},
        {"url": "https://www.example.com/b"},
        {"url": "https://notexample.com/c"},
        {"url": "https://example.com.evil.net/d"},
        {"url": "https://evil.net/?u=example.com"},
        {"url": "https://" + "example.com" + "\x40evil.net/e"},
    ]
    kept = [r["url"] for r in get_filtered_results(results, ["example.com"])]
    assert kept == ["https://example.com/a", "https://www.example.com/b"]
