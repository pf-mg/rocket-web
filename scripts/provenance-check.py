#!/usr/bin/env python3
"""Provenance_Check for Rocket Web.

Fails (non-zero exit) when any declared version is >= FORBIDDEN_FROM, or when
NOTICE does not mention the Base_Version. Each failure names the source and
the version found.

Usage: provenance-check.py [web_root]   (default: the parent of scripts/)
"""
import json
import os
import re
import sys

BASE_VERSION = "0.6.5"
FORBIDDEN_FROM = (0, 6, 6)

_SEMVER = re.compile(r"(\d+)\.(\d+)\.(\d+)")


def parse_version(text):
    """Return (major, minor, patch) from the first x.y.z in text, or None."""
    m = _SEMVER.search(text or "")
    return tuple(int(g) for g in m.groups()) if m else None


def is_forbidden(version):
    """True if version text is >= 0.6.6. Unparseable versions are not forbidden here."""
    parsed = parse_version(version)
    return parsed is not None and parsed >= FORBIDDEN_FROM


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return None


def read_package_version(root):
    text = _read(os.path.join(root, "package.json"))
    if text is None:
        return None
    try:
        data = json.loads(text)
        # Rocket Web: package.json "version" is the Rocket Web version; the Open WebUI
        # release the fork is based on is "rocketWeb.baseVersion" (checked instead).
        value = (data.get("rocketWeb") or {}).get("baseVersion") or data.get("version")
    except (ValueError, AttributeError):
        return None
    return value if isinstance(value, str) else None


def read_backend_version(root):
    """Static backend version literal: pyproject [project] version or env.py VERSION."""
    text = _read(os.path.join(root, "pyproject.toml"))
    if text:
        m = re.search(r'^version\s*=\s*"([^"]+)"', text, re.M)
        if m:
            return m.group(1), "pyproject.toml"
        # Dynamic version (hatch reads package.json): the Open WebUI release the
        # backend is based on is package.json "rocketWeb.baseVersion".
        if re.search(r'^dynamic\s*=\s*\[[^\]]*["\']version["\']', text, re.M):
            base = read_package_version(root)
            if base is not None:
                return base, "pyproject.toml (dynamic version from package.json rocketWeb.baseVersion)"
    text = _read(os.path.join(root, "backend", "open_webui", "env.py"))
    if text:
        m = re.search(r'^VERSION\s*=\s*["\']([^"\']+)["\']', text, re.M)
        if m:
            return m.group(1), "backend/open_webui/env.py"
    return None


def notice_has_base_version(notice_text, base_version=BASE_VERSION):
    if not notice_text:
        return False
    return re.search(r"(?<![\d.])" + re.escape(base_version) + r"(?![\d])", notice_text) is not None


def check(root):
    """Return a list of failure messages (empty means pass)."""
    errors = []

    pkg = read_package_version(root)
    if pkg is None:
        errors.append("package.json: base version not found")
    elif is_forbidden(pkg):
        errors.append(f"package.json: forbidden base version {pkg} (>= 0.6.6)")

    backend = read_backend_version(root)
    if backend is not None:
        version, source = backend
        if is_forbidden(version):
            errors.append(f"{source}: forbidden version {version} (>= 0.6.6)")

    notice = _read(os.path.join(root, "NOTICE"))
    if notice is None:
        errors.append("NOTICE: file missing")
    else:
        for m in _SEMVER.finditer(notice):
            if is_forbidden(m.group(0)):
                errors.append(f"NOTICE: forbidden version {m.group(0)} (>= 0.6.6)")
        if not notice_has_base_version(notice):
            errors.append(f"NOTICE: Base_Version {BASE_VERSION} not found")
    return errors


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    root = argv[0] if argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    errors = check(os.path.abspath(root))
    if errors:
        for e in errors:
            print(f"provenance-check: FAIL {e}", file=sys.stderr)
        return 1
    print(f"provenance-check: OK (Base_Version {BASE_VERSION})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
