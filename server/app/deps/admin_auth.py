import time
from typing import Any

import httpx
from fastapi import Depends, Header, HTTPException, Request, status
from jose import JWTError, jwt

from app.config import settings

_JWKS_CACHE: dict[str, Any] = {"expires": 0.0, "keys": None}


def _fetch_jwks() -> dict:
    if not settings.admin_oidc_jwks_url:
        return {}
    now = time.time()
    if _JWKS_CACHE["keys"] and _JWKS_CACHE["expires"] > now:
        return _JWKS_CACHE["keys"]
    with httpx.Client(timeout=10.0) as client:
        data = client.get(settings.admin_oidc_jwks_url).json()
    _JWKS_CACHE["keys"] = data
    _JWKS_CACHE["expires"] = now + 3600
    return data


def _validate_oidc_bearer(token: str) -> None:
    if not settings.admin_oidc_issuer or not settings.admin_oidc_audience:
        raise HTTPException(status_code=503, detail="OIDC admin not fully configured")
    try:
        jwks = _fetch_jwks()
        unverified = jwt.get_unverified_header(token)
        kid = unverified.get("kid")
        key = None
        for item in jwks.get("keys", []):
            if item.get("kid") == kid:
                key = item
                break
        if key is None and jwks.get("keys"):
            key = jwks["keys"][0]
        jwt.decode(
            token,
            key,
            algorithms=[unverified.get("alg", "RS256")],
            audience=settings.admin_oidc_audience,
            issuer=settings.admin_oidc_issuer,
            options={"verify_at_hash": False},
        )
    except JWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid OIDC token") from exc


def require_admin(
    request: Request,
    x_admin_key: str | None = Header(default=None, alias="X-Admin-Key"),
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> None:
    if settings.admin_oidc_issuer and authorization and authorization.startswith("Bearer "):
        _validate_oidc_bearer(authorization.removeprefix("Bearer ").strip())
        _check_ip(request)
        return

    if not settings.admin_api_key:
        if settings.is_production:
            raise HTTPException(status_code=status.HTTP_503_INTERNAL_SERVER_ERROR, detail="Admin not configured")
        return
    if x_admin_key != settings.admin_api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin key")
    _check_ip(request)


def _check_ip(request: Request) -> None:
    allowlist = settings.admin_ips()
    if allowlist:
        client = request.client.host if request.client else ""
        if client not in allowlist:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="IP not allowlisted")