"""Public, read-only endpoints for the optional organization branding."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from open_webui.config import CACHE_DIR
from open_webui.utils import rocket_branding

router = APIRouter()
SLIDES_CACHE = CACHE_DIR / "org-branding" / "slides"
LOGOS_CACHE = CACHE_DIR / "org-branding" / "logos"
IMMUTABLE = "public, max-age=31536000, immutable"
# An SVG opened directly must not run anything; the UI only shows it through <img>.
SVG_HEADERS = {
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'",
    "X-Content-Type-Options": "nosniff",
    "Content-Disposition": "inline",
    "Cache-Control": IMMUTABLE,
}


@router.get("/branding")
async def get_branding():
    names = rocket_branding.slides(SLIDES_CACHE)
    served = rocket_branding.logos(LOGOS_CACHE)
    man = rocket_branding.manifest(SLIDES_CACHE, LOGOS_CACHE)
    return {
        "display_name": man.display_name,
        "accent": {"light": man.accent_light, "dark": man.accent_dark},
        "slides": [
            {
                "url": f"/api/v1/rocket/branding/slides/{n}",
                "alt": rocket_branding.slide_alt(n, man),
            }
            for n in names
        ],
        "logos": {
            variant: (f"/api/v1/rocket/branding/logos/{n}" if n else None)
            for variant, n in served.items()
        },
    }


@router.get("/branding/slides/{name}")
async def get_slide(name: str):
    if not rocket_branding.SLIDE_NAME.match(name) or name not in rocket_branding.slides(SLIDES_CACHE):
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(
        SLIDES_CACHE / name,
        media_type="image/webp",
        headers={"Cache-Control": IMMUTABLE},
    )


@router.get("/branding/logos/{name}")
async def get_logo(name: str):
    if not rocket_branding.LOGO_NAME.match(name) or name not in rocket_branding.logos(LOGOS_CACHE).values():
        raise HTTPException(status_code=404, detail="Not found")
    if name.endswith(".svg"):
        return FileResponse(LOGOS_CACHE / name, media_type="image/svg+xml", headers=SVG_HEADERS)
    return FileResponse(
        LOGOS_CACHE / name,
        media_type="image/webp",
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": IMMUTABLE},
    )
