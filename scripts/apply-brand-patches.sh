#!/usr/bin/env bash
# Copies the Rocket Brand_Assets into the Rocket Web static directories.
# Every source file is checked BEFORE anything is copied; if one is missing the
# script exits non-zero and names the file, leaving the tree untouched.
#
# Overridable for tests:
#   BRAND_ASSETS_DIR   source directory (default: <repo>/docs/brand/assets)
#   WEB_DIR            web directory   (default: <repo>/web)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WEB_DIR="${WEB_DIR:-$(cd "$SCRIPT_DIR/.." && pwd)}"
REPO_DIR="$(cd "$WEB_DIR/.." && pwd)"
BRAND_ASSETS_DIR="${BRAND_ASSETS_DIR:-$REPO_DIR/docs/brand/assets}"

# Source files required in docs/brand/assets/ (logo, symbol, favicon, app icon).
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
)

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
