"""Rocket Key_Validation_Endpoint (Own_Addition, not part of the Base_Version).

GET /api/v1/rocket/key-status validates a personal API key sent as
`Authorization: Bearer sk-...`. Unlike GET /api/v1/auths/, it never reads
cookies and never sets a session cookie. Every failure is a 401 whose body
carries no user data.
"""
from fastapi import APIRouter, HTTPException, Request, status

from open_webui.utils.auth import (
    get_current_user_by_api_key,
    get_http_authorization_cred,
)

router = APIRouter()

_INVALID = "invalid key"


def _unauthorized() -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detail=_INVALID)


@router.get("/key-status")
async def get_key_status(request: Request):
    # Only the Authorization header is read; request.cookies is never used.
    cred = get_http_authorization_cred(request.headers.get("Authorization"))
    if (
        cred is None
        or cred.scheme.lower() != "bearer"
        or not cred.credentials.startswith("sk-")
    ):
        raise _unauthorized()

    if not request.app.state.config.ENABLE_API_KEY:
        raise _unauthorized()

    try:
        # Signature in this tree: get_current_user_by_api_key(api_key: str),
        # synchronous, raises HTTPException(401) when no user owns the key
        # (never issued, deleted, replaced or user removed).
        user = get_current_user_by_api_key(cred.credentials)
    except HTTPException:
        raise _unauthorized()

    if user is None or user.role not in {"user", "admin"}:
        raise _unauthorized()

    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}
