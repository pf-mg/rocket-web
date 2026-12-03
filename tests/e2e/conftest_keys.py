"""Shared fixtures for test_e2e_keys.py and test_e2e_domains.py.

Imported explicitly by those modules (not a conftest.py, to avoid clashing with
the files written by task 11.1 in the same directory).
"""

from __future__ import annotations

import pytest

from helpers_keys import ADMIN_EMAIL, Stack, login, login_succeeded, require_browser, require_docker_image


@pytest.fixture(scope="module")
def browser_and_stack():
    image = require_docker_image()
    pw, browser = require_browser()
    stack = Stack(image).start()
    try:
        yield browser, stack
    finally:
        stack.stop()
        browser.close()
        pw.stop()


@pytest.fixture(scope="module")
def admin(browser_and_stack):
    """Context of the first SSO user, who becomes admin in Open WebUI."""
    browser, stack = browser_and_stack
    ctx = login(browser, stack, ADMIN_EMAIL)
    assert login_succeeded(ctx), "first SSO login must create a session"
    yield ctx
    ctx.close()
