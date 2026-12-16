"""TLS policy of Rocket Web: clear-text rules and the combined trust bundle.

Standalone on purpose (standard library only): ``backend/start.py`` loads it by path, before the app
imports ``aiohttp``, ``requests``, ``httpx`` or authlib, so every outgoing call verifies against
system roots + the platform Trust_Bundle.
"""
from __future__ import annotations

import ipaddress
import os
import ssl
import tempfile
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Final
from urllib.parse import urlsplit

# Listener modes served over TLS. Anything else (``off``, ``false``, empty) is clear text.
TLS_MODES: Final = frozenset({"files", "internal", "true", "acme"})

# Settings that hold a URL the backend calls. A semicolon separates the entries of the *_URLS ones.
URL_SETTINGS: Final = (
    "WEBUI_URL",
    "OPENID_PROVIDER_URL",
    "OPENAI_API_BASE_URL",
    "OPENAI_API_BASE_URLS",
)

# Docker service names of the Rocket Web stack; ROCKET_WEB_SERVICE_NAMES (comma separated) replaces them.
DEFAULT_SERVICE_NAMES: Final = ("keycloak", "app", "postgres", "proxy")

# Variables that make the HTTP clients of the app use the combined bundle.
CA_ENV_VARS: Final = ("SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE")

BUNDLE_NAME: Final = "rocket-ca-bundle.pem"


class TlsConfigError(Exception):
    """A TLS setting is unsafe or unusable. ``setting`` names it for the operator."""

    def __init__(self, setting: str, reason: str):
        super().__init__(f"{setting}: {reason}")
        self.setting = setting
        self.reason = reason


def _host_of(url_or_host: str) -> str:
    """Host of a URL, ``host:port`` or bare host (IPv6 with or without brackets)."""
    text = url_or_host.strip()
    if "://" not in text:
        try:
            ipaddress.ip_address(text.strip("[]"))
        except ValueError:
            text = "//" + text
        else:
            return text.strip("[]")
    try:
        host = urlsplit(text).hostname
    except ValueError:
        return ""
    return host or ""


def _is_loopback(host: str) -> bool:
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host.strip("[]")).is_loopback
    except ValueError:
        return False


def clear_text_allowed(url_or_host: str, service_names: Iterable[str] = ()) -> bool:
    """True only for ``localhost``, loopback addresses and the given Docker service names."""
    host = _host_of(url_or_host)
    if not host:
        return False
    if _is_loopback(host):
        return True
    return host.lower() in {name.lower() for name in service_names}


def is_https(url: str) -> bool:
    return url.strip().lower().startswith("https://")


def _is_clear_text_url(url: str) -> bool:
    return url.strip().lower().startswith(("http://", "ws://"))


def service_names(env: Mapping[str, str]) -> tuple[str, ...]:
    raw = env.get("ROCKET_WEB_SERVICE_NAMES")
    if raw is None:
        return DEFAULT_SERVICE_NAMES
    return tuple(part.strip() for part in raw.split(",") if part.strip())


def check_policy(env: Mapping[str, str]) -> None:
    """Raise TlsConfigError for the first setting that would send clear text off loopback."""
    mode = env.get("ROCKET_WEB_TLS", "").strip().lower()
    bind = env.get("ROCKET_WEB_BIND", "").strip()
    if mode and mode not in TLS_MODES and bind and not _is_loopback(_host_of(bind)):
        raise TlsConfigError("ROCKET_WEB_TLS", "TLS is off but ROCKET_WEB_BIND is not a loopback address")
    services = service_names(env)
    for setting in URL_SETTINGS:
        for url in (part for part in env.get(setting, "").split(";") if part.strip()):
            if _is_clear_text_url(url) and not clear_text_allowed(url, services):
                raise TlsConfigError(
                    setting, "clear text is allowed only to loopback or a service of the same Docker network"
                )


def secure_cookie_env(env: Mapping[str, str]) -> dict[str, str]:
    """Cookie settings to force when the public URL (WEBUI_URL) is HTTPS."""
    if is_https(env.get("WEBUI_URL", "")):
        return {"WEBUI_SESSION_COOKIE_SECURE": "true", "WEBUI_AUTH_COOKIE_SECURE": "true"}
    return {}


def _system_roots_pem() -> str:
    """PEM text of the system roots: compiled-in OpenSSL file, then certifi, then the loaded store."""
    cafile = ssl.get_default_verify_paths().openssl_cafile
    if cafile and Path(cafile).is_file():
        return Path(cafile).read_text(encoding="ascii", errors="ignore")
    try:
        import certifi

        return Path(certifi.where()).read_text(encoding="ascii", errors="ignore")
    except ImportError:
        pass
    store = ssl.create_default_context().get_ca_certs(binary_form=True)
    return "".join(ssl.DER_cert_to_PEM_cert(der) for der in store)


def build_combined_bundle(trust_bundle: str | Path, out_path: str | Path) -> Path:
    """Write system roots + the Trust_Bundle to ``out_path`` (atomically) and return it."""
    source = Path(trust_bundle)
    if not source.is_file():
        raise TlsConfigError("ROCKET_WEB_TRUST_BUNDLE", "file not found")
    extra = source.read_text(encoding="ascii", errors="ignore")
    if "-----BEGIN CERTIFICATE-----" not in extra:
        raise TlsConfigError("ROCKET_WEB_TRUST_BUNDLE", "file holds no PEM certificate")
    combined = _system_roots_pem().rstrip("\n") + "\n" + extra.rstrip("\n") + "\n"
    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=".bundle-")
    try:
        with os.fdopen(fd, "w", encoding="ascii") as handle:
            handle.write(combined)
        os.chmod(tmp, 0o644)
        os.replace(tmp, target)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return target


def trust_env(env: Mapping[str, str], data_dir: str | Path) -> dict[str, str]:
    """Environment variables that point every HTTP client at the combined bundle.

    Empty when ROCKET_WEB_TRUST_BUNDLE is unset (only the system roots apply).
    """
    bundle = env.get("ROCKET_WEB_TRUST_BUNDLE", "").strip()
    if not bundle:
        return {}
    combined = str(build_combined_bundle(bundle, Path(data_dir) / BUNDLE_NAME))
    return {name: combined for name in CA_ENV_VARS}


def apply_to_environ(environ: dict | None = None, data_dir: str | Path | None = None) -> None:
    """Export the combined bundle into ``os.environ``; call before importing HTTP clients."""
    target = os.environ if environ is None else environ
    base = data_dir or target.get("DATA_DIR") or Path(__file__).resolve().parents[2] / "data"
    target.update(trust_env(target, base))
