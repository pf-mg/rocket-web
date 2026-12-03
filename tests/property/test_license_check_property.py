"""Feature: rocket-web, Property 2: Verificação de licença detecta ausência ou corrupção

**Validates: Requirements 3.6**
"""
import importlib.util
import tempfile
from pathlib import Path

from hypothesis import given, settings, strategies as st

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "license-check.py"
_spec = importlib.util.spec_from_file_location("license_check", SCRIPT)
license_check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(license_check)

COPYRIGHT = "Copyright (c) 2023-2025 Timothy Jaeryang Baek"

# Arbitrary text that never contains the copyright line.
_noise = st.text(max_size=200).filter(lambda s: "Copyright (c) 2023-2025 Timothy Jaeryang Baek" not in s)


@st.composite
def file_state(draw):
    """None = missing; otherwise (content, has_copyright)."""
    kind = draw(st.sampled_from(["missing", "valid", "corrupt"]))
    if kind == "missing":
        return None, False
    if kind == "corrupt":
        return draw(_noise), False
    pre, post = draw(_noise), draw(_noise)
    return pre + COPYRIGHT + post, True


def _write(root, name, state):
    content, _ = state
    if content is not None:
        (root / name).write_text(content, encoding="utf-8", newline="")


@settings(max_examples=100, deadline=None)
@given(lic=file_state(), notice=file_state())
def test_license_check_fails_iff_file_missing_or_without_copyright(lic, notice):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _write(root, "LICENSE", lic)
        _write(root, "NOTICE", notice)
        should_pass = lic[1] and notice[1]
        errors = license_check.check(str(root))
        assert (errors == []) == should_pass
        assert license_check.main([str(root)]) == (0 if should_pass else 1)
