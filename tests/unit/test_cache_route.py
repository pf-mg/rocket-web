"""/cache contained route (GHSA-j2c8 hardening). **Validates: Requirements 2.11**"""
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from open_webui.utils.rocket_cache import build_cache_router, resolve_cache_path  # noqa: E402


@pytest.fixture()
def env(tmp_path):
    cache = tmp_path / "cache"
    sibling = tmp_path / "cache-irmao"
    (cache / "sub").mkdir(parents=True)
    sibling.mkdir()
    (cache / "ok.txt").write_text("INSIDE")
    (cache / "sub" / "p.html").write_text("<script>1</script>")
    (sibling / "secret.txt").write_text("SECRET")
    app = FastAPI()
    app.include_router(build_cache_router(cache), prefix="/cache")
    return cache, sibling, TestClient(app)


def test_inside_file_served(env):
    _, _, c = env
    r = c.get("/cache/ok.txt")
    assert r.status_code == 200 and r.text == "INSIDE"
    assert r.headers["x-content-type-options"] == "nosniff"
    assert c.head("/cache/ok.txt").status_code == 200


def test_html_is_attachment(env):
    _, _, c = env
    r = c.get("/cache/sub/p.html")
    assert r.status_code == 200
    assert r.headers["content-disposition"].startswith("attachment")
    assert r.headers["content-type"].startswith("application/octet-stream")


@pytest.mark.parametrize(
    "p",
    ["", "sub", "missing.txt", "..%2fcache-irmao%2fsecret.txt", "%2e%2e/cache-irmao/secret.txt",
     "..%5ccache-irmao%5csecret.txt"],
)
def test_not_served(env, p):
    _, _, c = env
    assert c.get("/cache/" + p).status_code == 404


def test_sibling_prefix_and_traversal_rejected(env):
    cache, _, _ = env
    assert resolve_cache_path(cache, "../cache-irmao/secret.txt") is None
    assert resolve_cache_path(cache, "../cache/ok.txt") is not None  # still inside
    assert resolve_cache_path(cache, "ok.txt\x00") is None
    assert resolve_cache_path(cache, "..\\cache-irmao\\secret.txt") is None


def test_link_escaping_cache_rejected(env):
    cache, sibling, c = env
    import os
    import subprocess

    link = cache / "link"
    try:
        os.symlink(sibling, link, target_is_directory=True)
    except (OSError, NotImplementedError):
        if os.name != "nt" or subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(sibling)], capture_output=True
        ).returncode != 0:
            pytest.skip("cannot create link")
    assert c.get("/cache/link/secret.txt").status_code == 404
