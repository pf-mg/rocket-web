"""Org_Branding stays out of Git: only docs/org-branding-sample/ is versioned, and it loads."""
import importlib.util
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "docs" / "org-branding-sample"


def tracked_org_branding_violations(paths):
    """Mirror of the pure function in scripts/check-neutrality.mjs."""
    return [
        p for p in paths
        if any(s.lower() == "org-branding" for s in str(p).replace("\\", "/").split("/")[:-1])
    ]


def _load_loader():
    spec = importlib.util.spec_from_file_location(
        "rocket_branding_sample_mod", ROOT / "backend" / "open_webui" / "utils" / "rocket_branding.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_repo_tracks_no_org_branding_directory_files():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
    assert out.returncode == 0
    assert tracked_org_branding_violations(out.stdout.splitlines()) == []


def test_pure_function_with_synthetic_paths():
    paths = [
        "org-branding/logo-light.svg",
        "a/b/Org-Branding/slides/x.webp",
        "docs/org-branding-sample/branding.json",
        "docs/org-branding.md",
        "org-branding",
        "src/org-branding-sample/x.png",
    ]
    assert tracked_org_branding_violations(paths) == [
        "org-branding/logo-light.svg",
        "a/b/Org-Branding/slides/x.webp",
    ]


def test_gitignore_excludes_org_branding_at_any_depth():
    for p in ("org-branding/slides/x.jpg", "org-branding/branding.json", "x/org-branding/a.png"):
        assert subprocess.run(["git", "check-ignore", "-q", p], cwd=ROOT).returncode == 0
    assert subprocess.run(
        ["git", "check-ignore", "-q", "docs/org-branding-sample/branding.json"], cwd=ROOT
    ).returncode == 1


def test_env_example_documents_placeholder_path_only():
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    lines = [l for l in text.splitlines() if l.startswith("ROCKET_ORG_BRANDING_DIR=")]
    assert lines == ["ROCKET_ORG_BRANDING_DIR=./org-branding"]


def test_sample_is_small_and_loads_with_real_loader(tmp_path):
    rb = _load_loader()
    total = sum(f.stat().st_size for f in SAMPLE.rglob("*") if f.is_file())
    assert total < 200 * 1024
    served = rb.build_cache(SAMPLE / "slides", tmp_path / "slides")
    assert len(served) == 2
    logos = rb.build_logo_cache(SAMPLE, tmp_path / "logos")
    assert logos["light"] and logos["dark"]
    man = rb.read_manifest(SAMPLE, {"slide-1.webp", "slide-2.webp"})
    assert man.display_name == "Example Organization"
    assert man.accent_light and man.accent_dark
    assert set(man.alt) == {"slide-1.webp", "slide-2.webp"}
