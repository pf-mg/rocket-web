#!/usr/bin/env bash
# Copies the Rocket Brand_Assets into the Rocket Web static directories.
# Every source file is checked BEFORE anything is copied; if one is missing the
# script exits non-zero and names the file, leaving the tree untouched.
#
# Overridable for tests:
#   BRAND_ASSETS_DIR   source directory (default: <repo>/brand/assets)
#   WEB_DIR            web directory   (default: <repo>)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WEB_DIR="${WEB_DIR:-$(cd "$SCRIPT_DIR/.." && pwd)}"
REPO_DIR="$WEB_DIR"
BRAND_ASSETS_DIR="${BRAND_ASSETS_DIR:-$REPO_DIR/brand/assets}"

# Source files required in brand/assets/ (logo, symbol, favicon, app icon).
REQUIRED_ASSETS=(
  app-icon.svg
  favicon-dark.svg
  favicon-light.svg
  logo-dark.svg
  logo-light.svg
  logo-vertical-dark.svg
  logo-vertical-light.svg
  symbol-dark.svg
  symbol-light.svg
)

# Destination directories.
TARGET_DIRS=(
  "$WEB_DIR/backend/open_webui/static"
  "$WEB_DIR/static"
  "$WEB_DIR/static/static"
)

# Raster files (PNG, ICO, web manifest) rendered from the SVGs by
# scripts/render-brand-rasters.py. Copied when the directory exists.
RASTER_DIR="$BRAND_ASSETS_DIR/raster"

missing=0
for asset in "${REQUIRED_ASSETS[@]}"; do
  if [ ! -f "$BRAND_ASSETS_DIR/$asset" ]; then
    echo "ERROR: missing brand asset: $asset (expected in $BRAND_ASSETS_DIR)" >&2
    missing=1
  fi
done
if [ "$missing" -ne 0 ]; then
  exit 1
fi

for dir in "${TARGET_DIRS[@]}"; do
  mkdir -p "$dir"
  for asset in "${REQUIRED_ASSETS[@]}"; do
    cp -f "$BRAND_ASSETS_DIR/$asset" "$dir/$asset"
  done
  # Upstream references favicon.svg and logo.svg; the light variants are the defaults.
  cp -f "$BRAND_ASSETS_DIR/favicon-light.svg" "$dir/favicon.svg"
  cp -f "$BRAND_ASSETS_DIR/logo-light.svg" "$dir/logo.svg"
  echo "Brand assets copied to $dir"
done

if [ -d "$RASTER_DIR" ]; then
  for dir in "$WEB_DIR/backend/open_webui/static" "$WEB_DIR/static/static"; do
    cp -f "$RASTER_DIR"/* "$dir/"
    echo "Brand rasters copied to $dir"
  done
  # /favicon.png at the site root (used as the default model avatar).
  cp -f "$RASTER_DIR/favicon.png" "$WEB_DIR/static/favicon.png"
fi
