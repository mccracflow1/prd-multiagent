"""
Servicio MFA — valida tokens Fortitoken y obtiene info del usuario.
Equivalente a mfaService.cs en .NET.
"""

import logging
import httpx

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedException
from app.models.schemas import MfaInfoUserModel

logger = logging.getLogger(__name__)


class MfaService:
    """
    Valida tokens MFA Fortitoken contra el proveedor externo
    y recupera la información del usuario autenticado.
    """

    def __init__(self, http_client: httpx.AsyncClient) -> None:
        self._client = http_client
        self._settings = get_settings()

    async def validate_mfa_token(self, code: str, client_id: str) -> None:
        """
        Llama al endpoint externo de validación de Fortitoken.
        Lanza UnauthorizedException si el proveedor rechaza el token.

        Equivalente a MfaService.ValidateMfaToken() en .NET.
        """
        url = self._settings.url_validate_fortitoken
        if not url:
            raise UnauthorizedException("URL de validación de Fortitoken no configurada")

        logger.info("[MfaService] Validando Fortitoken en %s", url)

        try:
            response = await self._client.get(
                url,
                headers={"Authorization": f"Bearer {code}"},
                params={"client_id": client_id},
            )
        except httpx.RequestError as exc:
            raise UnauthorizedException(
                f"Error de conexión con el servicio de MFA: {exc}"
            ) from exc

        if response.status_code != 200:
            raise UnauthorizedException(
                f"Falla interna del servicio {url}, "
                f"responde con estatus {response.status_code}: {response.text}"
            )

        logger.info("[MfaService] Fortitoken válido")

    async def get_user_info(self, code: str) -> MfaInfoUserModel:
        """
        Obtiene la información del usuario desde el proveedor MFA.
        Lanza UnauthorizedException si el servicio responde con error.

        Equivalente a MfaService.MfaInfoUser() en .NET.
        """
        url = self._settings.url_info_user
        if not url:
            raise UnauthorizedException("URL de información de usuario no configurada")

        logger.info("[MfaService] Obteniendo info de usuario desde %s", url)

        try:
            response = await self._client.get(
                url,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {code}",
                },
            )
        except httpx.RequestError as exc:
            raise UnauthorizedException(
                f"Error de conexión con el servicio de info de usuario: {exc}"
            ) from exc

        if response.status_code != 200:
            raise UnauthorizedException(
                f"Falla interna del servicio {url}, "
                f"responde con estatus {response.status_code}: {response.text}"
            )

        data = response.json()
        logger.info("[MfaService] ===== RESPUESTA COMPLETA DEL SERVICIO MFA =====")
        logger.info("[MfaService] Status: %s", response.status_code)
        logger.info("[MfaService] Headers: %s", dict(response.headers))
        logger.info("[MfaService] Body (raw): %s", response.text)
        logger.info("[MfaService] Body (json): %s", data)
        logger.info("[MfaService] Tipo de datos: %s", type(data))
        if isinstance(data, dict):
            logger.info("[MfaService] Claves disponibles: %s", list(data.keys()))
        logger.info("[MfaService] ================================================")
        
        # Intentar parsear la respuesta
        try:
            user_info = MfaInfoUserModel.model_validate(data)
            logger.info("[MfaService] Modelo parseado exitosamente")
        except Exception as exc:
            logger.error("[MfaService] ❌ Error al parsear respuesta: %s", exc)
            logger.error("[MfaService] Datos recibidos: %s", data)
            raise UnauthorizedException(
                f"Error al parsear información del usuario: {exc}"
            ) from exc
        
        logger.info("[MfaService] Info de usuario obtenida: username=%s, groups=%s", 
                   user_info.username, user_info.group)
        return user_info
