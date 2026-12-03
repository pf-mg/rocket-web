"""Property 7: a planted secret never appears in build artifacts.

Feature: rocket-web, Property 7. Static checks on Dockerfile and
scripts/build-image.sh (no docker build needed): no secret-bearing
ARG/ENV/LABEL, labels carry only version values, and build-image.sh passes only
the two version --build-arg entries. The checker is exercised with planted
secrets (it must flag them), and the neutrality scan must report a secret
planted in a tracked file. A layer/history check runs only if docker and a
local rocket-web image exist.

**Validates: Requirements 5.10, 9.9**
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

WEB = Path(__file__).resolve().parents[2]
REPO = WEB
DOCKERFILE = WEB / "Dockerfile"
BUILD_SH = WEB / "scripts" / "build-image.sh"
NODE = shutil.which("node")
SCAN = REPO / "scripts" / "check-neutrality.mjs"

SECRET_NAME = re.compile(r"(^|[_.\-])(KEY|SECRET|TOKEN|PASSW(OR)?D|CREDENTIALS?)($|[_.\-])", re.I)
VERSION_REF = re.compile(r"^\$\{(ROCKET_WEB_VERSION|BASE_VERSION)\}$")


def _logical_lines(text):
    """Join backslash continuations, dropping comment lines inside them."""
    out, cur = [], ""
    for raw in text.splitlines():
        s = raw.strip()
        if cur and s.startswith("#"):
            continue
        if not cur and (not s or s.startswith("#")):
            continue
        if s.endswith("\\"):
            cur += s[:-1] + " "
            continue
        out.append((cur + s).strip())
        cur = ""
    if cur:
        out.append(cur.strip())
    return out


def _pairs(rest):
    """Split 'K=V K2="V 2"' into (key, value) pairs; value quotes removed."""
    pairs = []
    for m in re.finditer(r'([A-Za-z_][\w.\-]*)=("([^"]*)"|\'([^\']*)\'|\S*)', rest):
        val = m.group(3) if m.group(3) is not None else m.group(4) if m.group(4) is not None else m.group(2)
        pairs.append((m.group(1), val))
    return pairs


def find_violations(text):
    """Return a list of violation strings for secret-bearing ARG/ENV/LABEL."""
    bad = []
    for line in _logical_lines(text):
        m = re.match(r"(ARG|ENV|LABEL)\s+(.*)$", line, re.I)
        if not m:
            continue
        kind, rest = m.group(1).upper(), m.group(2)
        for key, val in _pairs(rest):
            if kind == "LABEL":
                if not key.startswith("rocket.") or not VERSION_REF.match(val):
                    bad.append(f"LABEL {key}")
            elif SECRET_NAME.search(key) and val != "":
                bad.append(f"{kind} {key}")
        if kind == "ARG" and "=" not in rest and SECRET_NAME.search(rest.split()[0]):
            bad.append(f"ARG {rest.split()[0]}")
    return bad


def test_dockerfile_has_no_secret_arg_env_label():
    assert find_violations(DOCKERFILE.read_text(encoding="utf-8")) == []


def test_dockerfile_labels_only_version_values():
    labels = []
    for line in _logical_lines(DOCKERFILE.read_text(encoding="utf-8")):
        m = re.match(r"LABEL\s+(.*)$", line, re.I)
        if m:
            labels += _pairs(m.group(1))
    assert {k for k, _ in labels} == {"rocket.version", "rocket.base-version"}
    assert all(VERSION_REF.match(v) for _, v in labels)


def test_build_image_passes_only_version_build_args():
    text = BUILD_SH.read_text(encoding="utf-8")
    args = re.findall(r'--build-arg\s+"?([A-Za-z_]\w*)=', text)
    assert args == ["ROCKET_WEB_VERSION", "BASE_VERSION"]
    values = re.findall(r'--build-arg\s+"[A-Za-z_]\w*=([^"]*)"', text)
    assert values == ["$VERSION", "$BASE_VERSION"]
    assert "--secret" not in text and "--push" not in text


secret_values = st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789", min_size=8, max_size=24).map(
    lambda s: "sk-" + s
)
secret_names = st.sampled_from(["API_KEY", "MY_SECRET", "AUTH_TOKEN", "DB_PASSWORD", "CLOUD_CREDENTIAL"])


@settings(max_examples=40, deadline=None)
@given(
    secret=secret_values,
    name=secret_names,
    kind=st.sampled_from(["ARG", "ENV", "LABEL"]),
)
def test_checker_flags_planted_secret(secret, name, kind):
    base = DOCKERFILE.read_text(encoding="utf-8")
    line = f'{kind} {"rocket." + name.lower() if kind == "LABEL" else name}="{secret}"'
    assert find_violations(base) == []
    assert find_violations(base + "\n" + line + "\n") != []
    # the real file never contains an arbitrary planted value
    assert secret not in base


@pytest.mark.skipif(NODE is None, reason="node not available")
@settings(max_examples=10, deadline=None)
@given(secret=secret_values.map(lambda s: s + "@intranet.lan"))
def test_scan_reports_secret_planted_in_tracked_file(secret):
    with tempfile.TemporaryDirectory() as repo_dir:
        root = Path(repo_dir)
        subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True)
        (root / "Dockerfile").write_text(f'ARG CONTACT="{secret}"\n', encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
        env = {**os.environ}
        env.pop("NEUTRALITY_TERMS_FILE", None)
        r = subprocess.run(
            [NODE, str(SCAN)], cwd=root, env=env, capture_output=True, text=True, encoding="utf-8"
        )
        assert r.returncode != 0
        assert "Dockerfile:1 " in r.stdout
        assert secret not in r.stdout + r.stderr


def _local_image():
    if shutil.which("docker") is None:
        return None, "docker not installed"
    try:
        r = subprocess.run(
            ["docker", "images", "--format", "{{.Repository}}:{{.Tag}}", "rocket-web"],
            capture_output=True, text=True, timeout=30,
        )
    except Exception as e:  # daemon unreachable, timeout
        return None, f"docker unavailable: {e}"
    if r.returncode != 0:
        return None, "docker daemon not reachable"
    tags = [t for t in r.stdout.split() if not t.endswith(":<none>")]
    return (tags[0], "") if tags else (None, "no local rocket-web image built (docker build not required)")


# Variables set by the official python base image. GPG_KEY is the public PGP
# fingerprint of the Python release signing key (40 hex chars), not a secret.
PUBLIC_BASE_IMAGE_ENV = {"GPG_KEY": r"[0-9A-F]{40}"}


def test_built_image_history_and_labels_carry_no_secrets():
    tag, reason = _local_image()
    if tag is None:
        pytest.skip(reason)
    inspect = json.loads(subprocess.run(["docker", "image", "inspect", tag], capture_output=True, text=True, check=True).stdout)[0]
    cfg = inspect["Config"]
    labels = cfg.get("Labels") or {}
    assert {k for k in labels if k.startswith("rocket.")} <= {"rocket.version", "rocket.base-version"}
    for k, v in labels.items():
        assert not SECRET_NAME.search(k) or v == ""
    for entry in cfg.get("Env") or []:
        k, _, v = entry.partition("=")
        if k in PUBLIC_BASE_IMAGE_ENV and re.fullmatch(PUBLIC_BASE_IMAGE_ENV[k], v):
            continue
        if SECRET_NAME.search(k):
            assert v == "", f"secret-named ENV {k} has a value"
    history = subprocess.run(
        ["docker", "history", "--no-trunc", "--format", "{{.CreatedBy}}", tag],
        capture_output=True, text=True, check=True,
    ).stdout
    assert not re.search(r"--build-arg|sk-[a-z0-9]{8,}", history)
