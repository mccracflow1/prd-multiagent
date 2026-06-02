"""FastAPI dependencies: DB session, JWT auth, service token."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..database import get_db
from ..models.domain import RolUsuario

_TOKEN_URL = "/auth/token"
_BEARER_SCHEME = "Bearer"

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=_TOKEN_URL, auto_error=False)

# ─────────────────────────────────────────────────────────────────────────────
# DB session type alias
# ─────────────────────────────────────────────────────────────────────────────

DbSession = Annotated[AsyncSession, Depends(get_db)]

# ─────────────────────────────────────────────────────────────────────────────
# JWT helpers
# ─────────────────────────────────────────────────────────────────────────────

def _decode_token(token: str) -> dict:
    """Decode and validate a JWT, raising 401 on any failure."""
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado",
            headers={"WWW-Authenticate": _BEARER_SCHEME},
        ) from exc


async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    """Return the JWT payload for the authenticated user.

    Raises 401 when no token is provided or the token is invalid.

    # TODO: replace stub token emission with real production token flow.
    """
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sin autenticación",
        )
    return _decode_token(token)


# ─────────────────────────────────────────────────────────────────────────────
# Role guards
# ─────────────────────────────────────────────────────────────────────────────

async def require_po(current_user: dict = Depends(get_current_user)) -> dict:
    """Allow only PO or ADMIN roles; raise 403 otherwise."""
    if current_user.get("rol") not in (RolUsuario.PO, RolUsuario.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requiere rol PO",
        )
    return current_user


async def require_lt(current_user: dict = Depends(get_current_user)) -> dict:
    """Allow only LT or ADMIN roles; raise 403 otherwise."""
    if current_user.get("rol") not in (RolUsuario.LT, RolUsuario.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requiere rol LT",
        )
    return current_user


# ─────────────────────────────────────────────────────────────────────────────
# Service token (for /internal/ endpoints called by LangGraph graphs)
# ─────────────────────────────────────────────────────────────────────────────

def verify_service_token(
    x_service_token: str = Header(..., alias="X-Service-Token"),
) -> str:
    """Validate the shared service token used by internal graph endpoints."""
    if x_service_token != settings.SERVICE_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Service token inválido",
        )
    return x_service_token
