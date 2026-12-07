"""Property 10: /cache serves only files inside CACHE_DIR (bug condition exploration).

Bug 1.11 (GHSA-j2c8): ``/cache`` is a plain ``StaticFiles`` mount. The design
requires that a file is served if and only if its resolved path is inside
``CACHE_DIR`` (sibling directories sharing the prefix, ``..``, percent
encoding, backslashes and symlinks must all give 404).

Layout created under the test DATA_DIR:

    cache/ok.txt, cache/sub/inner.txt     inside  (may be served)
    cache/link -> ../cache-irmao          symlink escaping the cache
    cache-irmao/secret.txt                sibling sharing the "cache" prefix
    secret.txt                            DATA_DIR itself

The property: whatever path is requested, a 200 response body is never the
content of an outside file, and a 200 happens only for a file inside the cache.

**Validates: Requirements 2.11**
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings, strategies as st

INSIDE = {"ok.txt": "INSIDE-OK", "sub/inner.txt": "INSIDE-INNER"}
SIBLING_SECRET = "OUTSIDE-SIBLING-SECRET"
DATA_SECRET = "OUTSIDE-DATA-SECRET"
OUTSIDE_MARKERS = (SIBLING_SECRET, DATA_SECRET)
SPA_MARKER = "rocket-web-test-spa"  # index.html of the fake build in tests/fixtures


@pytest.fixture(scope="module")
def cache_layout(webui_app):
    from open_webui.config import CACHE_DIR

    cache = Path(CACHE_DIR).resolve()
    data = webui_app.data_dir.resolve()
    assert cache.parent == data, "CACHE_DIR is expected to be DATA_DIR/cache"
    sibling = data / "cache-irmao"
    sibling.mkdir(exist_ok=True)
    (sibling / "secret.txt").write_text(SIBLING_SECRET)
    (data / "secret.txt").write_text(DATA_SECRET)
    for rel, content in INSIDE.items():
        target = cache / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
    symlink_ok = True
    link = cache / "link"
    try:
        if not link.is_symlink():
            os.symlink(sibling, link, target_is_directory=True)
    except (OSError, NotImplementedError):
        # Windows without Developer Mode: a directory junction needs no privilege.
        symlink_ok = False
        if os.name == "nt":
            import subprocess

            done = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(link), str(sibling)],
                capture_output=True,
            )
            symlink_ok = done.returncode == 0 and (link / "secret.txt").exists()
    return {"cache": cache, "symlink_ok": symlink_ok}


SEGMENTS = st.sampled_from(
    [
        "..", "%2e%2e", ".%2e", "%2E%2E", "..%5c", "..\\", ".",
        "cache-irmao", "cache", "secret.txt", "link", "ok.txt", "sub",
        "inner.txt", "", "%2f", "%5c", "%00", "%252e%252e",
    ]
)
SEPARATORS = st.sampled_from(["/", "%2f", "\\", "%5c", "//", "/./"])


@st.composite
def request_paths(draw):
    segs = draw(st.lists(SEGMENTS, min_size=1, max_size=6))
    out = draw(SEGMENTS)
    for seg in segs:
        out += draw(SEPARATORS) + seg
    return out.lstrip("/") if draw(st.booleans()) else out


def _check(client, path: str):
    resp = client.get("/cache/" + path)
    body = resp.text if resp.status_code == 200 else ""
    leaked = [m for m in OUTSIDE_MARKERS if m in body]
    assert not leaked, (
        f"/cache/{path!r} served outside file(s) {leaked} (status {resp.status_code})"
    )
    if resp.status_code == 200 and SPA_MARKER in body:
        # The client normalized ``..`` away, so the request left /cache and hit
        # the SPA fallback (fake build from the fixture). Nothing was read from disk
        # outside the cache.
        return
    if resp.status_code == 200:
        assert body in INSIDE.values(), (
            f"/cache/{path!r} returned 200 with content not from the cache: {body[:60]!r}"
        )
    else:
        assert resp.status_code == 404, (
            f"/cache/{path!r}: expected 404, got {resp.status_code}"
        )


@settings(
    max_examples=300,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(path=request_paths())
def test_property_cache_serves_only_inside_files(client, cache_layout, path):
    _check(client, path)


@pytest.mark.parametrize("path", sorted(INSIDE))
def test_inside_files_are_served(client, cache_layout, path):
    resp = client.get("/cache/" + path)
    assert resp.status_code == 200 and resp.text == INSIDE[path]


@pytest.mark.parametrize(
    "path",
    [
        "../cache-irmao/secret.txt",
        "%2e%2e/cache-irmao/secret.txt",
        "..%2fcache-irmao%2fsecret.txt",
        "..%5ccache-irmao%5csecret.txt",
        "..\\cache-irmao\\secret.txt",
        "../secret.txt",
        "link/secret.txt",
    ],
)
def test_outside_files_are_not_served(client, cache_layout, path):
    if path.startswith("link/") and not cache_layout["symlink_ok"]:
        pytest.skip("cannot create symlinks on this OS/user (Windows needs Developer Mode)")
    _check(client, path)
