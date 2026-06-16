"""
Servicio orquestador principal del gateway.
Equivalente a Client.cs en .NET — coordina MFA, grupos y generación de JWT.
"""

import logging

from fastapi import Request

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedException
from app.models.schemas import GatewayResponse, MfaInfoUserModel
from app.services.mfa_service import MfaService
from app.services.jwt_service import JwtTokenService
from app.services.usuario_sync_service import UsuarioSyncService

logger = logging.getLogger(__name__)


def _build_ok(message: str, values=None) -> GatewayResponse:
    return GatewayResponse(error=0, message=message, values=values, code=200)


def _build_error(message: str, code: int = 500, values=None) -> GatewayResponse:
    return GatewayResponse(error=1, message=message, values=values, code=code)


class GatewayClient:
    """
    Orquesta el flujo de autenticación MFA → validación de grupos → emisión de JWT.
    Equivalente a la clase Client en Client.cs de .NET.
    """

    def __init__(self, mfa_service: MfaService, jwt_service: JwtTokenService, usuario_sync_service: UsuarioSyncService) -> None:
        self._mfa = mfa_service
        self._jwt = jwt_service
        self._usuario_sync = usuario_sync_service
        self._settings = get_settings()

    async def validate_mfa_and_issue_token(self, request: Request) -> GatewayResponse:
        """
        Flujo principal:
        1. Extrae headers clientId y Authorization-Fortitoken.
        2. Valida el Fortitoken contra el proveedor externo.
        3. Obtiene la información del usuario.
        4. Verifica que el usuario pertenezca a un grupo autorizado.
        5. Genera y devuelve un JWT propio del gateway.

        Equivalente a Client.ValidateMfaTokenAndObtainAppToken() en .NET.
        """
        try:
            client_id = (
                request.headers.get("clientid")
                or request.headers.get("ClientId")
                or request.headers.get("clientId")
            )
            fortitoken = (
                request.headers.get("authorization-fortitoken")
                or request.headers.get("Authorization-Fortitoken")
            )

            logger.info(
                "[GatewayClient] Request recibido — clientId: %s, fortitoken: %s...",
                client_id,
                (fortitoken or "")[:20],
            )

            if not client_id:
                logger.warning("[GatewayClient] Header clientId ausente")
                return _build_error("Missing clientId header", code=401)

            if not fortitoken:
                logger.warning("[GatewayClient] Header Authorization-Fortitoken ausente")
                return _build_error("Missing Authorization-Fortitoken header", code=401)

            await self._mfa.validate_mfa_token(fortitoken, client_id)

            user_info = await self._validate_groups(fortitoken)

            logger.info("[GatewayClient] Usuario validado: %s", user_info.username)
            return _build_ok("Success", user_info.model_dump(by_alias=False))

        except UnauthorizedException as exc:
            logger.warning("[GatewayClient] No autorizado: %s", exc)
            return _build_error(str(exc), code=401)

        except Exception as exc:  # noqa: BLE001
            logger.error("[GatewayClient] Error inesperado: %s", exc, exc_info=True)
            return _build_error(str(exc), code=500)

    async def _validate_groups(self, code: str) -> MfaInfoUserModel:
        """
        Obtiene la info del usuario y verifica que pertenezca
        a al menos uno de los grupos autorizados en la configuración.

        Equivalente a Client.validateGroups() en .NET.
        """
        user_info = await self._mfa.get_user_info(code)

        allowed = set(self._settings.allowed_groups)
        user_groups = set(user_info.group or [])
        
        logger.info("[GatewayClient] ===== VALIDACIÓN DE GRUPOS =====")
        logger.info("[GatewayClient] Grupos permitidos: %s", allowed)
        logger.info("[GatewayClient] Grupos del usuario: %s", user_groups)
        logger.info("[GatewayClient] Usuario: %s", user_info.username)
        logger.info("[GatewayClient] Nombre: %s %s", user_info.first_name, user_info.last_name)
        
        matching = allowed & user_groups
        logger.info("[GatewayClient] Grupos coincidentes: %s", matching)
        logger.info("[GatewayClient] =====================================")

        if not matching:
            logger.warning("[GatewayClient] ❌ Usuario NO autorizado - sin grupos coincidentes")
            raise UnauthorizedException("you are not a user of this app")

        logger.info("[GatewayClient] ✅ Usuario autorizado - generando JWT")

        # ── Sincronización de usuario en el microservicio ────────────────────
        nombre = f"{user_info.first_name or ''} {user_info.last_name or ''}".strip()
        user_id = await self._usuario_sync.get_or_create_user(
            email=user_info.email or "",
            nombre=nombre,
            groups=user_info.group or [],
        )
        user_info.user_id = user_id
        if user_id:
            logger.info("[GatewayClient] user_id obtenido del microservicio: %s", user_id)
        else:
            logger.warning("[GatewayClient] No se pudo obtener user_id — el claim viajará vacío")

        user_info.access_token = self._jwt.generate_token(user_info)
        return user_info
