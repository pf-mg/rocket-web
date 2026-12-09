"""Tests for the CSP hash handling (task 11.2) and the compose default CSP."""
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Load the module by path: the open_webui package __init__ pulls heavy dependencies.
_spec = importlib.util.spec_from_file_location(
    "rocket_security_headers", ROOT / "backend" / "open_webui" / "utils" / "security_headers.py"
)
sh = importlib.util.module_from_spec(_spec)
sys.modules["rocket_security_headers"] = sh
_spec.loader.exec_module(sh)

H1 = "'sha256-IwbGmoRaOLT2V3cavVXQBCapN9X3Jy2mX1vd0rYDIHI='"
H2 = "'sha256-708fF0Oo2/p01AYpKKAsbFWztBqTriYojzEWRmZ9Mkw='"


def _compose_default_csp() -> str:
    text = (ROOT / "docker-compose.yaml").read_text(encoding="utf-8")
    m = re.search(r"CONTENT_SECURITY_POLICY: \"\$\{CONTENT_SECURITY_POLICY:-(.*)\}\"", text)
    assert m, "CONTENT_SECURITY_POLICY default not found in docker-compose.yaml"
    return m.group(1)


def _directive(policy: str, name: str) -> list[str]:
    for d in policy.split(";"):
        parts = d.split()
        if parts and parts[0] == name:
            return parts[1:]
    raise AssertionError(f"{name} missing")


def _use(tmp_path, monkeypatch, content=None):
    if content is not None:
        (tmp_path / "csp-hashes.json").write_text(content, encoding="utf-8")
    monkeypatch.setattr(sh, "_script_hashes", None)
    return sh.load_script_hashes(tmp_path, force=True)


def test_hashes_are_appended_to_script_src(tmp_path, monkeypatch):
    hashes = _use(tmp_path, monkeypatch, json.dumps({"script-src": [H1, H2]}))
    out = sh.add_script_hashes(_compose_default_csp(), hashes)
    script = _directive(out, "script-src")
    assert script == ["'self'", H1, H2]
    assert "'unsafe-eval'" not in script and "'unsafe-inline'" not in script


def test_missing_file_is_tolerated(tmp_path, monkeypatch):
    assert _use(tmp_path, monkeypatch) == []
    assert sh.add_script_hashes("script-src 'self'", []) == "script-src 'self'"


def test_malformed_files_are_tolerated(tmp_path, monkeypatch):
    assert _use(tmp_path, monkeypatch, "{not json") == []
    assert _use(tmp_path, monkeypatch, json.dumps(["x"])) == []
    assert _use(tmp_path, monkeypatch, json.dumps({"script-src": "x"})) == []


def test_invalid_entries_are_dropped(tmp_path, monkeypatch):
    bad = ["'unsafe-eval'", "*", "https://evil.example", 5, "'sha256-a b'"]
    assert _use(tmp_path, monkeypatch, json.dumps({"script-src": [H1, *bad]})) == [H1]


def test_policy_without_script_src_is_unchanged():
    assert sh.add_script_hashes("default-src 'self'", [H1]) == "default-src 'self'"


def test_header_is_built_from_env(tmp_path, monkeypatch):
    _use(tmp_path, monkeypatch, json.dumps({"script-src": [H1]}))
    monkeypatch.setenv("CONTENT_SECURITY_POLICY", _compose_default_csp())
    # load_script_hashes caches the value read above
    csp = sh.set_security_headers()["Content-Security-Policy"]
    assert _directive(csp, "script-src") == ["'self'", H1]


def test_compose_default_csp_is_strict():
    csp = _compose_default_csp()
    assert _directive(csp, "script-src") == ["'self'"]
    assert "'unsafe-inline'" in _directive(csp, "style-src")
    assert _directive(csp, "object-src") == ["'none'"]
    assert _directive(csp, "frame-ancestors") == ["'none'"]
    assert _directive(csp, "base-uri") == ["'self'"]
    for name in ("connect-src", "frame-src", "form-action", "worker-src", "manifest-src", "media-src", "img-src"):
        _directive(csp, name)

