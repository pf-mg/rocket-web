"""Safe HTTP client of Rocket Web (Own_Fix).

Written from the descriptions of advisories GHSA-c6xv-rcvw-v685,
GHSA-rh5x-h6pp-cjj6, GHSA-jrfp-m64g-pcwv, GHSA-82r6-c5jm-f3mw,
GHSA-h6x2-583h-x99r, GHSA-qg3f-8x3j-ggf2, GHSA-4v7r-f4w8-8972,
GHSA-8w7q-q5jp-jvgx and GHSA-34r3-9m95-vq73, without looking at code of
versions after the base version (v0.6.5).

Contents:

- ``is_blocked_ip``: address classification (loopback, private, link-local,
  CGNAT, multicast, reserved, cloud metadata, IPv4-mapped, NAT64, 6to4,
  Teredo);
- ``validate_destination``: checks scheme, credentials and every resolved
  address, and returns the resolved destination;
- ``safe_get``: GET that connects to the validated IP (no second DNS lookup),
  keeps the original name in SNI and ``Host``, follows redirects by hand
  re-validating each hop, and limits the decompressed response size;
- ``host_allowed``: host filter by whole labels.

Only the standard library is imported at the top; ``aiohttp`` is imported
inside ``safe_get``.
"""

import asyncio
import ipaddress
import re
import socket
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, List, Optional, Sequence
from urllib.parse import urljoin, urlparse

ALLOWED_URL_SCHEMES = ("http", "https")
DEFAULT_MAX_BYTES = 10 * 1024 * 1024
DEFAULT_TIMEOUT = 15.0

# Addresses that are not global on every network, or deserve an explicit entry:
# the Azure platform channel (GHSA-34r3-9m95-vq73) and AWS IPv6 metadata.
_EXTRA_BLOCKED = (
    ipaddress.ip_network("168.63.129.16/32"),
    ipaddress.ip_network("169.254.169.254/32"),
    ipaddress.ip_network("fd00:ec2::254/128"),
    ipaddress.ip_network("100.64.0.0/10"),
)
_NAT64 = ipaddress.ip_network("64:ff9b::/96")
_NUMERIC_HOST = re.compile(r"^[0-9a-fx.]+$", re.IGNORECASE)


class UnsafeURLError(ValueError):
    """Refused destination, too many redirects or response too large."""


def is_blocked_ip(address: str) -> bool:
    """True if the address is not a safe public destination."""
    try:
        ip = ipaddress.ip_address(address.split("%", 1)[0])
    except ValueError:
        return True  # not parseable: block

    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped is not None:
            return is_blocked_ip(str(ip.ipv4_mapped))
        if ip in _NAT64:
            return is_blocked_ip(str(ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)))
        if ip.sixtofour is not None:
            return is_blocked_ip(str(ip.sixtofour))
        if ip.teredo is not None:
            return True

    if not ip.is_global:
        return True
    if ip.is_multicast or ip.is_loopback or ip.is_link_local or ip.is_unspecified:
        return True
    return any(ip.version == n.version and ip in n for n in _EXTRA_BLOCKED)


def _numeric_host_to_ip(host: str) -> Optional[str]:
    """Normalizes numeric IPv4 forms (decimal, octal, hexadecimal,
    shortened). Returns the dotted address, or None if not numeric."""
    if not _NUMERIC_HOST.match(host) or not re.search(r"\d", host):
        return None
    parts = host.split(".")
    if parts and parts[-1] == "":
        parts = parts[:-1]
    if not 1 <= len(parts) <= 4:
        return None
    values = []
    for p in parts:
        try:
            if p.lower().startswith("0x"):
                values.append(int(p[2:] or "0", 16))
            elif len(p) > 1 and p.startswith("0"):
                values.append(int(p, 8))
            else:
                values.append(int(p, 10))
        except ValueError:
            return None
    *head, last = values
    if any(v > 255 for v in head) or last >= 256 ** (4 - len(head)):
        return None
    n = last
    for i, v in enumerate(head):
        n |= v << (8 * (3 - i))
    return str(ipaddress.IPv4Address(n))


def _default_resolver(host: str) -> List[str]:
    infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    seen: List[str] = []
    for info in infos:
        addr = info[4][0]
        if addr not in seen:
            seen.append(addr)
    return seen


@dataclass(frozen=True)
class ResolvedTarget:
    url: str
    scheme: str
    host: str
    port: int
    addresses: tuple = field(default_factory=tuple)

    @property
    def pinned_ip(self) -> str:
        return self.addresses[0]


def validate_destination(
    url: str, resolver: Optional[Callable[[str], Iterable[str]]] = None
) -> ResolvedTarget:
    """Validates the URL and returns the resolved destination. Raises ``UnsafeURLError``.

    Accepts only http and https, without credentials. Every resolved address
    must be public.
    """
    if not isinstance(url, str) or not url.strip():
        raise UnsafeURLError("Invalid URL")
    try:
        parsed = urlparse(url)
        port = parsed.port
        host = parsed.hostname
    except ValueError:
        raise UnsafeURLError("Invalid URL")
    scheme = parsed.scheme.lower()
    if scheme not in ALLOWED_URL_SCHEMES:
        raise UnsafeURLError("URL scheme not allowed")
    if not host or parsed.username is not None or parsed.password is not None:
        raise UnsafeURLError("Invalid URL destination")
    if port is None:
        port = 443 if scheme == "https" else 80

    host = host.rstrip(".") or host
    numeric = _numeric_host_to_ip(host)
    if numeric is not None:
        addresses = [numeric]
    else:
        try:
            ipaddress.ip_address(host)
            addresses = [host]
        except ValueError:
            try:
                addresses = list((resolver or _default_resolver)(host))
            except OSError:
                raise UnsafeURLError("Host not resolved")
    if not addresses:
        raise UnsafeURLError("Host not resolved")
    for addr in addresses:
        if is_blocked_ip(addr):
            raise UnsafeURLError("Network destination not allowed")
    return ResolvedTarget(
        url=url, scheme=scheme, host=host, port=port, addresses=tuple(addresses)
    )


# --------------------------------------------------------------------------
# Host filter (GHSA-qg3f-8x3j-ggf2)
# --------------------------------------------------------------------------
def _extract_host(host_or_url: str) -> str:
    text = host_or_url.strip()
    if "://" in text:
        try:
            return (urlparse(text).hostname or "").lower().rstrip(".")
        except ValueError:
            return ""
    text = re.split(r"[/?#]", text, maxsplit=1)[0]
    text = text.rsplit("@", 1)[-1]
    if text.startswith("["):
        return text[1:].split("]", 1)[0].lower()
    return text.split(":", 1)[0].lower().rstrip(".")


def _covers(entry: str, host: str) -> bool:
    e = entry.strip().lower().strip(".").split(".")
    h = host.split(".")
    return bool(e) and e != [""] and len(h) >= len(e) and h[len(h) - len(e):] == e


def host_allowed(host_or_url: str, filter_list: Optional[Sequence[str]]) -> bool:
    """Filter by whole labels.

    ``example.com`` covers ``example.com`` and ``a.example.com``, never
    ``example.com.evil.net`` or ``notexample.com``. Entries starting with ``!``
    block. Without allow entries, only the blocks apply. Credentials, port,
    path and query are not compared.
    """
    if not filter_list:
        return True
    host = _extract_host(host_or_url)
    if not host:
        return False
    allow = [x for x in filter_list if not x.startswith("!")]
    block = [x[1:] for x in filter_list if x.startswith("!")]
    if any(_covers(b, host) for b in block):
        return False
    return not allow or any(_covers(a, host) for a in allow)


# --------------------------------------------------------------------------
# Safe GET
# --------------------------------------------------------------------------
@dataclass
class SafeResponse:
    status: int
    headers: Dict[str, str]
    content: bytes
    final_url: str

    @property
    def text(self) -> str:
        return self.content.decode("utf-8", errors="replace")


def _pin_address(ip: str) -> str:
    """Address the connection goes to. Identity in production; tests replace
    this function to stay offline."""
    return ip


async def _get_once(
    target: ResolvedTarget, headers, timeout: float, max_bytes: int, verify_ssl
):
    import aiohttp
    from aiohttp.abc import AbstractResolver

    ip = _pin_address(target.pinned_ip)

    class _PinnedResolver(AbstractResolver):
        async def resolve(self, host, port=0, family=socket.AF_INET):
            fam = socket.AF_INET6 if ":" in ip else socket.AF_INET
            return [
                {
                    "hostname": host,
                    "host": ip,
                    "port": port,
                    "family": fam,
                    "proto": 0,
                    "flags": socket.AI_NUMERICHOST,
                }
            ]

        async def close(self):
            pass

    connector = aiohttp.TCPConnector(
        resolver=_PinnedResolver(), use_dns_cache=False, ssl=verify_ssl
    )
    client_timeout = aiohttp.ClientTimeout(total=timeout)
    async with aiohttp.ClientSession(
        connector=connector, timeout=client_timeout, trust_env=False
    ) as session:
        async with session.get(
            target.url, headers=headers, allow_redirects=False
        ) as resp:
            if 300 <= resp.status < 400 and resp.headers.get("Location"):
                return resp.status, dict(resp.headers), b"", resp.headers["Location"]
            declared = resp.headers.get("Content-Length")
            if (
                declared
                and declared.isdigit()
                and not resp.headers.get("Content-Encoding")
                and int(declared) > max_bytes
            ):
                raise UnsafeURLError("Response too large")
            chunks, total = [], 0
            # The stream is already decompressed, so the limit applies to the
            # final content (protects against gzip bombs).
            async for chunk in resp.content.iter_chunked(64 * 1024):
                total += len(chunk)
                if total > max_bytes:
                    raise UnsafeURLError("Response too large")
                chunks.append(chunk)
            return resp.status, dict(resp.headers), b"".join(chunks), None


def _origin(url: str):
    p = urlparse(url)
    return (p.scheme.lower(), (p.hostname or "").lower(), p.port)


async def safe_get(
    url: str,
    *,
    max_redirects: int = 5,
    timeout: float = DEFAULT_TIMEOUT,
    max_bytes: int = DEFAULT_MAX_BYTES,
    headers: Optional[Dict[str, str]] = None,
    verify_ssl: bool = True,
    resolver: Optional[Callable[[str], Iterable[str]]] = None,
) -> SafeResponse:
    """GET with a validated, pinned destination. Raises ``UnsafeURLError`` when the
    destination (or any hop) is internal, or when the redirect or size limit
    is exceeded."""
    current = url
    origin = _origin(url)
    loop = asyncio.get_running_loop()
    for _ in range(max_redirects + 1):
        # The (blocking) lookup runs outside the loop; the validated IP is the one
        # that receives the connection.
        target = await loop.run_in_executor(
            None, lambda u=current: validate_destination(u, resolver)
        )
        # Caller headers (for example a token) go only to the original origin,
        # never to a redirect target.
        hop_headers = headers if _origin(current) == origin else None
        status, hdrs, body, location = await _get_once(
            target, hop_headers, timeout, max_bytes, bool(verify_ssl)
        )
        if location is not None:
            current = urljoin(current, location)
            continue
        return SafeResponse(status=status, headers=hdrs, content=body, final_url=current)
    raise UnsafeURLError("Too many redirects")


def safe_get_sync(url: str, **kwargs) -> SafeResponse:
    """Synchronous version, for code running in threads without an event loop."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(safe_get(url, **kwargs))
    # Called from inside a loop (async handler): run in another thread.
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(lambda: asyncio.run(safe_get(url, **kwargs))).result()
