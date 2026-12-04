"""Org_Branding slides: image processing, cache and repository hygiene."""

import importlib.util
import io
import pathlib
import subprocess

import pytest

PIL = pytest.importorskip("PIL")
from PIL import Image  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "rocket_branding", ROOT / "backend" / "open_webui" / "utils" / "rocket_branding.py"
)
rb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rb)


def _img(fmt="JPEG", size=(4000, 3000), mode="RGB"):
    buf = io.BytesIO()
    Image.new(mode, size, (120, 80, 40)).save(buf, format=fmt)
    return buf.getvalue()


@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "WEBP"])
def test_large_photo_is_resized_to_webp(fmt):
    out = rb.process_image(_img(fmt))
    assert out is not None
    im = Image.open(io.BytesIO(out))
    assert im.format == "WEBP"
    assert im.width <= rb.MAX_WIDTH and im.height <= rb.MAX_HEIGHT
    assert im.width == 1600 and im.height == 1200


def test_small_photo_is_not_upscaled():
    im = Image.open(io.BytesIO(rb.process_image(_img(size=(800, 600)))))
    assert im.size == (800, 600)


@pytest.mark.parametrize("data", [b"", b"not an image", b"<svg onload=alert(1)>", b"GIF89a" + b"\x00" * 64])
def test_invalid_inputs_are_rejected(data):
    assert rb.process_image(data) is None


def test_gif_is_rejected():
    assert rb.process_image(_img("GIF", mode="P")) is None


def test_metadata_is_stripped():
    buf = io.BytesIO()
    exif = Image.Exif(); exif[0x010F] = "SomeCameraMaker"
    Image.new("RGB", (100, 100)).save(buf, format="JPEG", exif=exif)
    out = rb.process_image(buf.getvalue())
    assert b"SomeCameraMaker" not in out


def test_build_cache_orders_limits_and_prunes(tmp_path):
    src, cache = tmp_path / "slides", tmp_path / "cache"
    src.mkdir()
    (src / "02-b.png").write_bytes(_img("PNG", (300, 200)))
    (src / "01-a.jpg").write_bytes(_img("JPEG", (200, 300)))
    (src / "03-bad.jpg").write_bytes(b"garbage")
    (src / "notes.txt").write_text("x")
    cache.mkdir(); (cache / "0000000000000000.webp").write_bytes(b"stale")
    names = rb.build_cache(src, cache)
    assert len(names) == 2
    assert all(rb.SLIDE_NAME.match(n) for n in names)
    assert Image.open(cache / names[0]).size == (200, 300)  # 01-a first
    assert sorted(p.name for p in cache.iterdir()) == sorted(names)


def test_no_org_branding_files_are_tracked():
    out = subprocess.run(["git", "ls-files", "org-branding"], cwd=ROOT, capture_output=True, text=True)
    assert out.returncode == 0 and out.stdout.strip() == ""
    ignored = subprocess.run(["git", "check-ignore", "-q", "org-branding/slides/x.jpg"], cwd=ROOT)
    assert ignored.returncode == 0


def test_upstream_sample_photos_removed():
    assert not (ROOT / "static" / "assets" / "images").exists()
