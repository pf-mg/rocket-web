"""Property 1: Provenance_Check detects forbidden version.

Feature: rocket-web, Property 1: Provenance_Check fails iff declared version >= 0.6.6.

**Validates: Requirements 1.3, 1.5**
"""
import importlib.util
import json
import tempfile
from pathlib import Path

from hypothesis import given, settings, strategies as st

_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "provenance-check.py"
_spec = importlib.util.spec_from_file_location("provenance_check", _SCRIPT)
pc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pc)

BASE = "0.6.5"

# Mix of fully random semver and values clustered around the 0.6.6 boundary.
_near = st.tuples(st.just(0), st.integers(5, 7), st.integers(0, 8))
_any = st.tuples(st.integers(0, 12), st.integers(0, 30), st.integers(0, 30))
versions = st.one_of(_near, _any)


def _fmt(t):
    return ".".join(map(str, t))


def _run(version, where):
    """Build a tree declaring `version` in `where`; return main() exit code."""
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        pkg_v = version if where == "package" else BASE
        (root / "package.json").write_text(json.dumps({"version": pkg_v}), encoding="utf-8")
        notice = f"Rocket Web, based on Open WebUI v{BASE}\n"
        if where == "notice":
            notice += f"Other declared version: {version}\n"
        (root / "NOTICE").write_text(notice, encoding="utf-8")
        if where == "backend":
            (root / "pyproject.toml").write_text(f'[project]\nversion = "{version}"\n', encoding="utf-8")
        return pc.main([str(root)])


@settings(max_examples=100, deadline=None)
@given(v=versions, where=st.sampled_from(["package", "backend", "notice"]))
def test_fails_iff_version_at_least_0_6_6(v, where):
    code = _run(_fmt(v), where)
    assert (code != 0) == (v >= (0, 6, 6))


def test_boundary_examples():
    assert _run("0.6.5", "package") == 0
    assert _run("0.6.6", "package") != 0
    assert _run("0.7.0", "backend") != 0
    assert _run("1.0.0", "notice") != 0


def test_rocket_version_not_confused_with_base_version():
    # package.json carries the Rocket Web version (any value) and rocketWeb.baseVersion.
    for rocket_v, base_v, ok in [("0.1.0", "0.6.5", True), ("1.2.0", "0.6.5", True), ("0.1.0", "0.6.6", False)]:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "package.json").write_text(
                json.dumps({"version": rocket_v, "rocketWeb": {"baseVersion": base_v}}), encoding="utf-8"
            )
            (root / "NOTICE").write_text(f"Based on Open WebUI v{BASE}\n", encoding="utf-8")
            assert (pc.main([str(root)]) == 0) == ok


def test_dynamic_pyproject_version_uses_package_base_version():
    # pyproject declares dynamic = ["version"]; the check must resolve it, not skip it.
    root_files = {"pyproject.toml": '[project]\ndynamic = ["version"]\n'}
    for base_v, ok in [("0.6.5", True), ("0.6.6", False)]:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "package.json").write_text(
                json.dumps({"version": "0.1.0", "rocketWeb": {"baseVersion": base_v}}), encoding="utf-8"
            )
            (root / "NOTICE").write_text(f"Based on Open WebUI v{BASE}\n", encoding="utf-8")
            for name, text in root_files.items():
                (root / name).write_text(text, encoding="utf-8")
            assert pc.read_backend_version(str(root))[0] == base_v
            assert (pc.main([str(root)]) == 0) == ok
