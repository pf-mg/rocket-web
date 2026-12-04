"""Public, read-only endpoints for the optional organization branding."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from open_webui.config import CACHE_DIR
from open_webui.utils import rocket_branding

router = APIRouter()
SLIDES_CACHE = CACHE_DIR / "org-branding" / "slides"


@router.get("/branding")
async def get_branding():
    names = rocket_branding.slides(SLIDES_CACHE)
    return {"slides": [f"/api/v1/rocket/branding/slides/{n}" for n in names]}


@router.get("/branding/slides/{name}")
async def get_slide(name: str):
    if not rocket_branding.SLIDE_NAME.match(name) or name not in rocket_branding.slides(SLIDES_CACHE):
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(
        SLIDES_CACHE / name,
        media_type="image/webp",
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )
