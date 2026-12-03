"""E2E: personal API key generation and key-status (task 11.2).

Validates: Requirements 10.4, 10.5

Needs a built image, Docker and Chromium; otherwise every test is skipped with
the reason (see helpers_keys.py). Run: pytest web/tests/e2e/test_e2e_keys.py -rs
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from conftest_keys import admin, browser_and_stack  # noqa: E402,F401
from helpers_keys import ADMIN_EMAIL, KEY_FORMAT, key_status  # noqa: E402


def _new_key(ctx, base_url: str) -> str:
    res = ctx.request.post(f"{base_url}/api/v1/auths/api_key")
    assert res.ok, res.status
    return res.json()["api_key"]


def test_generated_key_matches_key_contract_format(browser_and_stack, admin):
    _, stack = browser_and_stack
    key = _new_key(admin, stack.base_url)
    assert KEY_FORMAT.match(key), "key must be 'sk-' + 32 hex characters"


def test_key_status_valid_key_returns_200_with_email(browser_and_stack, admin):
    _, stack = browser_and_stack
    key = _new_key(admin, stack.base_url)
    status, body = key_status(stack, key)
    assert status == 200
    assert body["email"] == ADMIN_EMAIL


def test_key_status_invalid_key_returns_401_without_user_data(browser_and_stack, admin):
    _, stack = browser_and_stack
    for bad in ("sk-" + "0" * 32, "not-a-key", None):
        status, body = key_status(stack, bad)
        assert status == 401
        assert "email" not in body


def test_key_status_deleted_key_returns_401(browser_and_stack, admin):
    _, stack = browser_and_stack
    key = _new_key(admin, stack.base_url)
    assert key_status(stack, key)[0] == 200
    assert admin.request.delete(f"{stack.base_url}/api/v1/auths/api_key").ok
    status, body = key_status(stack, key)
    assert status == 401
    assert "email" not in body


def test_key_status_replaced_key_returns_401_and_new_key_200(browser_and_stack, admin):
    _, stack = browser_and_stack
    old = _new_key(admin, stack.base_url)
    new = _new_key(admin, stack.base_url)
    assert old != new
    status, body = key_status(stack, old)
    assert status == 401
    assert "email" not in body
    status, body = key_status(stack, new)
    assert status == 200
    assert body["email"] == ADMIN_EMAIL
