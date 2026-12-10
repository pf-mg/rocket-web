"""Feature: rocket-web-svelte5, Property 1: O portão de auditoria equivale ao modelo de referência

**Validates: Requirements 5.6, 5.7, 5.8**
"""
import importlib.util
import re
from pathlib import Path

from hypothesis import given, settings, strategies as st

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "dependency_audit.py"
_spec = importlib.util.spec_from_file_location("dependency_audit_gate", SCRIPT)
da = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(da)

_name = st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789-_.", min_size=1, max_size=10).filter(
    lambda s: s.strip("-_.") != ""
)
_sev = st.sampled_from(["info", "low", "moderate", "high", "critical", "HIGH", "Critical"])
_fix = st.sampled_from([False, True, "obj"])


def _norm(n):  # independent reference normalization
    return re.sub(r"[-_.]+", "-", n.lower())


@settings(max_examples=100)
@given(
    st.dictionaries(_name, st.tuples(_sev, _fix), max_size=6),
    st.lists(_name, max_size=6),
)
def test_audit_gate_matches_reference_model(npm, exc_names):
    report = {"vulnerabilities": {
        n: {"severity": s, "fixAvailable": ({"name": n} if f == "obj" else f)}
        for n, (s, f) in npm.items()}}
    exceptions = da.parse_exceptions(
        "| Pacote | Motivo |\n|---|---|\n" + "\n".join(f"| {n} | x |" for n in exc_names))
    excepted = {_norm(n) for n in exc_names}

    expected = set()
    for n, (s, f) in npm.items():
        if s.lower() not in ("high", "critical"):
            continue
        if _norm(n) not in excepted:
            expected.add((f"npm:{n}", da.NO_EXCEPTION))
        elif f:
            expected.add((f"npm:{n}", da.EXCEPTION_WITH_FIX))

    code, offenders = da.evaluate(report, exceptions)
    assert set(offenders) == expected
    assert len(offenders) == len(expected)
    assert (code != 0) == bool(expected)
