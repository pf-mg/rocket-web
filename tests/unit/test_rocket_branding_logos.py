"""Org_Branding logos: raster validation, SVG sanitization, serving headers."""
import importlib.util
import io
import pathlib
import re

import pytest

pytest.importorskip("PIL")
pytest.importorskip("defusedxml")
from PIL import Image  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "rocket_branding_logos", ROOT / "backend" / "open_webui" / "utils" / "rocket_branding.py"
)
rb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rb)

SVG_OK = (
    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 40" width="100" height="40">'
    b'<defs><linearGradient id="g"><stop offset="0" stop-color="#000"/></linearGradient></defs>'
    b'<rect width="100" height="40" fill="url(#g)"/><circle cx="20" cy="20" r="10"/></svg>'
)


def _wrap(inner: str) -> bytes:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'viewBox="0 0 10 10">{inner}</svg>'
    ).encode()


def _img(fmt, size=(200, 100), mode="RGBA"):
    buf = io.BytesIO()
    Image.new(mode, size, (10, 20, 30, 0)).save(buf, format=fmt)
    return buf.getvalue()


# ------------------------------------------------------------------ SVG


def test_valid_svg_survives():
    out = rb.sanitize_svg(SVG_OK)
    assert out is not None
    assert b"<rect" in out and b"url(#g)" in out and b"<circle" in out


@pytest.mark.parametrize(
    "inner",
    [
        "<script>alert(1)</script><rect width='1' height='1'/>",
        "<rect width='1' height='1' onload='alert(1)' onclick='x()'/>",
        "<foreignObject><div xmlns='http://www.w3.org/1999/xhtml'>x</div></foreignObject>",
        "<image href='http://evil.example/x.png'/>",
        "<use href='http://evil.example/a.svg#x'/>",
        "<use xlink:href='http://evil.example/a.svg#x'/>",
        "<a xlink:href='javascript:alert(1)'><rect width='1' height='1'/></a>",
        "<use xlink:href='data:image/svg+xml;base64,AAAA'/>",
        "<style>@import url(http://evil.example/a.css);</style><rect width='1' height='1'/>",
        "<style>rect{fill:url(http://evil.example/x)}</style><rect width='1' height='1'/>",
        "<rect width='1' height='1' style='fill:url(http://evil.example/x)'/>",
        "<rect width='1' height='1' fill='url(javascript:alert(1))'/>",
        "<animate attributeName='href' to='javascript:alert(1)'/>",
        "<set attributeName='onload' to='alert(1)'/>",
        "<!-- comment --><?pi data?><rect width='1' height='1'/>",
    ],
)
def test_svg_attacks_are_removed(inner):
    out = rb.sanitize_svg(_wrap(inner))
    if out is None:
        return  # rejecting outright is also safe
    low = out.lower()
    for bad in (b"script", b"foreignobject", b"onload", b"onclick", b"javascript:", b"evil.example",
                b"@import", b"data:", b"<image", b"<animate", b"<set", b"<!--", b"<?"):
        assert bad not in low, bad


def test_use_with_local_fragment_is_kept():
    out = rb.sanitize_svg(_wrap("<defs><path id='p' d='M0 0L1 1'/></defs><use href='#p'/>"))
    assert out is not None and b'href="#p"' in out


def test_use_with_external_ref_is_dropped_not_kept_empty():
    out = rb.sanitize_svg(_wrap("<use href='http://evil.example/a.svg#x'/><rect width='1' height='1'/>"))
    assert out is not None and b"<use" not in out and b"<rect" in out


def test_unknown_elements_and_attributes_are_dropped():
    out = rb.sanitize_svg(_wrap("<rect width='1' height='1' data-x='1' foo='bar'/><blink/>"))
    assert out is not None and b"foo" not in out and b"data-x" not in out and b"blink" not in out


def test_doctype_entity_bomb_is_rejected():
    bomb = (
        b'<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;&a;">]>'
        b'<svg xmlns="http://www.w3.org/2000/svg"><text>&b;</text></svg>'
    )
    assert rb.sanitize_svg(bomb) is None
    assert rb.sanitize_svg(b'<!DOCTYPE svg><svg xmlns="http://www.w3.org/2000/svg"/>') is None


def test_external_entity_is_rejected():
    xxe = (
        b'<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]>'
        b'<svg xmlns="http://www.w3.org/2000/svg"><text>&x;</text></svg>'
    )
    assert rb.sanitize_svg(xxe) is None


def test_huge_svg_is_rejected():
    big = b'<svg xmlns="http://www.w3.org/2000/svg">' + b"<g/>" * (rb.MAX_SVG_BYTES // 3) + b"</svg>"
    assert rb.sanitize_svg(big) is None


def test_too_many_nodes_rejected():
    many = b'<svg xmlns="http://www.w3.org/2000/svg">' + b"<g/>" * (rb.MAX_SVG_NODES + 1) + b"</svg>"
    assert len(many) < rb.MAX_SVG_BYTES
    assert rb.sanitize_svg(many) is None


@pytest.mark.parametrize(
    "data",
    [b"", b"not xml", b"<svg", b"<html xmlns='http://www.w3.org/1999/xhtml'/>", b"<svg/>",
     b'<svg xmlns="http://www.w3.org/2000/svg" width="99999" height="10"/>',
     b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 0 0"/>'],
)
def test_malformed_or_wrong_root_rejected(data):
    assert rb.sanitize_svg(data) is None


def test_sanitize_is_idempotent():
    once = rb.sanitize_svg(SVG_OK)
    assert rb.sanitize_svg(once) == once


# --------------------------------------------------------------- classify


def test_png_logo_keeps_alpha_and_becomes_webp(tmp_path):
    f = tmp_path / "logo-light.png"
    f.write_bytes(_img("PNG"))
    v = rb.classify_file(f)
    assert isinstance(v, rb.Valid) and v.suffix == ".webp" and v.media_type == "image/webp"
    im = Image.open(io.BytesIO(v.data))
    assert im.format == "WEBP" and "A" in im.mode


def test_webp_logo_valid(tmp_path):
    f = tmp_path / "logo-dark.webp"
    f.write_bytes(_img("WEBP"))
    assert isinstance(rb.classify_file(f), rb.Valid)


def test_large_raster_logo_is_downsized(tmp_path):
    f = tmp_path / "logo-light.png"
    f.write_bytes(_img("PNG", size=(3000, 1000)))
    v = rb.classify_file(f)
    im = Image.open(io.BytesIO(v.data))
    assert im.width <= rb.MAX_LOGO_OUT[0] and im.height <= rb.MAX_LOGO_OUT[1]


def test_extension_content_mismatch_rejected(tmp_path):
    f = tmp_path / "logo-light.png"
    f.write_bytes(_img("WEBP"))
    assert isinstance(rb.classify_file(f), rb.Invalid)
    g = tmp_path / "logo-dark.svg"
    g.write_bytes(_img("PNG"))
    assert isinstance(rb.classify_file(g), rb.Invalid)
    h = tmp_path / "logo-light.webp"
    h.write_bytes(SVG_OK)
    assert isinstance(rb.classify_file(h), rb.Invalid)


def test_tiny_and_oversized_dimensions_rejected(tmp_path):
    tiny = tmp_path / "logo-light.png"
    tiny.write_bytes(_img("PNG", size=(8, 8)))
    assert isinstance(rb.classify_file(tiny), rb.Invalid)
    huge = tmp_path / "logo-dark.png"
    huge.write_bytes(_img("PNG", size=(rb.MAX_LOGO_INPUT_DIM + 1, 40), mode="RGB"))
    assert isinstance(rb.classify_file(huge), rb.Invalid)


def test_oversized_files_rejected(tmp_path):
    s = tmp_path / "logo-light.svg"
    s.write_bytes(b" " * (rb.MAX_SVG_BYTES + 1))
    assert isinstance(rb.classify_file(s), rb.Invalid)


def test_corrupt_png_rejected(tmp_path):
    f = tmp_path / "logo-light.png"
    f.write_bytes(b"\x89PNG\r\n\x1a\n" + b"garbage")
    assert isinstance(rb.classify_file(f), rb.Invalid)


def test_unsupported_extension_rejected(tmp_path):
    f = tmp_path / "logo-light.gif"
    f.write_bytes(b"GIF89a")
    assert isinstance(rb.classify_file(f), rb.Invalid)


# ------------------------------------------------------------------ cache


def test_build_logo_cache_ignores_invalid_and_keeps_valid(tmp_path):
    root = tmp_path / "org"
    root.mkdir()
    (root / "logo-light.svg").write_bytes(b"<svg onload='x'")  # malformed
    (root / "logo-light.png").write_bytes(_img("PNG"))  # valid fallback
    (root / "logo-dark.svg").write_bytes(SVG_OK)
    cache = tmp_path / "cache"
    res = rb.build_logo_cache(root, cache)
    assert res["light"].endswith(".webp") and res["dark"].endswith(".svg")
    assert all(rb.LOGO_NAME.match(n) for n in res.values())
    assert {p.name for p in cache.iterdir()} == set(res.values())


def test_build_logo_cache_empty_dir(tmp_path):
    root = tmp_path / "org"
    root.mkdir()
    assert rb.build_logo_cache(root, tmp_path / "c") == {"light": None, "dark": None}


def test_stale_cache_files_are_removed(tmp_path):
    root = tmp_path / "org"
    root.mkdir()
    cache = tmp_path / "c"
    cache.mkdir()
    (cache / "logo-light-0000000000000000.svg").write_text("x")
    rb.build_logo_cache(root, cache)
    assert list(cache.iterdir()) == []


def test_logo_name_pattern_blocks_traversal():
    assert not rb.LOGO_NAME.match("../logo-light-0123456789abcdef.svg")
    assert rb.LOGO_NAME.match("logo-dark-0123456789abcdef.svg")


# ----------------------------------------------------------------- serving


def _client(monkeypatch, tmp_path):
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    import sys
    import types

    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    # The router only needs CACHE_DIR and the branding module; avoid importing the whole backend.
    pkg = types.ModuleType("open_webui")
    pkg.__path__ = []
    cfg = types.ModuleType("open_webui.config")
    cfg.CACHE_DIR = tmp_path / "cache"
    utils = types.ModuleType("open_webui.utils")
    utils.__path__ = []
    utils.rocket_branding = rb
    monkeypatch.setitem(sys.modules, "open_webui", pkg)
    monkeypatch.setitem(sys.modules, "open_webui.config", cfg)
    monkeypatch.setitem(sys.modules, "open_webui.utils", utils)
    spec = importlib.util.spec_from_file_location(
        "rocket_branding_router_under_test",
        ROOT / "backend" / "open_webui" / "routers" / "rocket_branding.py",
    )
    router_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(router_mod)
    root = tmp_path / "org"
    root.mkdir()
    (root / "logo-light.svg").write_bytes(SVG_OK)
    (root / "logo-dark.png").write_bytes(_img("PNG"))
    monkeypatch.setenv("ROCKET_ORG_BRANDING_DIR", str(root))
    monkeypatch.setattr(router_mod, "LOGOS_CACHE", tmp_path / "logos")
    monkeypatch.setattr(router_mod, "SLIDES_CACHE", tmp_path / "slides")
    monkeypatch.setattr(rb, "_logos", None)
    monkeypatch.setattr(rb, "_slides", None)
    monkeypatch.setattr(rb, "_manifest", None)
    app = FastAPI()
    app.include_router(router_mod.router, prefix="/api/v1/rocket")
    return TestClient(app)


def test_svg_served_with_safe_headers(monkeypatch, tmp_path):
    c = _client(monkeypatch, tmp_path)
    body = c.get("/api/v1/rocket/branding").json()
    light, dark = body["logos"]["light"], body["logos"]["dark"]
    assert light.startswith("/api/v1/rocket/branding/logos/") and dark.endswith(".webp")
    r = c.get(light)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("image/svg+xml")
    assert r.headers["content-security-policy"] == "default-src 'none'; style-src 'unsafe-inline'"
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["content-disposition"] == "inline"
    r2 = c.get(dark)
    assert r2.headers["content-type"] == "image/webp"


def test_unknown_logo_name_is_404(monkeypatch, tmp_path):
    c = _client(monkeypatch, tmp_path)
    assert c.get("/api/v1/rocket/branding/logos/logo-light-0123456789abcdef.svg").status_code == 404
    assert c.get("/api/v1/rocket/branding/logos/..%2fsecret").status_code in (404, 422)


def test_logo_urls_are_same_origin_relative(monkeypatch, tmp_path):
    c = _client(monkeypatch, tmp_path)
    body = c.get("/api/v1/rocket/branding").json()
    for url in body["logos"].values():
        assert re.match(r"^/api/v1/rocket/branding/logos/", url)


def test_no_branding_dir_gives_null_logos(monkeypatch, tmp_path):
    c = _client(monkeypatch, tmp_path)
    monkeypatch.delenv("ROCKET_ORG_BRANDING_DIR")
    rb._logos = None
    assert c.get("/api/v1/rocket/branding").json()["logos"] == {"light": None, "dark": None}
