"""Revocation_Signal sender (Own_Addition): tells the Pleiades Gateway to drop cached key validations.

``POST <gateway>/v1/pleiades/key-revocations`` with ``Authorization: Bearer <service key>`` and
``{"user_id": "<uuid>"}``. The gateway URL and the service key are the first entry of
``OPENAI_API_BASE_URLS`` / ``OPENAI_API_KEYS``, the same pair Rocket Web uses to call the Gateway.
TLS verifies against system roots + the platform Trust_Bundle through ``REQUESTS_CA_BUNDLE`` /
``SSL_CERT_FILE`` (set by ``rocket_tls`` at start-up).

Delivery is best effort: it runs on a small worker pool with a short timeout, never raises, and a
failure is logged with the user id only (never the key). The key operation always completes.
"""
from __future__ import annotations

import logging
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

import requests

from open_webui.utils.rocket_tls import clear_text_allowed, service_names

log = logging.getLogger(__name__)

REVOCATION_PATH = "/v1/pleiades/key-revocations"
TIMEOUT_SECONDS = 3.0
# One expired key is met on every request that carries it; signal it once per interval.
EXPIRY_DEDUPE_SECONDS = 60

_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="rocket-revocation")
_expiry_lock = threading.Lock()
_expiry_sent: dict[str, float] = {}


def revocation_url(base_url: str) -> str:
    """Gateway revocation URL from an OpenAI-style base URL (``https://host:4000/v1``)."""
    root = base_url.strip().rstrip("/")
    if root.endswith("/v1"):
        root = root[: -len("/v1")]
    return root + REVOCATION_PATH


def _gateway_settings() -> tuple[str, str]:
    """(base URL, service key) of the first configured backend; empty strings when unset."""
    from open_webui.config import OPENAI_API_BASE_URLS, OPENAI_API_KEYS

    urls = list(OPENAI_API_BASE_URLS.value or [])
    keys = list(OPENAI_API_KEYS.value or [])
    base = urls[0] if urls else ""
    key = keys[0] if keys else ""
    return base, key


def _deliver(user_id: str) -> bool:
    try:
        base, key = _gateway_settings()
        if not base or not key:
            log.warning("key revocation not sent for user %s: gateway URL or service key not set", user_id)
            return False
        url = revocation_url(base)
        if url.lower().startswith("http://") and not clear_text_allowed(url, service_names(os.environ)):
            log.warning("key revocation not sent for user %s: clear text to a non-local gateway", user_id)
            return False
        response = requests.post(
            url,
            json={"user_id": user_id},
            headers={"Authorization": f"Bearer {key}"},
            timeout=TIMEOUT_SECONDS,
            allow_redirects=False,
        )
        if response.status_code != 204:
            log.warning("key revocation for user %s refused: HTTP %s", user_id, response.status_code)
            return False
        return True
    except Exception as exc:  # noqa: BLE001 - delivery must never block the key operation
        # Only the exception type: its text can echo the URL, never the key.
        log.warning("key revocation for user %s failed: %s", user_id, type(exc).__name__)
        return False


def send_revocation(user_id: Optional[str]) -> None:
    """Queue the Revocation_Signal for ``user_id``; returns at once and never raises."""
    if not user_id:
        return
    try:
        _executor.submit(_deliver, str(user_id))
    except Exception as exc:  # noqa: BLE001
        log.warning("key revocation for user %s not queued: %s", user_id, type(exc).__name__)


def send_expiry_revocation(user_id: Optional[str], now: Optional[float] = None) -> None:
    """Signal an expired key, at most once per ``EXPIRY_DEDUPE_SECONDS`` for each user."""
    if not user_id:
        return
    moment = time.monotonic() if now is None else now
    with _expiry_lock:
        last = _expiry_sent.get(user_id)
        if last is not None and moment - last < EXPIRY_DEDUPE_SECONDS:
            return
        _expiry_sent[user_id] = moment
        if len(_expiry_sent) > 4096:
            for stale in [u for u, t in _expiry_sent.items() if moment - t >= EXPIRY_DEDUPE_SECONDS]:
                del _expiry_sent[stale]
    send_revocation(user_id)
