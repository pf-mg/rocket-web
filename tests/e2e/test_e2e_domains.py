"""E2E: Allowed_Domains enforcement and runtime edit (task 11.2).

Validates: Requirements 13.11

The domain list is changed with PUT /api/v1/rocket/allowed-domains, the same
call the admin panel (General.svelte) makes on save. The panel form itself is
not driven by the browser here.

Needs a built image, Docker and Chromium; otherwise every test is skipped with
the reason (see helpers_keys.py). Run: pytest web/tests/e2e/test_e2e_domains.py -rs
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from conftest_keys import admin, browser_and_stack  # noqa: E402,F401
from helpers_keys import ALLOWED_DOMAIN, OUTSIDE_DOMAIN, login, login_succeeded  # noqa: E402


def _set_domains(admin_ctx, stack, domains: list[str]) -> None:
    res = admin_ctx.request.put(
        f"{stack.base_url}/api/v1/rocket/allowed-domains", data={"domains": domains}
    )
    assert res.ok, res.status
    assert res.json()["domains"] == domains


def _try_login(browser, stack, email: str) -> bool:
    ctx = login(browser, stack, email)
    try:
        return login_succeeded(ctx)
    finally:
        ctx.close()


def test_allowed_domain_enters(browser_and_stack, admin):
    browser, stack = browser_and_stack
    _set_domains(admin, stack, [ALLOWED_DOMAIN])
    assert _try_login(browser, stack, f"inside1@{ALLOWED_DOMAIN}")


def test_domain_outside_list_is_rejected(browser_and_stack, admin):
    browser, stack = browser_and_stack
    _set_domains(admin, stack, [ALLOWED_DOMAIN])
    assert not _try_login(browser, stack, f"outsider@{OUTSIDE_DOMAIN}")


def test_empty_list_accepts_any_domain(browser_and_stack, admin):
    browser, stack = browser_and_stack
    _set_domains(admin, stack, [])
    assert _try_login(browser, stack, f"anyone@{OUTSIDE_DOMAIN}")


def test_panel_edit_takes_effect_without_restart(browser_and_stack, admin):
    browser, stack = browser_and_stack
    started = stack.started_at()

    _set_domains(admin, stack, [ALLOWED_DOMAIN])
    assert not _try_login(browser, stack, f"late@{OUTSIDE_DOMAIN}")

    _set_domains(admin, stack, [OUTSIDE_DOMAIN])
    assert _try_login(browser, stack, f"late@{OUTSIDE_DOMAIN}")
    assert not _try_login(browser, stack, f"other@{ALLOWED_DOMAIN}")

    assert stack.started_at() == started, "container restarted during the test"
