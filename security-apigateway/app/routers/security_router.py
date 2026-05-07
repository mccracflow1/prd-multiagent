"""
Router principal del gateway de seguridad.
Equivalente a ServiceController.cs en .NET.
"""

import logging

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import JSONResponse

from app.core.dependencies import get_gateway_client, get_current_user
from app.models.schemas import GatewayResponse, AuthMeResponse
from app.services.gateway_client import GatewayClient

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "/mfa-model/token",
    response_model=GatewayResponse,
    summary="Obtener token de aplicación mediante MFA Fortitoken",
    description=(
        "Valida el token Fortitoken del proveedor externo, verifica que el usuario "
        "pertenezca a un grupo autorizado y emite un JWT propio del gateway. "
        "Requiere los headers **Authorization-Fortitoken** y **clientId**."
    ),
    tags=["Autenticación MFA"],
)
async def get_token(
    request: Request,
    client: GatewayClient = Depends(get_gateway_client),
) -> JSONResponse:
    """
    Flujo completo de autenticación MFA.
    Equivalente a ServiceController.GetToken() en .NET.
    """
    result = await client.validate_mfa_and_issue_token(request)
    return JSONResponse(
        status_code=result.code,
        content=result.model_dump(),
    )


@router.get(
    "/auth/me",
    response_model=AuthMeResponse,
    summary="Validar sesión del usuario autenticado",
    description=(
        "Endpoint protegido — requiere JWT válido en el header "
        "**Authorization: Bearer \\<token\\>**. "
        "Devuelve la identidad y roles del usuario extraídos del token."
    ),
    tags=["Sesión"],
)
async def get_auth_me(
    current_user: dict = Depends(get_current_user),
) -> AuthMeResponse:
    """
    Devuelve la información del usuario autenticado extraída del JWT.
    Equivalente a ServiceController.GetAuthMe() con [Authorize] en .NET.
    """
    logger.info("[Router] GET /auth/me — usuario: %s", current_user.get("name"))
    return AuthMeResponse(
        username=current_user.get("name"),
        first_name=current_user.get("firstName"),
        last_name=current_user.get("lastName"),
        roles=current_user.get("roles", []),
        user_id=current_user.get("user_id") or None,
    )
