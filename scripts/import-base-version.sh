#!/usr/bin/env bash
# Imports the Open WebUI base version (tag v0.6.5) into the repository root, with provenance.
#
# Usage:
#   UPSTREAM_REPO_URL=<upstream git url> scripts/import-base-version.sh
#
# - Fetches ONLY the pinned tag and verifies it resolves to the pinned commit.
# - Copies the tree without .git. Files already present are never
#   overwritten, so Rocket changes and the scripts in scripts/ are safe.
# - Writes NOTICE and, if missing, CHANGELOG.rocket.md.
# - Never merges, cherry-picks or backports commits after the tag.
set -euo pipefail

BASE_TAG="v0.6.5"
BASE_COMMIT="07d8460126a686de9a99e2662d06106e22c3f6b6"

log() { printf '[import-base-version] %s\n' "$*"; }
die() { printf '[import-base-version] ERROR: %s\n' "$*" >&2; exit 1; }

: "${UPSTREAM_REPO_URL:?UPSTREAM_REPO_URL must be set to the upstream git URL}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WEB_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
REPO_DIR="${WEB_DIR}"

branch="$(git -C "${REPO_DIR}" branch --show-current)"
[ "${branch}" = "main" ] || die "current branch is '${branch}', expected 'main'"

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "${TMP_DIR}"' EXIT

log "fetching tag ${BASE_TAG}"
git init --quiet "${TMP_DIR}/src"
git -C "${TMP_DIR}/src" fetch --quiet --depth 1 --no-tags "${UPSTREAM_REPO_URL}" \
  "refs/tags/${BASE_TAG}:refs/tags/${BASE_TAG}"

resolved="$(git -C "${TMP_DIR}/src" rev-parse "refs/tags/${BASE_TAG}^{commit}")"
[ "${resolved}" = "${BASE_COMMIT}" ] \
  || die "tag ${BASE_TAG} resolves to ${resolved}, expected ${BASE_COMMIT}"

log "copying tree (without .git) into ${WEB_DIR}"
git -C "${TMP_DIR}/src" archive --format=tar "${BASE_COMMIT}" \
  | tar -x --skip-old-files -C "${WEB_DIR}"

[ -f "${WEB_DIR}/LICENSE" ] || die "upstream LICENSE missing after import"
copyright_line="$(grep -m1 -i 'copyright' "${WEB_DIR}/LICENSE" || true)"
[ -n "${copyright_line}" ] || die "no copyright line found in LICENSE"

import_date="$(date -u +%Y-%m-%d)"

cat > "${WEB_DIR}/NOTICE" <<EOF
Rocket Web
==========

This repository is a modified fork of Open WebUI.

Origin (base version)
- Project: Open WebUI
- Base version: 0.6.5
- Upstream tag: ${BASE_TAG}
- Upstream commit: ${BASE_COMMIT}
- Import date: ${import_date}
- Base version license: BSD-3-Clause (see LICENSE, kept unchanged)
- License status source: https://docs.openwebui.com/license/

Upstream copyright notice
${copyright_line}

This fork is MODIFIED from Open WebUI v0.6.5. The modifications are recorded in
CHANGELOG.rocket.md. No commit after v0.6.5 is incorporated (no backports);
later fixes are re-implemented independently.

The name "Open WebUI" and the names of its contributors are not used to endorse
or promote Rocket.
EOF
log "wrote NOTICE"

if [ ! -f "${WEB_DIR}/CHANGELOG.rocket.md" ]; then
  cat > "${WEB_DIR}/CHANGELOG.rocket.md" <<EOF
# Rocket Web changes

Every change made on top of the base version (Open WebUI ${BASE_TAG}) is recorded
here, with date, affected area and reason.

| Date | Area | Reason |
| --- | --- | --- |
| ${import_date} | Whole tree | Import of base version ${BASE_TAG} (commit ${BASE_COMMIT}) without code changes. |
EOF
  log "wrote CHANGELOG.rocket.md"
fi

if [ -x "${SCRIPT_DIR}/apply-brand-patches.sh" ]; then
  log "running apply-brand-patches.sh"
  "${SCRIPT_DIR}/apply-brand-patches.sh"
fi

log "done: ${BASE_TAG} (${BASE_COMMIT}) imported on ${import_date}"
