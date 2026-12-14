# Dependency audit exceptions

`scripts/dependency-audit.sh` fails on any `high` or `critical` finding unless its package is listed in the table below. Only findings without a published fix may be listed. Each exception needs the advisory, the reason, the compensating control, the owner and a review date. Prefix the package with `pip:` or `npm:` to limit it to one ecosystem; without a prefix it applies to both. `pip-audit` reports no severity, so every pip finding counts as `high`.

An exception for a finding that already has a fix (`fixAvailable` in npm, `fix_versions` in pip) is refused: the script exits 1 and names the package. Reports go to `.audit-reports/` (git-ignored). `scripts/dependency_audit.py` reads every table row of this file, so keep this the only table.

Status on 2026-12-10: no active exception. `npm audit` (full and `--omit=dev`) and `pip-audit` report no finding of any severity.

| Package | Advisory | Reason | Compensating control | Owner | Review date |
| --- | --- | --- | --- | --- | --- |
