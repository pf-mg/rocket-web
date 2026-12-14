#!/usr/bin/env bash
# Dependency_Audit: pip audit + npm audit (requirements 9.5, 9.6).
# Reports go to .audit-reports/ (git-ignored). Exits non-zero, naming the
# package, when a high/critical finding has no entry in docs/dependency-exceptions.md.
set -uo pipefail

WEB_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPORT_DIR="$WEB_ROOT/.audit-reports"
EXCEPTIONS="$WEB_ROOT/docs/dependency-exceptions.md"
PY="${PYTHON:-python3}"
command -v "$PY" >/dev/null 2>&1 || PY=python

mkdir -p "$REPORT_DIR"
PIP_JSON="$REPORT_DIR/pip-audit.json"
NPM_JSON="$REPORT_DIR/npm-audit.json"

# pip-audit and npm audit exit non-zero when they find vulnerabilities; the
# decision is made by dependency_audit.py, so only the JSON output matters here.
if ! command -v pip-audit >/dev/null 2>&1 && ! "$PY" -m pip_audit --version >/dev/null 2>&1; then
  echo "dependency-audit: pip-audit not found (pip install pip-audit)" >&2
  exit 2
fi
if command -v pip-audit >/dev/null 2>&1; then
  pip-audit -r "$WEB_ROOT/backend/requirements.txt" -f json -o "$PIP_JSON" >"$REPORT_DIR/pip-audit.log" 2>&1
else
  "$PY" -m pip_audit -r "$WEB_ROOT/backend/requirements.txt" -f json -o "$PIP_JSON" >"$REPORT_DIR/pip-audit.log" 2>&1
fi
[ -s "$PIP_JSON" ] || { echo "dependency-audit: pip audit failed (see $REPORT_DIR/pip-audit.log)" >&2; exit 2; }

(cd "$WEB_ROOT" && npm audit --json >"$NPM_JSON" 2>"$REPORT_DIR/npm-audit.log")
[ -s "$NPM_JSON" ] || { echo "dependency-audit: npm audit failed (see $REPORT_DIR/npm-audit.log)" >&2; exit 2; }

BLOCKED="$("$PY" "$WEB_ROOT/scripts/dependency_audit.py" "$PIP_JSON" "$NPM_JSON" "$EXCEPTIONS")"
STATUS=$?
if [ "$STATUS" -eq 1 ]; then
  echo "dependency-audit: high/critical vulnerabilities without an exception, or an exception for a finding with a published fix:" >&2
  echo "$BLOCKED" | sed 's/^/  - /' >&2
  echo "Reports in $REPORT_DIR; exceptions in docs/dependency-exceptions.md" >&2
  exit 1
elif [ "$STATUS" -ne 0 ]; then
  exit "$STATUS"
fi
echo "dependency-audit: ok (reports in $REPORT_DIR)"
