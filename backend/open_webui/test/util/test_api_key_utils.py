import re

import pytest
from hypothesis import given, settings, strategies as st

from open_webui.utils.auth import (
    api_key_hint,
    compute_expiry,
    is_api_key_expired,
    create_api_key,
    hash_api_key,
)


def test_hash_and_hint_of_generated_key():
    key = create_api_key()
    assert re.fullmatch(r"sk-[0-9a-f]{32}", key)
    assert re.fullmatch(r"[0-9a-f]{64}", hash_api_key(key))
    assert hash_api_key(key) != hash_api_key(create_api_key())
    assert api_key_hint(key) == f"sk-…{key[-4:]}"
    assert key not in api_key_hint(key)


def test_compute_expiry_examples():
    assert compute_expiry(1000, 0) is None
    assert compute_expiry(1000, 1) == 1000 + 86400
    assert compute_expiry(0, 3650) == 3650 * 86400
    for bad in (-1, 3651):
        with pytest.raises(ValueError):
            compute_expiry(1000, bad)


# Feature: quota-identity-hardening, Property 16: key expiry is a pure function
# of creation time and configured days.
# **Validates: Requirements 8.4, 8.5**
@settings(max_examples=200)
@given(
    created_at=st.integers(min_value=0, max_value=4_102_444_800),
    days=st.integers(min_value=0, max_value=3650),
)
def test_property_16_expiry_pure_function(created_at, days):
    expiry = compute_expiry(created_at, days)
    assert expiry == compute_expiry(created_at, days)
    if days == 0:
        assert expiry is None
    else:
        assert expiry == created_at + days * 86400
        assert expiry > created_at


# Feature: quota-identity-hardening, Property 16 (second half): validation
# rejects a key if and only if its expiry is set and is before now.
# **Validates: Requirements 8.5**
@settings(max_examples=200)
@given(
    expires_at=st.one_of(st.none(), st.integers(min_value=0, max_value=4_102_444_800)),
    now=st.integers(min_value=0, max_value=4_102_444_800),
)
def test_property_16_rejects_iff_expiry_set_and_before_now(expires_at, now):
    expected = expires_at is not None and expires_at < now
    assert is_api_key_expired(expires_at, now) is expected


def test_expiry_boundary_is_valid_at_the_expiry_second():
    assert is_api_key_expired(1000, 1000) is False
    assert is_api_key_expired(1000, 1001) is True
    assert is_api_key_expired(None, 10**12) is False
