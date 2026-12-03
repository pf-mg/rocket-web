"""Mock_OIDC: simulated OIDC provider for tests (stdlib only, no real provider).

Endpoints: discovery, authorize, token, userinfo, JWKS.
Only reserved values are used (example.com / example.org).

Scenarios (``MockOIDC.scenario`` or ``?scenario=`` on authorize):
  success         valid id_token for ``email`` (inside the allowed domain)
  error           authorize redirects with error=server_error, no code
  denied          authorize redirects with error=access_denied (consent denied)
  invalid_token   token endpoint returns an id_token with a corrupted signature
  domain_outside  valid id_token for an e-mail outside the allowed domain list
"""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

SCENARIOS = ("success", "error", "denied", "invalid_token", "domain_outside")

ALLOWED_DOMAIN = "example.com"
OUTSIDE_DOMAIN = "outside.example.org"
DEFAULT_EMAIL = f"user@{ALLOWED_DOMAIN}"
DEFAULT_CLIENT_ID = "test-client-id"
DEFAULT_CLIENT_SECRET = "test-client-secret"  # placeholder, not a real secret

_SHA256_PREFIX = bytes.fromhex("3031300d060960864801650304020105000420")


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _is_probable_prime(n: int, rounds: int = 24) -> bool:
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29):
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for _ in range(rounds):
        a = secrets.randbelow(n - 3) + 2
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def _gen_prime(bits: int) -> int:
    while True:
        c = secrets.randbits(bits) | (1 << (bits - 1)) | (1 << (bits - 2)) | 1
        if _is_probable_prime(c):
            return c


class RSAKey:
    """Minimal RS256 signing key generated at runtime (nothing committed)."""

    def __init__(self, bits: int = 2048, kid: str | None = None):
        e = 65537
        while True:
            p, q = _gen_prime(bits // 2), _gen_prime(bits // 2)
            if p == q:
                continue
            phi = (p - 1) * (q - 1)
            if phi % e:
                break
        self.n, self.e = p * q, e
        self.d = pow(e, -1, phi)
        self.size = (self.n.bit_length() + 7) // 8
        self.kid = kid or secrets.token_hex(8)

    def sign(self, message: bytes) -> bytes:
        digest = hashlib.sha256(message).digest()
        t = _SHA256_PREFIX + digest
        em = b"\x00\x01" + b"\xff" * (self.size - len(t) - 3) + b"\x00" + t
        return pow(int.from_bytes(em, "big"), self.d, self.n).to_bytes(self.size, "big")

    def jwk(self) -> dict:
        return {
            "kty": "RSA",
            "use": "sig",
            "alg": "RS256",
            "kid": self.kid,
            "n": _b64url(self.n.to_bytes(self.size, "big")),
            "e": _b64url(self.e.to_bytes(3, "big")),
        }


_key_cache: RSAKey | None = None
_key_lock = threading.Lock()


def shared_key() -> RSAKey:
    """Key generation is slow in pure Python; reuse one per process."""
    global _key_cache
    with _key_lock:
        if _key_cache is None:
            _key_cache = RSAKey()
        return _key_cache


def verify_rs256(token: str, jwk: dict) -> bool:
    """Verify a compact RS256 JWT signature against a JWK (used by tests)."""
    try:
        head, payload, sig = token.split(".")
        pad = lambda s: s + "=" * (-len(s) % 4)  # noqa: E731
        n = int.from_bytes(base64.urlsafe_b64decode(pad(jwk["n"])), "big")
        e = int.from_bytes(base64.urlsafe_b64decode(pad(jwk["e"])), "big")
        size = (n.bit_length() + 7) // 8
        em = pow(int.from_bytes(base64.urlsafe_b64decode(pad(sig)), "big"), e, n).to_bytes(size, "big")
        t = _SHA256_PREFIX + hashlib.sha256(f"{head}.{payload}".encode()).digest()
        return em == b"\x00\x01" + b"\xff" * (size - len(t) - 3) + b"\x00" + t
    except Exception:
        return False


class MockOIDC:
    def __init__(
        self,
        scenario: str = "success",
        email: str = DEFAULT_EMAIL,
        name: str = "Test User",
        client_id: str = DEFAULT_CLIENT_ID,
        client_secret: str = DEFAULT_CLIENT_SECRET,
        key: RSAKey | None = None,
    ):
        self.scenario = scenario
        self.email = email
        self.name = name
        self.client_id = client_id
        self.client_secret = client_secret
        self.key = key or shared_key()
        self.codes: dict[str, dict] = {}
        self.tokens: dict[str, dict] = {}
        self.requests: list[tuple[str, str]] = []
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    # -- lifecycle ---------------------------------------------------------
    @property
    def issuer(self) -> str:
        return f"http://127.0.0.1:{self._server.server_address[1]}"

    @property
    def discovery_url(self) -> str:
        return f"{self.issuer}/.well-known/openid-configuration"

    def start(self, host: str = "127.0.0.1", port: int = 0) -> "MockOIDC":
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):  # silence
                pass

            def do_GET(self):
                outer._handle(self, "GET")

            def do_POST(self):
                outer._handle(self, "POST")

        self._server = ThreadingHTTPServer((host, port), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def stop(self) -> None:
        if self._server:
            self._server.shutdown()
            self._server.server_close()
            self._server = None

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.stop()

    # -- tokens ------------------------------------------------------------
    def effective_email(self, scenario: str) -> str:
        if scenario == "domain_outside":
            return f"user@{OUTSIDE_DOMAIN}"
        return self.email

    def make_id_token(self, email: str, nonce: str | None = None, corrupt: bool = False) -> str:
        now = int(time.time())
        header = {"alg": "RS256", "typ": "JWT", "kid": self.key.kid}
        claims = {
            "iss": self.issuer,
            "sub": hashlib.sha256(email.encode()).hexdigest()[:24],
            "aud": self.client_id,
            "iat": now,
            "exp": now + 3600,
            "email": email,
            "email_verified": True,
            "name": self.name,
        }
        if nonce:
            claims["nonce"] = nonce
        h = _b64url(json.dumps(header, separators=(",", ":")).encode())
        p = _b64url(json.dumps(claims, separators=(",", ":")).encode())
        sig = bytearray(self.key.sign(f"{h}.{p}".encode()))
        if corrupt:
            sig[0] ^= 0xFF
            sig[-1] ^= 0xFF
        return f"{h}.{p}.{_b64url(bytes(sig))}"

    # -- request handling --------------------------------------------------
    def _send(self, h: BaseHTTPRequestHandler, status: int, body=None, headers=None):
        data = b"" if body is None else json.dumps(body).encode()
        h.send_response(status)
        if body is not None:
            h.send_header("Content-Type", "application/json")
        for k, v in (headers or {}).items():
            h.send_header(k, v)
        h.send_header("Content-Length", str(len(data)))
        h.end_headers()
        h.wfile.write(data)

    def _handle(self, h: BaseHTTPRequestHandler, method: str):
        url = urlparse(h.path)
        self.requests.append((method, url.path))
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        form: dict[str, str] = {}
        if method == "POST":
            raw = h.rfile.read(int(h.headers.get("Content-Length") or 0)).decode()
            form = {k: v[0] for k, v in parse_qs(raw).items()}
        iss = self.issuer
        if url.path == "/.well-known/openid-configuration":
            return self._send(h, 200, {
                "issuer": iss,
                "authorization_endpoint": f"{iss}/authorize",
                "token_endpoint": f"{iss}/token",
                "userinfo_endpoint": f"{iss}/userinfo",
                "jwks_uri": f"{iss}/jwks",
                "response_types_supported": ["code"],
                "subject_types_supported": ["public"],
                "id_token_signing_alg_values_supported": ["RS256"],
                "scopes_supported": ["openid", "email", "profile"],
                "token_endpoint_auth_methods_supported": ["client_secret_post", "client_secret_basic"],
                "claims_supported": ["sub", "email", "email_verified", "name"],
            })
        if url.path == "/jwks":
            return self._send(h, 200, {"keys": [self.key.jwk()]})
        if url.path == "/authorize":
            return self._authorize(h, q)
        if url.path == "/token" and method == "POST":
            return self._token(h, form)
        if url.path == "/userinfo":
            auth = h.headers.get("Authorization", "")
            info = self.tokens.get(auth.removeprefix("Bearer ").strip())
            if not info:
                return self._send(h, 401, {"error": "invalid_token"})
            return self._send(h, 200, {
                "sub": hashlib.sha256(info["email"].encode()).hexdigest()[:24],
                "email": info["email"], "email_verified": True, "name": self.name,
            })
        self._send(h, 404, {"error": "not_found"})

    def _authorize(self, h, q):
        redirect_uri = q.get("redirect_uri")
        if q.get("client_id") != self.client_id or not redirect_uri:
            return self._send(h, 400, {"error": "invalid_request"})
        scenario = q.get("scenario", self.scenario)
        params: dict[str, str] = {}
        if q.get("state"):
            params["state"] = q["state"]
        if scenario == "error":
            params.update(error="server_error", error_description="simulated provider failure")
        elif scenario == "denied":
            params.update(error="access_denied", error_description="user denied consent")
        else:
            code = secrets.token_urlsafe(16)
            self.codes[code] = {"scenario": scenario, "nonce": q.get("nonce"), "redirect_uri": redirect_uri}
            params["code"] = code
        sep = "&" if "?" in redirect_uri else "?"
        self._send(h, 302, None, {"Location": f"{redirect_uri}{sep}{urlencode(params)}"})

    def _token(self, h, form):
        cid, csec = form.get("client_id"), form.get("client_secret")
        auth = h.headers.get("Authorization", "")
        if auth.startswith("Basic "):
            try:
                cid, _, csec = base64.b64decode(auth[6:]).decode().partition(":")
            except Exception:
                pass
        if cid != self.client_id or csec != self.client_secret:
            return self._send(h, 401, {"error": "invalid_client"})
        entry = self.codes.pop(form.get("code", ""), None)
        if not entry or form.get("grant_type") != "authorization_code":
            return self._send(h, 400, {"error": "invalid_grant"})
        email = self.effective_email(entry["scenario"])
        access = secrets.token_urlsafe(24)
        self.tokens[access] = {"email": email}
        self._send(h, 200, {
            "access_token": access,
            "token_type": "Bearer",
            "expires_in": 3600,
            "scope": "openid email profile",
            "id_token": self.make_id_token(email, entry["nonce"], corrupt=entry["scenario"] == "invalid_token"),
        })
