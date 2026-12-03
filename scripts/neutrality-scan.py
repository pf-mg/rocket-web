#!/usr/bin/env python3
"""Thin wrapper around scripts/check-neutrality.mjs for the Rocket web build/CI.

Forwards the environment (including NEUTRALITY_TERMS_FILE), streams stdout and
stderr unchanged, and exits with the scanner's exit code.
"""
import os
import shutil
import subprocess
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SCANNER = os.path.join(REPO_ROOT, "scripts", "check-neutrality.mjs")


def main() -> int:
    node = shutil.which("node")
    if node is None:
        sys.stderr.write("neutrality-scan: 'node' was not found in PATH.\n")
        return 2
    if not os.path.isfile(SCANNER):
        sys.stderr.write("neutrality-scan: scanner script not found: scripts/check-neutrality.mjs\n")
        return 2
    result = subprocess.run(
        [node, SCANNER, *sys.argv[1:]],
        cwd=REPO_ROOT,
        env=os.environ.copy(),
    )
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
