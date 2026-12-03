"""Property 13: Neutrality_Scan finds a planted term without leaking it.

Feature: rocket-web, Property 13: for any term planted in any tracked file at any
line, the scan reports file:line, exits non-zero, and never prints the term.

Uses a temporary git repo and a temporary terms file (NEUTRALITY_TERMS_FILE);
the real terms list is never read.

**Validates: Requirements 12.1, 12.7, 10.13**
"""
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

NODE = shutil.which("node")
SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "check-neutrality.mjs"

pytestmark = pytest.mark.skipif(NODE is None, reason="node not available")

# "zqx" prefix keeps the term out of the scanner's own fixed output vocabulary.
terms = st.text(alphabet="abcdefghijklmnopqrstuvwxyz", min_size=6, max_size=12).map(lambda s: "zqx" + s)
filler = st.lists(
    st.text(alphabet="abcdefghijklmnopqrstuvwxyz ", min_size=0, max_size=30).filter(lambda s: "zqx" not in s),
    min_size=0,
    max_size=8,
)
names = st.sampled_from(["notes.txt", "src/a.md", "docs/b.txt", "c.py"])


def _git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


def _scan(files, term):
    """Create a git repo with `files`, scan it; return (code, stdout, stderr)."""
    with tempfile.TemporaryDirectory() as repo_dir, tempfile.TemporaryDirectory() as terms_dir:
        root = Path(repo_dir)
        _git(root, "init", "-q")
        for rel, text in files.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        _git(root, "add", "-A")
        terms_file = Path(terms_dir) / "terms.txt"
        terms_file.write_text(term + "\n", encoding="utf-8")
        env = {**os.environ, "NEUTRALITY_TERMS_FILE": str(terms_file)}
        r = subprocess.run(
            [NODE, str(SCRIPT)], cwd=root, env=env, capture_output=True, text=True, encoding="utf-8"
        )
        return r.returncode, r.stdout, r.stderr


@settings(max_examples=25, deadline=None)
@given(term=terms, name=names, before=filler, after=filler, upper=st.booleans())
def test_planted_term_reported_with_file_line_and_not_leaked(term, name, before, after, upper):
    planted = term.upper() if upper else term
    lines = [*before, f"x {planted} y", *after]
    code, out, err = _scan({name: "\n".join(lines) + "\n"}, term)
    assert code != 0
    assert f"{name}:{len(before) + 1} " in out
    combined = (out + err).lower()
    assert term not in combined


def test_planted_secret_fails_without_leaking():
    secret_email = "someone@intranet.lan"
    secret_ip = "192.168.10.20"
    code, out, err = _scan(
        {"cfg.txt": f"ok\ncontact {secret_email}\nhost {secret_ip}\n"}, "zqxunused"
    )
    assert code != 0
    assert "cfg.txt:2 " in out and "cfg.txt:3 " in out
    assert secret_email not in out + err
    assert secret_ip not in out + err


def test_clean_tree_passes():
    code, out, err = _scan({"a.txt": "hello world\nnothing here\n"}, "zqxabsentterm")
    assert code == 0
    assert re.search(r"OK\. Scanned 1 file", out)


def test_reserved_example_email_is_not_reported():
    code, out, err = _scan({"notes.txt": "contato: admin@example.com e user@sub.example.org\n"}, "zqxunused")
    assert code == 0, out + err


def test_term_inside_hash_blob_is_ignored_but_plain_term_is_reported():
    blob = "sha512-Ab9" + "zqxterm" + "Q" * 40 + "x1Y=="
    code, out, _ = _scan({"lock.json": f'"integrity": "{blob}"\n'}, "zqxterm")
    assert code == 0, out
    code, out, _ = _scan({"doc.md": "see zqxterm here\n"}, "zqxterm")
    assert code != 0 and "doc.md:1" in out
