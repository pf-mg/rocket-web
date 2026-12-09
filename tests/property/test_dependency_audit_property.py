"""Feature: rocket-web, Property 12: Decisão de falha do Dependency_Audit é determinada por severidade e exceção

**Validates: Requirements 9.6**
"""
import importlib.util
from pathlib import Path

from hypothesis import given, settings, strategies as st

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "dependency_audit.py"
_spec = importlib.util.spec_from_file_location("dependency_audit", SCRIPT)
da = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(da)

_name = st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789-_.", min_size=1, max_size=12).filter(
    lambda s: s.strip("-_.") != ""
)
_sev = st.sampled_from(["info", "low", "moderate", "high", "critical", "HIGH", "Critical"])
_eco_prefix = st.sampled_from([None, "pip", "npm"])


@st.composite
def scenario(draw):
    pip_names = draw(st.lists(_name, max_size=5, unique_by=da.normalize))
    npm = draw(st.dictionaries(_name, _sev, max_size=5))
    exc_entries = draw(st.lists(st.tuples(_eco_prefix, _name), max_size=6))
    return pip_names, npm, exc_entries


def _exceptions_text(entries):
    rows = ["| Pacote | Motivo |", "|---|---|"]
    for eco, name in entries:
        rows.append(f"| {eco + ':' if eco else ''}{name} | motivo |")
    return "\n".join(rows)


@settings(max_examples=100)
@given(scenario())
def test_fails_iff_high_or_critical_without_exception(s):
    pip_names, npm, exc_entries = s
    pip_report = {"dependencies": [{"name": n, "vulns": [{"id": "X"}]} for n in pip_names]
                  + [{"name": "clean-pkg", "vulns": []}]}
    npm_report = {"vulnerabilities": {n: {"severity": v} for n, v in npm.items()}}
    exceptions = da.parse_exceptions(_exceptions_text(exc_entries))

    def excepted(eco, name):
        n = da.normalize(name)
        return any(da.normalize(en) == n and e in (None, eco) for e, en in exc_entries)

    expected = {("pip", n) for n in pip_names if not excepted("pip", n)}
    expected |= {("npm", n) for n, v in npm.items() if v.lower() in ("high", "critical") and not excepted("npm", n)}

    blocked = da.blocking_findings(pip_report, npm_report, exceptions)
    assert {(e, p) for e, p, _ in blocked} == expected
    # decision: fails iff at least one unexcepted high/critical finding
    assert bool(blocked) == bool(expected)
    # pip findings are always reported as high
    assert all(sev == "high" for e, _, sev in blocked if e == "pip")


@settings(max_examples=100)
@given(_name, st.sampled_from(["-", "_", "."]), st.booleans())
def test_normalize_is_idempotent_and_separator_insensitive(name, sep, upper):
    n = name.upper() if upper else name
    assert da.normalize(da.normalize(n)) == da.normalize(n)
    assert da.normalize(n.replace("-", sep)) == da.normalize(n)


@settings(max_examples=100)
@given(_name, st.sampled_from(["pip", "npm"]), st.sampled_from(["pip", "npm"]))
def test_ecosystem_prefix_scopes_exception(name, exc_eco, finding_eco):
    exceptions = da.parse_exceptions(f"| {exc_eco}:{name} | x |")
    assert da.is_excepted(finding_eco, name, exceptions) == (exc_eco == finding_eco)
    unscoped = da.parse_exceptions(f"| {name} | x |")
    assert da.is_excepted(finding_eco, name, unscoped)


@settings(max_examples=100)
@given(
    st.dictionaries(_name, st.tuples(_sev, st.sampled_from([False, True, "obj"])), max_size=5),
    st.lists(_name, max_size=5),
)
def test_evaluate_matches_reference_model(npm, exc_names):
    report = {"vulnerabilities": {
        n: {"severity": s, "fixAvailable": ({"name": n} if f == "obj" else f)} for n, (s, f) in npm.items()}}
    exceptions = da.parse_exceptions("\n".join(f"| {n} | x |" for n in exc_names))
    excepted = {da.normalize(n) for n in exc_names}
    expected = set()
    for n, (s, f) in npm.items():
        if s.lower() not in ("high", "critical"):
            continue
        if da.normalize(n) not in excepted:
            expected.add((f"npm:{n}", da.NO_EXCEPTION))
        elif f:
            expected.add((f"npm:{n}", da.EXCEPTION_WITH_FIX))
    code, offenders = da.evaluate(report, exceptions)
    assert set(offenders) == expected
    assert (code != 0) == bool(expected)


def test_evaluate_pip_fix_versions_and_unfixed_exception():
    pip = {"dependencies": [
        {"name": "a", "vulns": [{"id": "X", "fix_versions": ["1.2"]}]},
        {"name": "b", "vulns": [{"id": "Y", "fix_versions": []}]}]}
    exceptions = da.parse_exceptions("| pip:a | x |\n| pip:b | x |")
    code, offenders = da.evaluate({}, exceptions, pip)
    assert code == 1 and offenders == [("pip:a", da.EXCEPTION_WITH_FIX)]
