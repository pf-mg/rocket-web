"""Cliente HTTP seguro do Rocket Web (Own_Fix, spec rocket-web-hardening, seção 3).

Escrito a partir da descrição dos advisories GHSA-c6xv-rcvw-v685,
GHSA-rh5x-h6pp-cjj6, GHSA-jrfp-m64g-pcwv, GHSA-82r6-c5jm-f3mw,
GHSA-h6x2-583h-x99r, GHSA-qg3f-8x3j-ggf2, GHSA-4v7r-f4w8-8972,
GHSA-8w7q-q5jp-jvgx e GHSA-34r3-9m95-vq73, sem consultar código de versões
posteriores à Base_Version (v0.6.5).

Contém:

- ``is_blocked_ip``: classificação de endereços (loopback, privados, link-local,
  CGNAT, multicast, reservados, metadados de nuvem, IPv4 mapeado, NAT64, 6to4,
  Teredo);
- ``validate_destination``: valida esquema, credenciais e todos os endereços
  resolvidos, e devolve o destino já resolvido;
- ``safe_get``: GET que conecta no IP validado (sem segunda resolução de DNS),
  mantém o nome original no SNI e no ``Host``, segue redirecionamentos
  manualmente revalidando cada salto e limita o tamanho da resposta já
  descomprimida;
- ``host_allowed``: filtro de hosts por rótulos inteiros.

Só a biblioteca padrão é importada no topo; ``aiohttp`` entra dentro de
``safe_get``.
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

# Endereços que não são globais em todas as redes, ou que merecem nome próprio:
# canal de plataforma do Azure (GHSA-34r3-9m95-vq73), metadados AWS IPv6.
_EXTRA_BLOCKED = (
    ipaddress.ip_network("168.63.129.16/32"),
    ipaddress.ip_network("169.254.169.254/32"),
    ipaddress.ip_network("fd00:ec2::254/128"),
    ipaddress.ip_network("100.64.0.0/10"),
)
_NAT64 = ipaddress.ip_network("64:ff9b::/96")
_NUMERIC_HOST = re.compile(r"^[0-9a-fx.]+$", re.IGNORECASE)


class UnsafeURLError(ValueError):
    """Destino recusado, redirecionamento demais ou resposta grande demais."""


def is_blocked_ip(address: str) -> bool:
    """Verdadeiro se o endereço não é um destino público seguro."""
    try:
        ip = ipaddress.ip_address(address.split("%", 1)[0])
    except ValueError:
        return True  # não interpretável: bloquear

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
    """Normaliza formas numéricas de IPv4 (decimal, octal, hexadecimal,
    abreviadas). Devolve o endereço pontuado ou None se não for numérico."""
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
    """Valida a URL e devolve o destino resolvido. Levanta ``UnsafeURLError``.

    Aceita só http e https, sem credenciais. Todos os endereços resolvidos
    precisam ser públicos.
    """
    if not isinstance(url, str) or not url.strip():
        raise UnsafeURLError("URL inválida")
    try:
        parsed = urlparse(url)
        port = parsed.port
        host = parsed.hostname
    except ValueError:
        raise UnsafeURLError("URL inválida")
    scheme = parsed.scheme.lower()
    if scheme not in ALLOWED_URL_SCHEMES:
        raise UnsafeURLError("Esquema de URL não permitido")
    if not host or parsed.username is not None or parsed.password is not None:
        raise UnsafeURLError("Destino de URL inválido")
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
                raise UnsafeURLError("Host não resolvido")
    if not addresses:
        raise UnsafeURLError("Host não resolvido")
    for addr in addresses:
        if is_blocked_ip(addr):
            raise UnsafeURLError("Destino de rede não permitido")
    return ResolvedTarget(
        url=url, scheme=scheme, host=host, port=port, addresses=tuple(addresses)
    )


# --------------------------------------------------------------------------
# Filtro de hosts (GHSA-qg3f-8x3j-ggf2)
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
    """Filtro por rótulos inteiros.

    ``exemplo.com`` cobre ``exemplo.com`` e ``a.exemplo.com``, nunca
    ``exemplo.com.mal.net`` nem ``naoexemplo.com``. Entradas com ``!``
    bloqueiam. Sem entradas de permissão, só os bloqueios valem. Credenciais,
    porta, caminho e consulta não entram na comparação.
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
# GET seguro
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
    """Endereço em que a conexão é feita. Identidade em produção; os testes
    trocam esta função para manter a execução offline."""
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
                raise UnsafeURLError("Resposta grande demais")
            chunks, total = [], 0
            # O fluxo já vem descomprimido, então o limite vale para o
            # conteúdo final (protege contra bombas gzip).
            async for chunk in resp.content.iter_chunked(64 * 1024):
                total += len(chunk)
                if total > max_bytes:
                    raise UnsafeURLError("Resposta grande demais")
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
    """GET com destino validado e fixado. Levanta ``UnsafeURLError`` quando o
    destino (ou algum salto) é interno, ao exceder os redirecionamentos ou o
    tamanho máximo."""
    current = url
    origin = _origin(url)
    loop = asyncio.get_running_loop()
    for _ in range(max_redirects + 1):
        # A resolução (bloqueante) roda fora do loop; o IP validado é o que
        # recebe a conexão.
        target = await loop.run_in_executor(
            None, lambda u=current: validate_destination(u, resolver)
        )
        # Cabeçalhos do chamador (por exemplo, um token) só vão para a origem
        # original, nunca para o destino de um redirecionamento.
        hop_headers = headers if _origin(current) == origin else None
        status, hdrs, body, location = await _get_once(
            target, hop_headers, timeout, max_bytes, bool(verify_ssl)
        )
        if location is not None:
            current = urljoin(current, location)
            continue
        return SafeResponse(status=status, headers=hdrs, content=body, final_url=current)
    raise UnsafeURLError("Redirecionamentos demais")


def safe_get_sync(url: str, **kwargs) -> SafeResponse:
    """Versão síncrona, para código que roda em threads sem loop de eventos."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(safe_get(url, **kwargs))
    # Chamado de dentro de um loop (handler async): roda em outra thread.
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(lambda: asyncio.run(safe_get(url, **kwargs))).result()
