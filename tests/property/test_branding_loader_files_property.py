"""Property 2: o Branding_Loader aceita exatamente os arquivos válidos.

Modelo de referência (independente do código): um arquivo de logo é aceito se e
somente se (a) a extensão é .svg, .png ou .webp; (b) o conteúdo corresponde à
extensão; (c) o tamanho está no limite (SVG 256 KiB, raster 5 MiB); (d) raster
tem largura e altura entre 32 e 4096 px; (e) SVG tem raiz <svg> no espaço de
nomes SVG, sem DOCTYPE e com dimensões até 10000.

**Validates: Requirements 13.4, 13.14, 13.15**
"""
from __future__ import annotations

import importlib.util
import io
import pathlib
import tempfile

import pytest
from hypothesis import HealthCheck, given, settings, strategies as st

pytest.importorskip("PIL")
pytest.importorskip("defusedxml")
from PIL import Image  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "rocket_branding_prop_files", ROOT / "backend" / "open_webui" / "utils" / "rocket_branding.py"
)
rb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rb)

SVG_LIMIT = 256 * 1024
RASTER_LIMIT = 5 * 1024 * 1024
DIMS = st.sampled_from([1, 16, 31, 32, 33, 64, 200, 1024, 4096, 4097])


def _raster(fmt: str, w: int, h: int) -> bytes:
    buf = io.BytesIO()
    Image.new("RGBA", (w, h), (10, 20, 30, 128)).save(buf, format=fmt)
    return buf.getvalue()


def _svg(w: int, h: int, inner: str = "") -> bytes:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">'
        f'<rect width="{w}" height="{h}"/>{inner}</svg>'
    ).encode()


def _classify(name: str, data: bytes):
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / name
        p.write_bytes(data)
        return rb.classify_file(p)


def _is_valid(verdict) -> bool:
    return isinstance(verdict, rb.Valid)


@settings(max_examples=40, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(
    fmt=st.sampled_from(["PNG", "WEBP"]),
    ext=st.sampled_from([".png", ".webp", ".PNG", ".WebP"]),
    w=DIMS,
    h=DIMS,
)
def test_raster_logo_accepted_iff_matches_model(fmt, ext, w, h):
    verdict = _classify("logo-light" + ext, _raster(fmt, w, h))
    ext_fmt = "PNG" if ext.lower() == ".png" else "WEBP"
    expected = ext_fmt == fmt and 32 <= w <= 4096 and 32 <= h <= 4096
    assert _is_valid(verdict) == expected, (fmt, ext, w, h, verdict)
    if expected:
        assert verdict.suffix == ".webp" and verdict.media_type == "image/webp"


@settings(max_examples=30, deadline=None)
@given(
    ext=st.sampled_from([".gif", ".jpg", ".jpeg", ".txt", ".exe", ".bmp", ".svgz", ""]),
    w=st.sampled_from([64, 200]),
)
def test_unsupported_extension_always_rejected(ext, w):
    assert not _is_valid(_classify("logo-dark" + ext, _raster("PNG", w, w)))


@settings(max_examples=25, deadline=None)
@given(junk=st.binary(min_size=0, max_size=2000), ext=st.sampled_from([".png", ".webp", ".svg"]))
def test_random_bytes_never_accepted(junk, ext):
    assert not _is_valid(_classify("logo-light" + ext, junk))


@settings(max_examples=30, deadline=None)
@given(w=st.sampled_from([1, 100, 10000, 10001, 50000]), h=st.sampled_from([1, 40, 10000, 10001]))
def test_svg_accepted_iff_dimensions_within_limit(w, h):
    verdict = _classify("logo-light.svg", _svg(w, h))
    expected = w <= 10000 and h <= 10000
    assert _is_valid(verdict) == expected, (w, h, verdict)


@pytest.mark.parametrize(
    "data",
    [
        b'<!DOCTYPE svg><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"/>',
        b"<svg viewBox='0 0 10 10'/>",  # sem espaço de nomes
        b'<html xmlns="http://www.w3.org/2000/svg"/>',
        b"<svg xmlns='http://www.w3.org/2000/svg'>",  # malformado
    ],
)
def test_invalid_svg_rejected(data):
    assert not _is_valid(_classify("logo-dark.svg", data))


def test_svg_size_boundary():
    pad = "<g/>"
    base = len(_svg(10, 10))
    # Um arquivo dentro do limite de bytes e de nós é aceito; acima do limite, rejeitado.
    ok = _svg(10, 10, "<!--" + "a" * (SVG_LIMIT - base - 7) + "-->")
    assert len(ok) == SVG_LIMIT and _is_valid(_classify("logo-light.svg", ok))
    big = _svg(10, 10, "<!--" + "a" * (SVG_LIMIT - base - 6) + "-->")
    assert len(big) == SVG_LIMIT + 1 and not _is_valid(_classify("logo-light.svg", big))
    assert pad  # silencia aviso de variável não usada


def test_raster_size_limit_rejected(monkeypatch):
    data = _raster("PNG", 64, 64)
    monkeypatch.setattr(rb, "MAX_LOGO_RASTER_BYTES", len(data) - 1)
    assert not _is_valid(_classify("logo-light.png", data))
    monkeypatch.setattr(rb, "MAX_LOGO_RASTER_BYTES", len(data))
    assert _is_valid(_classify("logo-light.png", data))
