import logging
import time
import uuid
import jwt
import base64
import hmac
import hashlib
import requests
import os


from datetime import datetime, timedelta
import pytz
from pytz import UTC
from typing import Optional, Union, List, Dict

from open_webui.models.users import Users
from open_webui.utils.rocket_revocation import send_expiry_revocation

from open_webui.constants import ERROR_MESSAGES
from open_webui.env import (
    WEBUI_SECRET_KEY,
    TRUSTED_SIGNATURE_KEY,
    STATIC_DIR,
    SRC_LOG_LEVELS,
)

from fastapi import BackgroundTasks, Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from passlib.context import CryptContext

logging.getLogger("passlib").setLevel(logging.ERROR)

log = logging.getLogger(__name__)
log.setLevel(SRC_LOG_LEVELS["OAUTH"])

SESSION_SECRET = WEBUI_SECRET_KEY
ALGORITHM = "HS256"

##############
# Auth Utils
##############


def verify_signature(payload: str, signature: str) -> bool:
    """
    Verifies the HMAC signature of the received payload.
    """
    try:
        expected_signature = base64.b64encode(
            hmac.new(TRUSTED_SIGNATURE_KEY, payload.encode(), hashlib.sha256).digest()
        ).decode()

        # Compare securely to prevent timing attacks
        return hmac.compare_digest(expected_signature, signature)

    except Exception:
        return False


def override_static(path: str, content: str):
    # Ensure path is safe
    if "/" in path or ".." in path:
        log.error(f"Invalid path: {path}")
        return

    file_path = os.path.join(STATIC_DIR, path)
    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    with open(file_path, "wb") as f:
        f.write(base64.b64decode(content))  # Convert Base64 back to raw binary


def get_license_data(app, key):
    if key:
        try:
            res = requests.post(
                "https://api.openwebui.com/api/v1/license/",
                json={"key": key, "version": "1"},
                timeout=5,
            )

            if getattr(res, "ok", False):
                payload = getattr(res, "json", lambda: {})()
                for k, v in payload.items():
                    if k == "resources":
                        for p, c in v.items():
                            globals().get("override_static", lambda a, b: None)(p, c)
                    elif k == "count":
                        setattr(app.state, "USER_COUNT", v)
                    elif k == "name":
                        setattr(app.state, "WEBUI_NAME", v)
                    elif k == "metadata":
                        setattr(app.state, "LICENSE_METADATA", v)
                return True
            else:
                log.error(
                    f"License: retrieval issue: {getattr(res, 'text', 'unknown error')}"
                )
        except Exception as ex:
            log.exception(f"License: Uncaught Exception: {ex}")
    return False


bearer_security = HTTPBearer(auto_error=False)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password, hashed_password):
    return (
        pwd_context.verify(plain_password, hashed_password) if hashed_password else None
    )


def get_password_hash(password):
    return pwd_context.hash(password)


# Hash of a random secret, computed once with the same bcrypt cost as real hashes.
# Compared against when an account does not exist (GHSA-7rw5).
DUMMY_PASSWORD_HASH = pwd_context.hash(uuid.uuid4().hex)


def create_token(data: dict, expires_delta: Union[timedelta, None] = None) -> str:
    payload = data.copy()

    if expires_delta:
        expire = datetime.now(UTC) + expires_delta
        payload.update({"exp": expire})

    encoded_jwt = jwt.encode(payload, SESSION_SECRET, algorithm=ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> Optional[dict]:
    try:
        decoded = jwt.decode(token, SESSION_SECRET, algorithms=[ALGORITHM])
        return decoded
    except Exception:
        return None


def extract_token_from_auth_header(auth_header: str):
    return auth_header[len("Bearer ") :]


def create_api_key():
    key = str(uuid.uuid4()).replace("-", "")
    return f"sk-{key}"


API_KEY_MAX_EXPIRY_DAYS = 3650


def hash_api_key(key: str) -> str:
    """SHA-256 digest of an App_Key, lowercase hex (the only stored form)."""
    return hashlib.sha256(key.encode()).hexdigest()


def api_key_hint(key: str) -> str:
    """Display hint of an App_Key: `sk-…` plus its last four characters."""
    return f"sk-…{key[-4:]}"


def compute_expiry(created_at: int, default_days: int) -> Optional[int]:
    """Expiry in Unix seconds, or None when default_days is 0 (no expiry).

    default_days must be an integer from 0 to 3650.
    """
    if (
        isinstance(default_days, bool)
        or not isinstance(default_days, int)
        or not 0 <= default_days <= API_KEY_MAX_EXPIRY_DAYS
    ):
        raise ValueError(
            f"default_days must be an integer from 0 to {API_KEY_MAX_EXPIRY_DAYS}"
        )
    if default_days == 0:
        return None
    return created_at + default_days * 86400


API_KEY_LAST_USED_INTERVAL_SECONDS = 60

# Roles whose key use is recorded; a pending account's key is refused.
ACCEPTED_KEY_ROLES = frozenset({"user", "admin"})


def is_api_key_expired(expires_at: Optional[int], now: int) -> bool:
    """True if and only if the expiry is set and is before `now` (Property 16)."""
    return expires_at is not None and expires_at < now


def should_write_last_used(last_used_at: Optional[int], now: int) -> bool:
    """True when the last-used time was never written or is at least 60 s old."""
    return (
        last_used_at is None or now - last_used_at >= API_KEY_LAST_USED_INTERVAL_SECONDS
    )


def get_http_authorization_cred(auth_header: Optional[str]):
    if not auth_header:
        return None
    try:
        scheme, credentials = auth_header.split(" ")
        return HTTPAuthorizationCredentials(scheme=scheme, credentials=credentials)
    except Exception:
        return None


def enforce_api_key_policy(request: Request) -> None:
    """Apply ENABLE_API_KEY and the endpoint restrictions to an API key request.

    Single place for these rules, used for every channel that can carry a key.
    """
    if not request.app.state.config.ENABLE_API_KEY:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.API_KEY_NOT_ALLOWED
        )

    if request.app.state.config.ENABLE_API_KEY_ENDPOINT_RESTRICTIONS:
        allowed_paths = [
            path.strip()
            for path in str(request.app.state.config.API_KEY_ALLOWED_ENDPOINTS).split(
                ","
            )
        ]

        # Check if the request path matches any allowed endpoint.
        if not any(
            request.url.path == allowed or request.url.path.startswith(allowed + "/")
            for allowed in allowed_paths
        ):
            raise HTTPException(
                status.HTTP_403_FORBIDDEN, detail=ERROR_MESSAGES.API_KEY_NOT_ALLOWED
            )


def extract_header_credential(
    request: Request,
    auth_token: Optional[HTTPAuthorizationCredentials] = None,
) -> Optional[str]:
    """Return the credential carried by request headers (never cookies).

    ``Authorization: Bearer <cred>`` and ``x-api-key: <cred>`` are the two
    channels. Precedence: when both are present, ``Authorization`` wins and
    ``x-api-key`` is ignored. An empty ``x-api-key`` counts as absent.
    """
    if auth_token is not None and auth_token.credentials:
        return auth_token.credentials
    if auth_token is None:
        cred = get_http_authorization_cred(request.headers.get("Authorization"))
        if cred is not None and cred.scheme.lower() == "bearer" and cred.credentials:
            return cred.credentials
    x_api_key = (request.headers.get("x-api-key") or "").strip()
    return x_api_key or None


def extract_api_credential(
    request: Request,
    auth_token: Optional[HTTPAuthorizationCredentials] = None,
    allow_cookie: bool = True,
) -> Optional[str]:
    """Single entry point that reads the credential of a request.

    Reads ``Authorization`` and ``x-api-key`` (and, unless ``allow_cookie`` is
    false, the ``token`` cookie as last resort). When the credential is an API
    key (``sk-``) the same policy (ENABLE_API_KEY, endpoint restrictions) is
    applied whatever the channel. Returns None when nothing was sent.
    """
    token = extract_header_credential(request, auth_token)

    if token is None and allow_cookie and "token" in request.cookies:
        token = request.cookies.get("token")

    if token is not None and token.startswith("sk-"):
        enforce_api_key_policy(request)

    return token


def get_current_user(
    request: Request,
    background_tasks: BackgroundTasks,
    auth_token: HTTPAuthorizationCredentials = Depends(bearer_security),
):
    token = extract_api_credential(request, auth_token)

    if token is None:
        raise HTTPException(status_code=403, detail="Not authenticated")

    # auth by api key (policy already enforced by extract_api_credential)
    if token.startswith("sk-"):
        user = find_user_by_api_key(token)
        # A pending account is refused by get_verified_user/get_admin_user
        # afterwards; only a key whose role can pass counts as a use.
        if user.role in ACCEPTED_KEY_ROLES:
            record_api_key_use(user.id)
        return user

    # auth by jwt token
    try:
        data = decode_token(token)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    if data is not None and "id" in data:
        user = Users.get_user_by_id(data["id"])
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=ERROR_MESSAGES.INVALID_TOKEN,
            )
        else:
            # Refresh the user's last active timestamp asynchronously
            # to prevent blocking the request
            if background_tasks:
                background_tasks.add_task(Users.update_user_last_active_by_id, user.id)
        return user
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ERROR_MESSAGES.UNAUTHORIZED,
        )


def find_user_by_api_key(api_key: str):
    """Owner of a valid, unexpired key, without recording the use.

    Raises HTTPException(401) when no user owns the key or the key expired.
    The key is hashed before the lookup. Neither the key nor its hash is
    logged (Requirement 7.5).
    """
    found = Users.get_user_by_api_key_hash_with_expiry(hash_api_key(api_key))
    if found is not None and is_api_key_expired(found[1], int(time.time())):
        send_expiry_revocation(found[0].id)
        found = None
    if found is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ERROR_MESSAGES.INVALID_TOKEN,
        )
    return found[0]


def record_api_key_use(user_id: str) -> None:
    """Record an accepted key use: last-used time (throttled) and last activity."""
    Users.touch_api_key_last_used(user_id, int(time.time()))
    Users.update_user_last_active_by_id(user_id)


def get_current_user_by_api_key(api_key: str):
    user = find_user_by_api_key(api_key)
    record_api_key_use(user.id)
    return user


def get_verified_user(user=Depends(get_current_user)):
    if user.role not in {"user", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ERROR_MESSAGES.ACCESS_PROHIBITED,
        )
    return user


def get_admin_user(user=Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ERROR_MESSAGES.ACCESS_PROHIBITED,
        )
    return user
