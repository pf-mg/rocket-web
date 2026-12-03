"""Feature: rocket-web, Property 3: Build de marca falha com qualquer asset ausente

apply-brand-patches.sh must exit non-zero and name a missing file for any
non-empty subset of Brand_Assets removed, and succeed with the full set.

**Validates: Requirements 4.3**
"""
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings, strategies as st

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "apply-brand-patches.sh"


def _read_required_assets():
    text = SCRIPT.read_text(encoding="utf-8")
    block = re.search(r"REQUIRED_ASSETS=\(\s*(.*?)\s*\)", text, re.S).group(1)
    return block.split()


ASSETS = _read_required_assets()

BASH = shutil.which("bash")


def _to_bash_path(p: Path) -> str:
    """Convert a host path to one bash understands (WSL on Windows)."""
    if sys.platform != "win32":
        return str(p)
    out = subprocess.run(
        [BASH, "-c", f"wslpath -u {shlex.quote(str(p))}"],
        capture_output=True, text=True, check=True,
    )
    return out.stdout.strip()


def _bash_usable() -> bool:
    if BASH is None:
        return False
    try:
        r = subprocess.run([BASH, "-c", "echo ok"], capture_output=True, text=True, timeout=30)
    except Exception:
        return False
    return r.returncode == 0 and "ok" in r.stdout


pytestmark = pytest.mark.skipif(not _bash_usable(), reason="bash is not available")


def _run(assets_dir: Path, web_dir: Path):
    cmd = (
        f"BRAND_ASSETS_DIR={shlex.quote(_to_bash_path(assets_dir))} "
        f"WEB_DIR={shlex.quote(_to_bash_path(web_dir))} "
        f"bash {shlex.quote(_to_bash_path(SCRIPT))}"
    )
    return subprocess.run([BASH, "-c", cmd], capture_output=True, text=True, timeout=60)


def _populate(assets_dir: Path, missing):
    assets_dir.mkdir(parents=True, exist_ok=True)
    for name in ASSETS:
        if name not in missing:
            (assets_dir / name).write_text("<svg xmlns='http://www.w3.org/2000/svg'/>", encoding="utf-8")


@settings(max_examples=25, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(missing=st.sets(st.sampled_from(ASSETS), min_size=1))
def test_missing_asset_subset_fails_and_names_file(missing):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        assets, web = root / "assets", root / "web"
        web.mkdir()
        _populate(assets, missing)
        r = _run(assets, web)
        assert r.returncode != 0
        output = r.stdout + r.stderr
        assert any(name in output for name in missing)
        # Nothing may be copied when validation fails.
        assert not (web / "static").exists()


def test_full_asset_set_succeeds():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        assets, web = root / "assets", root / "web"
        web.mkdir()
        _populate(assets, set())
        r = _run(assets, web)
        assert r.returncode == 0, r.stderr
        for name in ASSETS:
            assert (web / "static" / name).is_file()
            assert (web / "backend" / "open_webui" / "static" / name).is_file()
