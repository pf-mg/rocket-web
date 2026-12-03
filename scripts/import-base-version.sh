#!/usr/bin/env bash
# Imports the Open WebUI Base_Version (tag v0.6.5) into web/ with provenance.
#
# Usage:
#   UPSTREAM_REPO_URL=<upstream git url> web/scripts/import-base-version.sh
#
# - Fetches ONLY the pinned tag and verifies it resolves to the pinned commit.
# - Copies the tree without .git. Files already present in web/ are never
#   overwritten, so Rocket changes and the scripts in web/scripts/ are safe.
# - Writes web/NOTICE and, if missing, web/CHANGELOG.rocket.md.
# - Never merges, cherry-picks or backports commits after the tag.
set -euo pipefail

BASE_TAG="v0.6.5"
BASE_COMMIT="07d8460126a686de9a99e2662d06106e22c3f6b6"

log() { printf '[import-base-version] %s\n' "$*"; }
die() { printf '[import-base-version] ERROR: %s\n' "$*" >&2; exit 1; }

: "${UPSTREAM_REPO_URL:?UPSTREAM_REPO_URL must be set to the upstream git URL}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WEB_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
REPO_DIR="$(cd "${WEB_DIR}/.." && pwd)"

branch="$(git -C "${REPO_DIR}" branch --show-current)"
[ "${branch}" = "rocket-web" ] || die "current branch is '${branch}', expected 'rocket-web'"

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
[ -n "${copyright_line}" ] || die "no copyright line found in web/LICENSE"

import_date="$(date -u +%Y-%m-%d)"

cat > "${WEB_DIR}/NOTICE" <<EOF
Rocket Web
==========

Este diretório é um fork modificado do Open WebUI.

Origem (Base_Version)
- Projeto: Open WebUI
- Versão base: 0.6.5
- Tag upstream: ${BASE_TAG}
- Commit upstream: ${BASE_COMMIT}
- Data da importação: ${import_date}
- Licença da Base_Version: BSD-3-Clause (ver o arquivo LICENSE, mantido sem alterações)
- Fonte do status da licença: https://docs.openwebui.com/license/

Aviso de copyright do upstream
${copyright_line}

Este fork é MODIFICADO em relação ao Open WebUI v0.6.5. As modificações estão
registradas em CHANGELOG.rocket.md. Nenhum commit posterior à v0.6.5 é
incorporado (backport proibido); correções posteriores são reimplementadas de
forma independente.

O nome "Open WebUI" e os nomes dos contribuidores não são usados para endossar
ou promover o Rocket.
EOF
log "wrote web/NOTICE"

if [ ! -f "${WEB_DIR}/CHANGELOG.rocket.md" ]; then
  cat > "${WEB_DIR}/CHANGELOG.rocket.md" <<EOF
# Registro de modificações do Rocket Web

Cada modificação feita sobre a Base_Version (Open WebUI ${BASE_TAG}) deve ser
registrada aqui, com data, área afetada e motivo.

| Data | Área afetada | Motivo |
| --- | --- | --- |
| ${import_date} | Árvore inteira (\`web/\`) | Importação da Base_Version ${BASE_TAG} (commit ${BASE_COMMIT}) sem alterações de código. |
EOF
  log "wrote web/CHANGELOG.rocket.md"
fi

if [ -x "${SCRIPT_DIR}/apply-brand-patches.sh" ]; then
  log "running apply-brand-patches.sh"
  "${SCRIPT_DIR}/apply-brand-patches.sh"
fi

log "done: ${BASE_TAG} (${BASE_COMMIT}) imported on ${import_date}"
