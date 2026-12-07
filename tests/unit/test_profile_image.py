"""normalize_profile_image_url (GHSA-6gh2, GHSA-j6w6, GHSA-v2qm). **Validates: Requirements 2.6**"""
import asyncio
import base64
import io
import sys
from pathlib import Path

import pytest
from fastapi import HTTPException

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from open_webui.utils.rocket_profile_image import normalize_profile_image_url  # noqa: E402


def _png() -> str:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (2, 2), "red").save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def run(v):
    return asyncio.run(normalize_profile_image_url(v))


@pytest.mark.parametrize("v", ["/user.png", "/static/favicon.png", "/api/v1/users/1/profile/image"])
def test_local_paths_kept(v):
    assert run(v) == v


def test_raster_data_uri_kept():
    uri = _png()
    assert run(uri) == uri


@pytest.mark.parametrize(
    "v",
    [
        "javascript:alert(1)",
        "//evil.example/x.png",
        "/\\evil.example",
        "data:image/svg+xml;base64,PHN2Zy8+",
        "data:text/html;base64,PGI+",
        "data:image/png;base64,bm90IGFuIGltYWdl",
        "http://127.0.0.1/x.png",
        "http://169.254.169.254/latest",
    ],
)
def test_rejected(v):
    with pytest.raises(HTTPException) as e:
        run(v)
    assert e.value.status_code == 400
