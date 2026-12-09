#!/usr/bin/env python3
"""Decision logic of the Dependency_Audit (requirements 9.5, 9.6).

Pure functions (testable) plus a small CLI used by dependency-audit.sh:

    dependency_audit.py <pip-audit.json> <npm-audit.json> <exceptions.md>

Prints each blocking package (one per line, "ecosystem:package severity") and
exits 1 when a high/critical finding has no documented exception; exit 0 otherwise.

Notes:
- pip-audit reports no severity, so every pip finding is treated as high.
- Exceptions are rows of a Markdown table in dependency-exceptions.md; the first
  cell is the package name (optionally prefixed "pip:" or "npm:").
"""
import json
import re
import sys

BLOCKING = {"high", "critical"}


def normalize(name):
    return re.sub(r"[-_.]+", "-", name.strip().strip("`").lower())


def parse_exceptions(text):
    """Return a set of (ecosystem|None, normalized package) from the exceptions table."""
    result = set()
    for line in (text or "").splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        first = cells[0].strip("`").strip()
        if not first or set(first) <= set("-: ") or first.lower() in ("pacote", "package"):
            continue
        eco = None
        m = re.match(r"^(pip|npm):(.+)$", first, re.I)
        if m:
            eco, first = m.group(1).lower(), m.group(2)
        result.add((eco, normalize(first)))
    return result


def is_excepted(ecosystem, package, exceptions):
    name = normalize(package)
    return (ecosystem, name) in exceptions or (None, name) in exceptions


def findings_from_pip(report):
    """Yield (package, severity) for each vulnerable pip dependency."""
    deps = report.get("dependencies", report) if isinstance(report, dict) else report
    for dep in deps or []:
        if dep.get("vulns"):
            yield dep["name"], "high"


def findings_from_npm(report):
    """Yield (package, severity) for each vulnerable npm package."""
    for name, info in ((report or {}).get("vulnerabilities") or {}).items():
        yield name, str(info.get("severity", "")).lower()


def blocking_findings(pip_report, npm_report, exceptions):
    """Return sorted list of (ecosystem, package, severity) that must fail the audit."""
    out = set()
    for eco, items in (("pip", findings_from_pip(pip_report or {})),
                       ("npm", findings_from_npm(npm_report or {}))):
        for pkg, sev in items:
            if sev in BLOCKING and not is_excepted(eco, pkg, exceptions):
                out.add((eco, pkg, sev))
    return sorted(out)


def has_published_fix(ecosystem, info):
    """True when the finding has a published fix.

    npm: `fixAvailable` is true or an object (even a semver-major one is a published fix).
    pip: any vulnerability lists `fix_versions`.
    """
    if ecosystem == "npm":
        fix = (info or {}).get("fixAvailable")
        return bool(fix) and fix is not False
    return any(v.get("fix_versions") for v in (info or {}).get("vulns") or [])


def _high_findings(pip_report, npm_report):
    """Yield (ecosystem, package, severity, has_fix) for each high/critical finding."""
    deps = (pip_report or {}).get("dependencies", pip_report) if isinstance(pip_report, dict) else pip_report
    for dep in deps or []:
        if dep.get("vulns"):
            yield "pip", dep["name"], "high", has_published_fix("pip", dep)
    for name, info in ((npm_report or {}).get("vulnerabilities") or {}).items():
        sev = str(info.get("severity", "")).lower()
        if sev in BLOCKING:
            yield "npm", name, sev, has_published_fix("npm", info)


NO_EXCEPTION = "sem exceção"
EXCEPTION_WITH_FIX = "exceção para achado com correção publicada"


def evaluate(audit_json, exceptions, pip_report=None):
    """Pure gate decision. `audit_json` is the `npm audit --json` report.

    Returns (exit_code, offenders); offenders is a sorted list of
    ("ecosystem:package", reason). exit_code is 1 when a high/critical finding has
    no exception (NO_EXCEPTION) or has an exception although a fix is published
    (EXCEPTION_WITH_FIX, requirement 5.7); otherwise 0.
    """
    offenders = set()
    for eco, pkg, _sev, fixed in _high_findings(pip_report, audit_json):
        excepted = is_excepted(eco, pkg, exceptions)
        if not excepted:
            offenders.add((f"{eco}:{pkg}", NO_EXCEPTION))
        elif fixed:
            offenders.add((f"{eco}:{pkg}", EXCEPTION_WITH_FIX))
    return (1 if offenders else 0), sorted(offenders)


def _load_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def main(argv):
    if len(argv) != 4:
        print(__doc__, file=sys.stderr)
        return 2
    pip_report, npm_report = _load_json(argv[1]), _load_json(argv[2])
    if pip_report is None or npm_report is None:
        print("dependency-audit: relatório ausente ou inválido", file=sys.stderr)
        return 2
    try:
        with open(argv[3], encoding="utf-8") as fh:
            exceptions = parse_exceptions(fh.read())
    except OSError:
        exceptions = set()
    blocked = blocking_findings(pip_report, npm_report, exceptions)
    for eco, pkg, sev in blocked:
        print(f"{eco}:{pkg} {sev}")
    return 1 if blocked else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
