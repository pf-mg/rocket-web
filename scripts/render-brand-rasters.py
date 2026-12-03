#!/usr/bin/env python3
"""Render the Rocket raster brand files (PNG, ICO, web manifest) from the SVGs.

Development tool: needs a local Chrome or Edge (headless) and Pillow. The output
goes to brand/assets/raster/ and is committed; scripts/apply-brand-patches.sh
copies it into the static directories, so builds do not need this script.

Usage: python scripts/render-brand-rasters.py [--browser PATH]
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "brand" / "assets"
OUT = SRC / "raster"
BASE = 1024  # render size; smaller files are downscaled from it

# output file -> (source svg, size)
PNG_TARGETS = {
    "favicon.png": ("favicon-light.svg", 500),
    "favicon-dark.png": ("favicon-dark.svg", 500),
    "favicon-96x96.png": ("favicon-light.svg", 96),
    "splash.png": ("symbol-light.svg", 500),
    "splash-dark.png": ("symbol-dark.svg", 500),
    "logo.png": ("app-icon.svg", 500),
    "apple-touch-icon.png": ("app-icon.svg", 180),
    "web-app-manifest-192x192.png": ("app-icon.svg", 192),
    "web-app-manifest-512x512.png": ("app-icon.svg", 512),
}
ICO = ("favicon.ico", "favicon-light.svg", [(16, 16), (32, 32), (48, 48)])

MANIFEST = {
    "name": "Rocket",
    "short_name": "Rocket",
    "icons": [
        {"src": "/static/web-app-manifest-192x192.png", "sizes": "192x192", "type": "image/png", "purpose": "maskable"},
        {"src": "/static/web-app-manifest-512x512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
    ],
    "theme_color": "#0B0C0E",
    "background_color": "#0B0C0E",
    "display": "standalone",
}


def find_browser(explicit):
    candidates = [explicit] if explicit else []
    candidates += [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "google-chrome", "chromium", "chromium-browser", "microsoft-edge",
    ]
    for c in candidates:
        if c and (Path(c).exists() or shutil.which(c)):
            return shutil.which(c) or c
    sys.exit("render-brand-rasters: Chrome or Edge not found (use --browser)")


def render(browser, svg, size, work):
    page = work / f"{svg}.html"
    page.write_text(
        "<!doctype html><html><body style='margin:0;background:transparent'>"
        f"<img src='{(SRC / svg).as_uri()}' style='display:block;width:{size}px;height:{size}px;object-fit:contain'>"
        "</body></html>",
        encoding="utf-8",
    )
    shot = work / f"{svg}-{size}.png"
    subprocess.run(
        [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
         "--default-background-color=00000000", f"--window-size={size},{size}",
         f"--screenshot={shot}", page.as_uri()],
        check=True, capture_output=True, timeout=60,
    )
    return Image.open(shot).convert("RGBA")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--browser")
    args = ap.parse_args()
    browser = find_browser(args.browser)
    OUT.mkdir(parents=True, exist_ok=True)
    cache = {}
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        def big(svg):
            if svg not in cache:
                cache[svg] = render(browser, svg, BASE, work)
            return cache[svg]
        for name, (svg, size) in PNG_TARGETS.items():
            big(svg).resize((size, size), Image.LANCZOS).save(OUT / name, optimize=True)
            print(f"wrote {name} ({size}x{size}) from {svg}")
        name, svg, sizes = ICO
        big(svg).resize((48, 48), Image.LANCZOS).save(OUT / name, sizes=sizes)
        print(f"wrote {name} {sizes} from {svg}")
    (OUT / "site.webmanifest").write_text(json.dumps(MANIFEST, indent=2) + "\n", encoding="utf-8")
    print("wrote site.webmanifest")


if __name__ == "__main__":
    main()