"""Measure login page load time and take login, chat and admin screenshots.

Used for the before/after comparison of the Svelte 5 migration
(docs/svelte5-migration.md, tasks 1.2 and 15.3). Runs against an already
running stack (docker compose, profiles keycloak,app) with the local Keycloak.

Usage:
  python scripts/measure-frontend.py --out .audit-reports/svelte5/before [--runs 5]

Environment:
  ROCKET_E2E_BASE_URL     Rocket Web URL (default http://localhost:17100)
  ROCKET_PASSWORD_ADMIN   password of "administrador" (environment or git-ignored .env)
The password is never printed.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIEWPORT = {"width": 1440, "height": 900}


def secret(name: str) -> str:
    value = os.environ.get(name)
    env_file = ROOT / ".env"
    if not value and env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                if k.strip() == name:
                    value = v.strip().strip('"')
    if not value:
        sys.exit(f"{name} is not set (environment or .env)")
    return value


def pass_intro(page) -> None:
    btn = page.locator(".rocket-intro button[aria-label]")
    try:
        btn.first.wait_for(state="visible", timeout=15000)
        btn.first.click()
        page.locator(".rocket-intro").first.wait_for(state="hidden", timeout=10000)
    except Exception:
        pass


def measure_login(browser, base: str) -> dict:
    """One cold load (fresh context, empty cache). Times in ms from navigation start."""
    ctx = browser.new_context(viewport=VIEWPORT)
    page = ctx.new_page()
    page.goto(f"{base}/auth", wait_until="load")
    nav = page.evaluate(
        "() => { const n = performance.getEntriesByType('navigation')[0];"
        " return {dcl: n.domContentLoadedEventEnd, load: n.loadEventEnd}; }"
    )
    btn = page.locator(".rocket-intro button[aria-label]").first
    intro_ms = None
    try:
        btn.wait_for(state="visible", timeout=15000)
        intro_ms = page.evaluate("() => performance.now()")
        btn.click()
    except Exception:
        pass
    page.get_by_role("button", name=re.compile("SSO")).first.wait_for(state="visible", timeout=20000)
    sso_ms = page.evaluate("() => performance.now()")
    ctx.close()
    return {"domContentLoaded": nav["dcl"], "load": nav["load"],
            "intro_button_visible": intro_ms, "sso_button_visible": sso_ms}


def screenshots(browser, base: str, out: Path) -> None:
    password = secret("ROCKET_PASSWORD_ADMIN")
    ctx = browser.new_context(viewport=VIEWPORT)
    page = ctx.new_page()
    page.goto(f"{base}/auth", wait_until="networkidle")
    pass_intro(page)
    sso = page.get_by_role("button", name=re.compile("SSO")).first
    sso.wait_for(state="visible", timeout=20000)
    page.wait_for_timeout(1000)
    page.screenshot(path=str(out / "login.png"))
    sso.click()
    page.wait_for_selector("#username", timeout=20000)
    page.fill("#username", "administrador")
    page.fill("#password", password)
    page.click("#kc-login")
    page.wait_for_url(lambda u: u.startswith(base) and "/auth" not in u, timeout=30000)
    page.wait_for_function("() => !!localStorage.token", timeout=15000)
    page.goto(f"{base}/", wait_until="networkidle")
    page.wait_for_timeout(2000)
    page.screenshot(path=str(out / "chat.png"))
    page.goto(f"{base}/admin/settings", wait_until="networkidle")
    page.wait_for_timeout(2000)
    page.screenshot(path=str(out / "admin.png"))
    ctx.close()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--runs", type=int, default=5)
    args = ap.parse_args()
    base = os.environ.get("ROCKET_E2E_BASE_URL", "http://localhost:17100").rstrip("/")
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)

    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        measure_login(browser, base)  # warm-up of the server, not counted
        runs = [measure_login(browser, base) for _ in range(args.runs)]
        screenshots(browser, base, out)
        browser.close()

    keys = ["domContentLoaded", "load", "intro_button_visible", "sso_button_visible"]
    median = {k: round(statistics.median(r[k] for r in runs if r[k] is not None), 1)
              for k in keys if any(r[k] is not None for r in runs)}
    result = {"base_url": base, "runs": runs, "median_ms": median}
    (out / "login-load.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"median_ms": median}, indent=2))


if __name__ == "__main__":
    main()
