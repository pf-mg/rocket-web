"""Org_Branding manifest (branding.json): field validation, accent contrast, endpoint shape."""

import importlib.util
import json
import logging
import pathlib
import re
import sys
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "rocket_branding_manifest_mod", ROOT / "backend" / "open_webui" / "utils" / "rocket_branding.py"
)
rb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rb)


def _m(obj, known=None):
    return rb.parse_manifest(json.dumps(obj), known)


def test_valid_manifest_roundtrip():
    m = _m({
        "display_name": "  Organização Exemplo ",
        "accent_light": "#F0C040",
        "accent_dark": "#1A3A6B",
        "alt": {"a.jpg": "Fachada", "logo-light.svg": "Logotipo"},
        "unknown": 1,
    }, {"a.jpg", "logo-light.svg"})
    assert m.display_name == "Organização Exemplo"
    assert m.accent_light == "#f0c040" and m.accent_dark == "#1a3a6b"
    assert m.alt == {"a.jpg": "Fachada", "logo-light.svg": "Logotipo"}


@pytest.mark.parametrize("raw", [b"", b"{", b"[]", b"null", b"\xff\xfe", "not json", b'"x"', b"[" * 100000])
def test_malformed_manifest_gives_defaults(raw, caplog):
    with caplog.at_level(logging.WARNING):
        assert rb.parse_manifest(raw) == rb.Manifest()
    assert "branding.json" in caplog.text


def test_none_and_wrong_type_give_defaults():
    assert rb.parse_manifest(None) == rb.Manifest()
    assert rb.parse_manifest(42) == rb.Manifest()


def test_oversized_manifest_ignored(caplog):
    raw = json.dumps({"display_name": "Ok", "pad": "x" * (rb.MAX_MANIFEST_BYTES + 1)})
    with caplog.at_level(logging.WARNING):
        assert rb.parse_manifest(raw) == rb.Manifest()
    assert "larger than" in caplog.text


@pytest.mark.parametrize("value", [
    "", "   ", 5, None, ["x"], "x" * 61, "Nome\x00", "Nome\nlinha", "Nome\u202e", "<b>Org</b>", "a &amp; b", "<script>alert(1)</script>",
])
def test_bad_display_name_is_null_and_rest_applies(value, caplog):
    with caplog.at_level(logging.WARNING):
        m = _m({"display_name": value, "accent_light": "#F0C040"})
    assert m.display_name is None
    assert m.accent_light == "#f0c040"
    assert "display_name" in caplog.text


def test_display_name_limit_is_inclusive():
    assert _m({"display_name": "x" * 60}).display_name == "x" * 60


def test_xss_looking_name_without_brackets_stays_plain_text():
    m = _m({"display_name": "javascript:alert(1) onerror=x"})
    assert m.display_name == "javascript:alert(1) onerror=x"  # inert: the UI renders text, never HTML


@pytest.mark.parametrize("color", ["red", "#fff", "#GGGGGG", "F0C040", "#F0C0400", 12, None, "#f0c040 ", "rgb(0,0,0)"])
def test_bad_accent_formats_ignored(color, caplog):
    with caplog.at_level(logging.WARNING):
        m = _m({"accent_light": color, "accent_dark": color, "display_name": "Org"})
    assert m.accent_light is None and m.accent_dark is None and m.display_name == "Org"
    assert "accent_light" in caplog.text


def test_low_contrast_accents_ignored(caplog):
    with caplog.at_level(logging.WARNING):
        # near-ink on the light theme, near-white on the dark theme: unreadable text
        m = _m({"accent_light": "#222222", "accent_dark": "#FFFFFF"})
    assert m.accent_light is None and m.accent_dark is None
    assert "contrast" in caplog.text


def test_one_bad_accent_keeps_the_other():
    m = _m({"accent_light": "#222222", "accent_dark": "#1A3A6B"})
    assert m.accent_light is None and m.accent_dark == "#1a3a6b"


def test_alt_non_object_ignored():
    assert _m({"alt": ["x"]}).alt == {}


def test_alt_for_unknown_files_and_bad_text_dropped():
    m = _m({"alt": {"a.jpg": "ok", "ghost.jpg": "no", "b.jpg": "x" * 201, "c.jpg": 3, "d.jpg": "<i>x</i>"}},
           {"a.jpg", "b.jpg", "c.jpg", "d.jpg"})
    assert m.alt == {"a.jpg": "ok"}


def test_alt_keys_unrestricted_without_known_files():
    assert _m({"alt": {"anything.png": "t"}}).alt == {"anything.png": "t"}


def test_contrast_reference_values():
    assert rb.contrast_ratio("#000000", "#FFFFFF") == pytest.approx(21.0)
    assert rb.contrast_ratio("#FFFFFF", "#FFFFFF") == pytest.approx(1.0)
    assert rb.contrast_ratio("#1A1B1E", "#F7F5F0") == pytest.approx(15.81, abs=0.02)
    assert rb.contrast_ratio("#0B0C0E", "#D4AF37") == pytest.approx(9.31, abs=0.02)


def test_accent_ok_threshold_and_inputs():
    assert rb.accent_ok("#F0C040", "light") and not rb.accent_ok("#222222", "light")
    assert rb.accent_ok("#1A3A6B", "dark") and not rb.accent_ok("#FFFFFF", "dark")
    assert not rb.accent_ok("#F0C040", "sepia") and not rb.accent_ok("bad", "light")
    assert not rb.accent_ok(None, "dark")


def test_theme_text_constants_match_css_tokens():
    css = (ROOT / "src" / "rocket-tokens.css").read_text(encoding="utf-8")

    def token(name):
        return re.search(rf"--{name}:\s*(#[0-9A-Fa-f]{{6}})", css).group(1).upper()

    assert rb.THEME_TEXT["light"] == token("color-ink-on-light")
    assert rb.THEME_TEXT["dark"] == token("color-warm-white")


def test_read_manifest_from_directory(tmp_path):
    assert rb.read_manifest(None) == rb.Manifest()
    assert rb.read_manifest(tmp_path) == rb.Manifest()
    (tmp_path / "branding.json").write_text('{"display_name": "Org"}', encoding="utf-8")
    assert rb.read_manifest(tmp_path).display_name == "Org"
    (tmp_path / "branding.json").write_bytes(b"x" * (rb.MAX_MANIFEST_BYTES + 1))
    assert rb.read_manifest(tmp_path) == rb.Manifest()


# ------------------------------------------------------------------ endpoint


def _client(monkeypatch, tmp_path, manifest=None, with_slides=True):
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from io import BytesIO

    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from PIL import Image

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
        "rocket_branding_router_manifest_test", ROOT / "backend" / "open_webui" / "routers" / "rocket_branding.py"
    )
    router_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(router_mod)
    root = tmp_path / "org"
    (root / "slides").mkdir(parents=True)
    if with_slides:
        for name, color in (("one.png", (200, 30, 30)), ("two.png", (30, 200, 30))):
            buf = BytesIO()
            Image.new("RGB", (64, 64), color).save(buf, "PNG")
            (root / "slides" / name).write_bytes(buf.getvalue())
    if manifest is not None:
        (root / "branding.json").write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setenv("ROCKET_ORG_BRANDING_DIR", str(root))
    monkeypatch.setattr(router_mod, "LOGOS_CACHE", tmp_path / "logos")
    monkeypatch.setattr(router_mod, "SLIDES_CACHE", tmp_path / "slides")
    for attr in ("_logos", "_slides", "_manifest"):
        monkeypatch.setattr(rb, attr, None)
    app = FastAPI()
    app.include_router(router_mod.router, prefix="/api/v1/rocket")
    return TestClient(app)


def test_endpoint_shape_with_manifest(monkeypatch, tmp_path):
    c = _client(monkeypatch, tmp_path, {
        "display_name": "Organização Exemplo",
        "accent_light": "#F0C040",
        "accent_dark": "#888888",
        "alt": {"one.png": "Primeira imagem", "ghost.png": "x"},
    })
    body = c.get("/api/v1/rocket/branding").json()
    assert set(body) == {"display_name", "accent", "logos", "slides"}
    assert body["display_name"] == "Organização Exemplo"
    assert body["accent"] == {"light": "#f0c040", "dark": None}
    assert body["logos"] == {"light": None, "dark": None}
    alts = {s["alt"] for s in body["slides"]}
    assert alts == {"Primeira imagem", rb.DEFAULT_SLIDE_ALT}
    for s in body["slides"]:
        assert set(s) == {"url", "alt"} and s["url"].startswith("/api/v1/rocket/branding/slides/")
        assert c.get(s["url"]).status_code == 200


def test_endpoint_defaults_without_manifest(monkeypatch, tmp_path):
    c = _client(monkeypatch, tmp_path, None)
    body = c.get("/api/v1/rocket/branding").json()
    assert body["display_name"] is None and body["accent"] == {"light": None, "dark": None}
    assert all(s["alt"] == rb.DEFAULT_SLIDE_ALT for s in body["slides"]) and len(body["slides"]) == 2


def test_endpoint_with_broken_manifest_still_serves_slides(monkeypatch, tmp_path):
    c = _client(monkeypatch, tmp_path, None)
    (tmp_path / "org" / "branding.json").write_text("{oops", encoding="utf-8")
    body = c.get("/api/v1/rocket/branding").json()
    assert body["display_name"] is None and len(body["slides"]) == 2


def test_endpoint_without_directory(monkeypatch, tmp_path):
    c = _client(monkeypatch, tmp_path, None, with_slides=False)
    monkeypatch.delenv("ROCKET_ORG_BRANDING_DIR")
    body = c.get("/api/v1/rocket/branding").json()
    assert body == {
        "display_name": None,
        "accent": {"light": None, "dark": None},
        "slides": [],
        "logos": {"light": None, "dark": None},
    }
