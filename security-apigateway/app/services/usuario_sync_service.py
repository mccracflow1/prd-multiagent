"""
Servicio de sincronización de usuarios.
Garantiza que todo usuario autenticado via MFA tenga un registro
en el microservicio de usuarios y retorna su ID para inyectarlo en el JWT.
"""

import logging
import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)

# Prioridad de roles para aplicar "mayor privilegio gana"
_ROLE_PRIORITY: dict[str, int] = {"ADMIN": 3, "LT": 2, "PO": 1}
_FALLBACK_ROL = "PO"


class UsuarioSyncService:
    """
    Realiza el upsert del usuario en el microservicio /usuarios/:
      1. GET /usuarios/?limit=500 — busca por email en la lista.
      2. Si existe: retorna su id.
      3. Si no existe: POST /usuarios/ — crea el registro y retorna el nuevo id.

    En caso de error de red o respuesta inesperada, loggea un warning
    y retorna None para no bloquear el flujo de autenticación.
    """

    def __init__(self, http_client: httpx.AsyncClient) -> None:
        self._client = http_client
        self._settings = get_settings()

    # ── API pública ─────────────────────────────────────────────────────────

    async def get_or_create_user(
        self,
        email: str,
        nombre: str,
        groups: list[str],
    ) -> str | None:
        """
        Busca o crea el usuario por email y retorna su id.
        Si ocurre cualquier error retorna None (no bloquea la autenticación).
        """
        if not email:
            logger.warning("[UsuarioSyncService] Email vacío — omitiendo upsert de usuario")
            return None

        rol = self._resolve_rol(groups)

        try:
            user_id = await self._find_by_email(email)
            if user_id:
                logger.info(
                    "[UsuarioSyncService] Usuario existente encontrado id=%s para email=%s",
                    user_id,
                    email,
                )
                return user_id

            user_id = await self._create_user(email=email, nombre=nombre, rol=rol)
            logger.info(
                "[UsuarioSyncService] Usuario creado id=%s para email=%s con rol=%s",
                user_id,
                email,
                rol,
            )
            return user_id

        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "[UsuarioSyncService] No se pudo sincronizar el usuario email=%s: %s",
                email,
                exc,
            )
            return None

    # ── Internos ─────────────────────────────────────────────────────────────

    def _resolve_rol(self, groups: list[str]) -> str:
        """
        Mapea los grupos MFA del usuario al rol BotSquad de mayor privilegio.
        Usa el ROLE_MAPPING configurado en settings.
        Fallback a 'PO' si ningún grupo está en el mapeo.
        """
        mapping = self._settings.parsed_role_mapping
        best_rol = _FALLBACK_ROL
        best_priority = 0

        for group in (groups or []):
            rol = mapping.get(group)
            if rol and _ROLE_PRIORITY.get(rol, 0) > best_priority:
                best_rol = rol
                best_priority = _ROLE_PRIORITY[rol]

        logger.info(
            "[UsuarioSyncService] Grupos MFA=%s → rol resuelto=%s",
            groups,
            best_rol,
        )
        return best_rol

    async def _find_by_email(self, email: str) -> str | None:
        """
        Consulta GET /usuarios/?limit=500 y retorna el id del usuario
        que coincide con el email, o None si no existe.
        """
        base = self._settings.usuarios_api_url.rstrip("/")
        url = f"{base}/usuarios/"

        response = await self._client.get(
            url,
            params={"skip": 0, "limit": 500},
            headers={"accept": "application/json"},
        )
        response.raise_for_status()

        usuarios: list[dict] = response.json()
        email_lower = email.lower()

        for usuario in usuarios:
            if (usuario.get("email") or "").lower() == email_lower:
                return str(usuario["id"])

        return None

    async def _create_user(self, email: str, nombre: str, rol: str) -> str | None:
        """
        Llama POST /usuarios/ para crear el usuario y retorna su id.
        """
        base = self._settings.usuarios_api_url.rstrip("/")
        url = f"{base}/usuarios/"

        payload = {
            "nombre": nombre or email.split("@")[0],
            "email": email,
            "rol": rol,
            "password": None,
        }

        response = await self._client.post(
            url,
            json=payload,
            headers={"accept": "application/json", "Content-Type": "application/json"},
        )
        response.raise_for_status()

        created: dict = response.json()
        return str(created["id"])
