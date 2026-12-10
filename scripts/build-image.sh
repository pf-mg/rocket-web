#!/usr/bin/env bash
# Build local da Rocket_Web_Image (requisitos 8.1, 8.6, 8.7, 8.8, 9.11, 9.12).
#
# Passos:
#   1. provenance-check.py, license-check.py e neutrality-scan.sh; aborta se algum falhar.
#   2. Calcula a tag rocket-web:<versao> (image_tag.py); a Base_Version fica no label.
#   3. docker build local. NUNCA faz push para registry.
#   4. Varre a imagem (trivy, se instalado) e grava tag, digest e resultado em docs/version-record.md.
#
# Variaveis:
#   ROCKET_WEB_VERSION        versao do Rocket Web (padrao: conteudo de VERSION)
#   NEUTRALITY_TERMS_FILE     lista de termos institucionais, fora do Git
#   NEUTRALITY_SCOPE          prefixo de caminho que decide o build (padrao: vazio = repositorio inteiro)
#   SKIP_IMAGE_SCAN=1         nao varre a imagem (registra "nao executada")
#   DOCKER_BUILD_ARGS         argumentos extras do docker build (nunca segredos)
set -euo pipefail

WEB_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_ROOT="$WEB_ROOT"
SCRIPTS="$WEB_ROOT/scripts"
RECORD="$WEB_ROOT/docs/version-record.md"
REPORT_DIR="$WEB_ROOT/.audit-reports"
PY="${PYTHON:-python3}"
command -v "$PY" >/dev/null 2>&1 || PY=python
BASE_VERSION="0.6.5"
SCOPE="${NEUTRALITY_SCOPE:-}"

die() { echo "build-image: $*" >&2; exit 1; }

# --- 1. Verificacoes que precisam passar antes do build -----------------------
echo "build-image: provenance-check"
"$PY" "$SCRIPTS/provenance-check.py" "$WEB_ROOT" || die "provenance-check falhou; build abortado."

echo "build-image: license-check"
"$PY" "$SCRIPTS/license-check.py" "$WEB_ROOT" || die "license-check falhou; build abortado."

# O scanner varre o repositorio inteiro. O build decide so pelos achados dentro de
# $SCOPE (a imagem so contem ). Nada e removido da saida: os achados de fora
# do escopo sao contados e avisados, e os de dentro abortam o build. O allowlist
# do scanner (scripts/neutrality-allowlist.json) so aceita achados genericos
# exatos (caminho + regra); achados de termo nunca sao aceitos.
echo "build-image: neutrality-scan (escopo: $SCOPE)"
mkdir -p "$REPORT_DIR"
SCAN_OUT="$REPORT_DIR/neutrality-scan.txt"
set +e
bash "$SCRIPTS/neutrality-scan.sh" >"$SCAN_OUT" 2>"$REPORT_DIR/neutrality-scan.err"
SCAN_STATUS=$?
set -e
cat "$REPORT_DIR/neutrality-scan.err" >&2 || true
[ "$SCAN_STATUS" -le 1 ] || die "neutrality-scan nao pode rodar (codigo $SCAN_STATUS); build abortado."
# Linhas de achado: "<caminho>[:linha] ... rule=..."; so o escopo decide.
IN_SCOPE="$(grep -E "^${SCOPE}[^ ]* .*rule=" "$SCAN_OUT" || true)"
ALL_COUNT="$(grep -cE ' rule=' "$SCAN_OUT" || true)"
if [ -n "$IN_SCOPE" ]; then
  echo "$IN_SCOPE" >&2
  die "neutrality-scan: $(printf '%s\n' "$IN_SCOPE" | wc -l | tr -d ' ') achado(s) em ${SCOPE}; build abortado (relatorio em $SCAN_OUT)."
fi
if [ "$SCAN_STATUS" -ne 0 ]; then
  echo "build-image: AVISO: $ALL_COUNT achado(s) do scanner fora de ${SCOPE} (nao entram na imagem; corrigir a parte). Ver $SCAN_OUT." >&2
fi

# --- 2. Tag -------------------------------------------------------------------
if [ -n "${ROCKET_WEB_VERSION:-}" ]; then
  VERSION="$ROCKET_WEB_VERSION"
else
  VERSION="$(tr -d '[:space:]' < "$WEB_ROOT/VERSION")"
fi
TAG="$("$PY" "$SCRIPTS/image_tag.py" "$VERSION")" || die "versao invalida: $VERSION"
echo "build-image: tag $TAG"

command -v docker >/dev/null 2>&1 || die "docker nao encontrado."

# --- 3. Build local, sem push -------------------------------------------------
# Segredos nunca entram como ARG: so versoes (requisito 9.9).
# shellcheck disable=SC2086
docker build \
  --build-arg "ROCKET_WEB_VERSION=$VERSION" \
  --build-arg "BASE_VERSION=$BASE_VERSION" \
  ${DOCKER_BUILD_ARGS:-} \
  -t "$TAG" \
  "$WEB_ROOT"

# Sem push, a imagem nao tem RepoDigest; o digest registrado e o ID da imagem
# local (sha256 do config), estavel para a mesma imagem.
DIGEST="$(docker image inspect --format '{{.Id}}' "$TAG")"
echo "build-image: digest $DIGEST"

# --- 4. Varredura de vulnerabilidades da imagem (9.12) ------------------------
SCAN_RESULT="nao executada (trivy ausente ou SKIP_IMAGE_SCAN=1)"
if [ "${SKIP_IMAGE_SCAN:-0}" != "1" ] && command -v trivy >/dev/null 2>&1; then
  IMG_REPORT="$REPORT_DIR/image-scan-$VERSION.txt"
  if trivy image --quiet --severity HIGH,CRITICAL --scanners vuln --exit-code 1 "$TAG" >"$IMG_REPORT" 2>&1; then
    SCAN_RESULT="trivy: sem vulnerabilidades HIGH/CRITICAL"
  else
    SCAN_RESULT="trivy: achados HIGH/CRITICAL (ver .audit-reports/image-scan-$VERSION.txt)"
  fi
fi
echo "build-image: varredura da imagem: $SCAN_RESULT"

# --- 5. Version_Record --------------------------------------------------------
if [ ! -f "$RECORD" ]; then
  mkdir -p "$(dirname "$RECORD")"
  cat >"$RECORD" <<'EOF'
# Version_Record

Relaciona as versões da Rocket_Web_Image, da Base_Version e do Pleiades/LiteLLM
testadas em conjunto, com o resultado das varreduras. As linhas da tabela de
imagens são acrescentadas por `scripts/build-image.sh`.

| Data (UTC) | Tag local | Digest (ID da imagem) | Base_Version | Pleiades/LiteLLM | Dependency_Audit | Varredura da imagem |
| --- | --- | --- | --- | --- | --- | --- |
EOF
fi
printf '| %s | `%s` | `%s` | %s | a preencher | a preencher | %s |\n' \
  "$(date -u +%Y-%m-%d)" "$TAG" "$DIGEST" "$BASE_VERSION" "$SCAN_RESULT" >>"$RECORD"
echo "build-image: registrado em $RECORD (sem push para registry)"
