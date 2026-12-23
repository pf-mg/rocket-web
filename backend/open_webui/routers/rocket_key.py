"""Rocket Key_Validation_Endpoint (Own_Addition, not part of the Base_Version).

GET /api/v1/rocket/key-status validates a personal API key sent as
`Authorization: Bearer sk-...`. Unlike GET /api/v1/auths/, it never reads
cookies and never sets a session cookie. Every failure is a 401 whose body
carries no user data.
"""

from fastapi import APIRouter, HTTPException, Request, status
from open_webui.models.users import Users

from open_webui.utils.auth import (
    extract_header_credential,
    find_user_by_api_key,
    record_api_key_use,
)

router = APIRouter()

_INVALID = "invalid key"


def _unauthorized() -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detail=_INVALID)


@router.get("/key-status")
async def get_key_status(request: Request):
    # Only headers are read (Authorization, or x-api-key as equivalent
    # channel, Authorization winning); request.cookies is never used.
    credential = extract_header_credential(request)
    if credential is None or not credential.startswith("sk-"):
        raise _unauthorized()

    if not request.app.state.config.ENABLE_API_KEY:
        raise _unauthorized()

    try:
        # Raises HTTPException(401) when no user owns the key (never issued,
        # deleted, replaced, expired or user removed). Records nothing.
        user = find_user_by_api_key(credential)
    except HTTPException:
        raise _unauthorized()

    # The role check (pending included) comes before any write, so a refused
    # key does not count as a use.
    if user is None or user.role not in {"user", "admin"}:
        raise _unauthorized()

    record_api_key_use(user.id)

    info = Users.get_api_key_info(user.id)
    if info is None:
        # The key was deleted or replaced between the lookup and this read.
        raise _unauthorized()
    # Unix seconds, `expires_at` is null when the key does not expire. The
    # read happens after the validation, so `last_used_at` is set.
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "key": {
            "created_at": info["created_at"],
            "expires_at": info["expires_at"],
            "last_used_at": info["last_used_at"],
        },
    }
