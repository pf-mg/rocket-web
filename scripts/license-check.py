#!/usr/bin/env python3
"""License check for Rocket Web.

Fails (non-zero exit) when LICENSE or NOTICE is missing or lacks the upstream
copyright line. Each failure names the file and what was found.

Usage: license-check.py [web_root]   (default: the parent of scripts/)
"""
import os
import re
import sys

COPYRIGHT_RE = re.compile(r"Copyright \(c\) 2023-2025 Timothy Jaeryang Baek")
FILES = ("LICENSE", "NOTICE")


def has_copyright(text):
    return bool(text) and COPYRIGHT_RE.search(text) is not None


def check(root):
    """Return a list of failure messages (empty means pass)."""
    errors = []
    for name in FILES:
        path = os.path.join(root, name)
        if not os.path.isfile(path):
            errors.append(f"{name}: file missing")
            continue
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError) as exc:
            errors.append(f"{name}: unreadable ({exc.__class__.__name__})")
            continue
        if not has_copyright(text):
            errors.append(f"{name}: upstream copyright line not found")
    return errors


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    root = argv[0] if argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    errors = check(os.path.abspath(root))
    if errors:
        for e in errors:
            print(f"license-check: FAIL {e}", file=sys.stderr)
        return 1
    print("license-check: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
