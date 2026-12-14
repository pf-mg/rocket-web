#!/usr/bin/env bash
# Local build of the Rocket Web image.
#
# Steps:
#   1. provenance-check.py, license-check.py and neutrality-scan.sh; abort if any fails.
#   2. Compute the tag rocket-web:<version> (image_tag.py); the base version goes in a label.
#   3. Local docker build. NEVER pushes to a registry.
#   4. Scan the image (trivy, when installed); report in .audit-reports/.
#
# Variables:
#   ROCKET_WEB_VERSION        Rocket Web version (default: content of VERSION)
#   NEUTRALITY_TERMS_FILE     institutional terms list, outside Git
#   NEUTRALITY_SCOPE          path prefix that decides the build (default: empty = whole repository)
#   SKIP_IMAGE_SCAN=1         skip the image scan (recorded as "not run")
#   DOCKER_BUILD_ARGS         extra docker build arguments (never secrets)
set -euo pipefail

WEB_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCRIPTS="$WEB_ROOT/scripts"
REPORT_DIR="$WEB_ROOT/.audit-reports"
PY="${PYTHON:-python3}"
command -v "$PY" >/dev/null 2>&1 || PY=python
BASE_VERSION="0.6.5"
SCOPE="${NEUTRALITY_SCOPE:-}"

die() { echo "build-image: $*" >&2; exit 1; }

# --- 1. Checks that must pass before the build ------------------------------
echo "build-image: provenance-check"
"$PY" "$SCRIPTS/provenance-check.py" "$WEB_ROOT" || die "provenance-check failed; build aborted."
echo "build-image: license-check"
"$PY" "$SCRIPTS/license-check.py" "$WEB_ROOT" || die "license-check failed; build aborted."

# The scanner covers the whole repository. The build is decided only by findings
# inside $SCOPE. Nothing is hidden: findings outside the scope are counted and
# reported, findings inside abort the build. The scanner allowlist
# (scripts/neutrality-allowlist.json) accepts only exact generic findings
# (path + rule); term findings are never accepted.
echo "build-image: neutrality-scan (scope: ${SCOPE:-whole repository})"
mkdir -p "$REPORT_DIR"
SCAN_OUT="$REPORT_DIR/neutrality-scan.txt"
set +e
bash "$SCRIPTS/neutrality-scan.sh" >"$SCAN_OUT" 2>"$REPORT_DIR/neutrality-scan.err"
SCAN_STATUS=$?
set -e
cat "$REPORT_DIR/neutrality-scan.err" >&2 || true
[ "$SCAN_STATUS" -le 1 ] || die "neutrality-scan could not run (exit $SCAN_STATUS); build aborted."

# Finding lines: "<path>[:line] ... rule=..."; only the scope decides.
IN_SCOPE="$(grep -E "^${SCOPE}[^ ]* .*rule=" "$SCAN_OUT" || true)"
ALL_COUNT="$(grep -cE ' rule=' "$SCAN_OUT" || true)"
if [ -n "$IN_SCOPE" ]; then
  echo "$IN_SCOPE" >&2
  die "neutrality-scan: $(printf '%s\n' "$IN_SCOPE" | wc -l | tr -d ' ') finding(s) in ${SCOPE:-the repository}; build aborted (report in $SCAN_OUT)."
fi
if [ "$SCAN_STATUS" -ne 0 ]; then
  echo "build-image: WARNING: $ALL_COUNT scanner finding(s) outside ${SCOPE} (not in the image; fix them separately). See $SCAN_OUT." >&2
fi

# --- 2. Tag -------------------------------------------------------------------
if [ -n "${ROCKET_WEB_VERSION:-}" ]; then
  VERSION="$ROCKET_WEB_VERSION"
else
  VERSION="$(tr -d '[:space:]' < "$WEB_ROOT/VERSION")"
fi
TAG="$("$PY" "$SCRIPTS/image_tag.py" "$VERSION")" || die "invalid version: $VERSION"
echo "build-image: tag $TAG"

command -v docker >/dev/null 2>&1 || die "docker not found."

# --- 3. Local build, no push --------------------------------------------------
# Secrets never go in as build arguments: only versions.
# shellcheck disable=SC2086
docker build \
  --build-arg "ROCKET_WEB_VERSION=$VERSION" \
  --build-arg "BASE_VERSION=$BASE_VERSION" \
  ${DOCKER_BUILD_ARGS:-} \
  -t "$TAG" \
  "$WEB_ROOT"

# Without a push the image has no RepoDigest; the recorded digest is the local
# image ID (sha256 of the config), stable for the same image.
DIGEST="$(docker image inspect --format '{{.Id}}' "$TAG")"
echo "build-image: digest $DIGEST"

# --- 4. Image vulnerability scan ---------------------------------------------
SCAN_RESULT="not run (trivy missing or SKIP_IMAGE_SCAN=1)"
if [ "${SKIP_IMAGE_SCAN:-0}" != "1" ] && command -v trivy >/dev/null 2>&1; then
  IMG_REPORT="$REPORT_DIR/image-scan-$VERSION.txt"
  if trivy image --quiet --severity HIGH,CRITICAL --scanners vuln --exit-code 1 "$TAG" >"$IMG_REPORT" 2>&1; then
    SCAN_RESULT="trivy: no HIGH/CRITICAL vulnerabilities"
  else
    SCAN_RESULT="trivy: HIGH/CRITICAL findings (see .audit-reports/image-scan-$VERSION.txt)"
  fi
fi
echo "build-image: image scan: $SCAN_RESULT"
echo "build-image: image $TAG ready (no registry push)"
