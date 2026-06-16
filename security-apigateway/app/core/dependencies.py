"""
Dependencias de inyección para FastAPI.
Provee instancias de los servicios del gateway de forma análoga
al contenedor de DI de .NET (AddTransient / AddScoped).
"""

import ssl
import httpx
from functools import lru_cache

from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.config import get_settings, Settings
from app.services.mfa_service import MfaService
from app.services.jwt_service import JwtTokenService
from app.services.gateway_client import GatewayClient
from app.services.usuario_sync_service import UsuarioSyncService

# ── HTTP Client compartido ──────────────────────────────────────────────────

def get_http_client() -> httpx.AsyncClient:
    """
    Crea un cliente HTTP async.
    ssl_verify=False reproduce el comportamiento de InitCertService.cs (.NET),
    que deshabilita la validación de certificados para servicios internos.

    ADVERTENCIA: en producción se recomienda habilitar la verificación SSL
    y proveer los certificados correctos.
    """
    settings = get_settings()
    return httpx.AsyncClient(verify=settings.ssl_verify, timeout=30.0)


# ── Servicios ───────────────────────────────────────────────────────────────

def get_mfa_service(
    client: httpx.AsyncClient = Depends(get_http_client),
) -> MfaService:
    return MfaService(client)


def get_jwt_service() -> JwtTokenService:
    return JwtTokenService()


def get_usuario_sync_service(
    client: httpx.AsyncClient = Depends(get_http_client),
) -> UsuarioSyncService:
    return UsuarioSyncService(client)


def get_gateway_client(
    mfa: MfaService = Depends(get_mfa_service),
    jwt: JwtTokenService = Depends(get_jwt_service),
    usuario_sync: UsuarioSyncService = Depends(get_usuario_sync_service),
) -> GatewayClient:
    return GatewayClient(mfa, jwt, usuario_sync)


# ── Seguridad JWT ──────────────────────────────────────────────────────────

_bearer_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
    jwt_service: JwtTokenService = Depends(get_jwt_service),
) -> dict:
    """
    Valida el JWT del header Authorization: Bearer <token>
    y devuelve el payload decodificado.
    Equivalente al atributo [Authorize] de .NET con JwtBearer.
    """
    import jwt as pyjwt
    from fastapi import HTTPException, status

    try:
        payload = jwt_service.decode_token(credentials.credentials)
        return payload
    except pyjwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except pyjwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token inválido: {exc}",
            headers={"WWW-Authenticate": "Bearer"},
        )
