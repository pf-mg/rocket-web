#!/usr/bin/env bash
# Rocket Web Neutrality_Scan: thin wrapper over scripts/check-neutrality.mjs.
#
# Usage:
#   NEUTRALITY_TERMS_FILE=/path/outside/git/terms.txt web/scripts/neutrality-scan.sh [--summary] [--report-dir DIR]
#
# - Reuses the repository scanner (does not reimplement it). It scans the files
#   tracked by Git (plus untracked, non-ignored files) from the repo root.
# - The institutional term list is a file outside Git, pointed to by
#   NEUTRALITY_TERMS_FILE (fallback: ~/.neutrality/terms.txt). Without a list,
#   only the generic/secret-like patterns run and the scanner prints a warning
#   (partial result).
# - Output is "file:line rule" only. Matched text and terms are never printed.
# - Exit codes: 0 clean, 1 findings or invalid terms file, 2 setup error.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
SCANNER="${REPO_DIR}/scripts/check-neutrality.mjs"

if ! command -v node >/dev/null 2>&1; then
  echo "neutrality-scan: 'node' was not found in PATH." >&2
  exit 2
fi

if [ ! -f "${SCANNER}" ]; then
  echo "neutrality-scan: scripts/check-neutrality.mjs not found; wait for the public-neutrality spec instead of reimplementing it." >&2
  exit 2
fi

if [ -z "${NEUTRALITY_TERMS_FILE:-}" ] && [ ! -f "${HOME:-/nonexistent}/.neutrality/terms.txt" ]; then
  echo "neutrality-scan: WARNING: NEUTRALITY_TERMS_FILE is not set; checking secret/generic patterns only (partial result)." >&2
fi

cd "${REPO_DIR}"
exec node "${SCANNER}" "$@"
