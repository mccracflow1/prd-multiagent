"""Dependencias FastAPI: sesión de BD, auth JWT, service token."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..database import get_db
from ..models.domain import RolUsuario

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token", auto_error=False)


# ─────────────────────────────────────────────────────────────────────────────
# Sesión BD
# ─────────────────────────────────────────────────────────────────────────────
DbSession = Annotated[AsyncSession, Depends(get_db)]


# ─────────────────────────────────────────────────────────────────────────────
# JWT (stub — en producción emite tokens reales)
# ─────────────────────────────────────────────────────────────────────────────

def _decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sin autenticación")
    return _decode_token(token)


async def require_po(current_user: dict = Depends(get_current_user)) -> dict:
    if current_user.get("rol") not in (RolUsuario.PO, RolUsuario.ADMIN):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Se requiere rol PO")
    return current_user


async def require_lt(current_user: dict = Depends(get_current_user)) -> dict:
    if current_user.get("rol") not in (RolUsuario.LT, RolUsuario.ADMIN):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Se requiere rol LT")
    return current_user


# ─────────────────────────────────────────────────────────────────────────────
# Service Token (para endpoints /internal/ usados por grafos LangGraph)
# ─────────────────────────────────────────────────────────────────────────────

def verify_service_token(x_service_token: str = Header(..., alias="X-Service-Token")) -> str:
    if x_service_token != settings.SERVICE_TOKEN:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Service token inválido")
    return x_service_token
