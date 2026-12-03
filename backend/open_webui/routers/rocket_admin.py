"""Rocket-specific administration routes (not part of the upstream Base_Version).

Allowed_Domains: an empty list means "no domain restriction". The Base_Version
encodes that as ["*"] in OAUTH_ALLOWED_DOMAINS, so this module translates
between the two representations.
"""

import re
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from open_webui.utils.auth import get_admin_user

router = APIRouter()

WILDCARD = "*"
_DOMAIN_RE = re.compile(
    r"^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9-]{2,63}$"
)


class AllowedDomainsForm(BaseModel):
    domains: List[str]


def _to_public(stored: List[str]) -> List[str]:
    """Stored list -> API list (wildcard or empty becomes an empty list)."""
    if not stored or WILDCARD in stored:
        return []
    return list(stored)


def _normalize(domains: List[str]) -> List[str]:
    """Trim, lowercase, deduplicate and validate; raises ValueError if invalid."""
    result: List[str] = []
    for raw in domains:
        domain = raw.strip().lower()
        if not domain:
            continue
        if not _DOMAIN_RE.match(domain):
            raise ValueError(domain)
        if domain not in result:
            result.append(domain)
    return result


@router.get("/allowed-domains", response_model=AllowedDomainsForm)
async def get_allowed_domains(request: Request, user=Depends(get_admin_user)):
    return {"domains": _to_public(request.app.state.config.OAUTH_ALLOWED_DOMAINS)}


@router.put("/allowed-domains", response_model=AllowedDomainsForm)
async def set_allowed_domains(
    request: Request, form_data: AllowedDomainsForm, user=Depends(get_admin_user)
):
    try:
        domains = _normalize(form_data.domains)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid domain: {e}")

    # Assigning through app.state.config updates the shared PersistentConfig
    # (read by the OAuth callback on every sign-in) and persists it: no restart.
    request.app.state.config.OAUTH_ALLOWED_DOMAINS = domains or [WILDCARD]
    return {"domains": domains}
