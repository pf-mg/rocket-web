"""Optional IP_Allowlist for the SSO return (/oauth/*/callback). Rocket-specific.

Disabled by default (no restriction). When ENABLE_IP_ALLOWLIST is true, requests
to the OAuth callback from an IP outside IP_ALLOWLIST_RANGES (comma-separated
CIDR) get a 403 before reaching oauth.py, so no session is created.

The decision logic lives in pure functions (no I/O, no globals) so it can be
tested directly.

The client IP is request.client.host. Forwarded headers are NOT trusted here;
behind a reverse proxy run uvicorn with --proxy-headers and
--forwarded-allow-ips set to the proxy, or enforce the allowlist in the proxy.
"""

import ipaddress
import logging
import os
import re
from typing import Iterable, List, Optional, Union

from typing import Any as ASGIApp, Any as Receive, Any as Scope, Any as Send

log = logging.getLogger(__name__)

CALLBACK_PATH_RE = re.compile(r"^/oauth/[^/]+/(?:login/)?callback/?$")

Network = Union[ipaddress.IPv4Network, ipaddress.IPv6Network]


def parse_ranges(raw: Optional[str]) -> List[Network]:
    """Parse comma-separated CIDR strings. Raises ValueError on an invalid entry."""
    networks: List[Network] = []
    for part in (raw or "").split(","):
        part = part.strip()
        if part:
            networks.append(ipaddress.ip_network(part, strict=False))
    return networks


def is_ip_allowed(client_ip: Optional[str], ranges: Iterable[Network]) -> bool:
    """True iff client_ip is a valid IP inside at least one range.

    Fails closed: a missing/invalid IP or an empty range list is denied.
    """
    if not client_ip:
        return False
    try:
        ip = ipaddress.ip_address(client_ip.strip())
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return any(ip.version == net.version and ip in net for net in ranges)


def is_callback_path(path: str) -> bool:
    return bool(CALLBACK_PATH_RE.match(path))


def should_block(
    path: str, client_ip: Optional[str], enabled: bool, ranges: Iterable[Network]
) -> bool:
    """True iff the request must be answered with 403."""
    if not enabled or not is_callback_path(path):
        return False
    return not is_ip_allowed(client_ip, ranges)


def _env_bool(name: str) -> bool:
    return os.environ.get(name, "false").strip().lower() in ("1", "true", "yes", "on")


class IPAllowlistMiddleware:
    """ASGI middleware; config is read once at construction."""

    def __init__(
        self,
        app: ASGIApp,
        enabled: Optional[bool] = None,
        ranges: Optional[str] = None,
    ):
        self.app = app
        self.enabled = _env_bool("ENABLE_IP_ALLOWLIST") if enabled is None else enabled
        raw = os.environ.get("IP_ALLOWLIST_RANGES", "") if ranges is None else ranges
        try:
            self.ranges = parse_ranges(raw)
        except ValueError:
            # Invalid configuration with the feature on: deny every callback.
            log.error("IP_ALLOWLIST_RANGES is invalid; denying all OAuth callbacks")
            self.ranges = []
        if self.enabled and not self.ranges:
            log.warning("ENABLE_IP_ALLOWLIST is on but no valid ranges are set")

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] == "http" and self.enabled:
            client = scope.get("client")
            client_ip = client[0] if client else None
            if should_block(scope.get("path", ""), client_ip, True, self.ranges):
                from starlette.responses import JSONResponse

                log.warning("OAuth callback denied by IP_Allowlist: %s", client_ip)
                response = JSONResponse(
                    status_code=403, content={"detail": "Access denied"}
                )
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)
