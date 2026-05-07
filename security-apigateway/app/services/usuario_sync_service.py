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
      1. GET /usuarios/?email=<email> — busca por email directo en BD.
      2. Si existe: PUT /usuarios/{id} para actualizar rol y bss_roles.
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
        Si el usuario ya existe, actualiza su rol y bss_roles.
        Si ocurre cualquier error retorna None (no bloquea la autenticación).
        """
        if not email:
            logger.warning("[UsuarioSyncService] Email vacío — omitiendo upsert de usuario")
            return None

        rol = self._resolve_rol(groups)
        bss_roles = [g for g in (groups or []) if g.startswith("bss_")]

        try:
            existing = await self._find_by_email(email)
            if existing:
                user_id = existing["id"]
                logger.info(
                    "[UsuarioSyncService] Usuario existente id=%s para email=%s — actualizando rol y bss_roles",
                    user_id,
                    email,
                )
                await self._update_user(user_id=user_id, rol=rol, bss_roles=bss_roles)
                return user_id

            user_id = await self._create_user(
                email=email, nombre=nombre, rol=rol, bss_roles=bss_roles
            )
            logger.info(
                "[UsuarioSyncService] Usuario creado id=%s para email=%s con rol=%s bss_roles=%s",
                user_id,
                email,
                rol,
                bss_roles,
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

    async def _find_by_email(self, email: str) -> dict | None:
        """
        Consulta GET /usuarios/?email=<email> y retorna el dict del usuario
        (con al menos 'id') o None si no existe.
        """
        base = self._settings.usuarios_api_url.rstrip("/")
        url = f"{base}/usuarios/"

        response = await self._client.get(
            url,
            params={"email": email},
            headers={"accept": "application/json"},
        )
        response.raise_for_status()

        usuarios: list[dict] = response.json()
        if usuarios:
            return usuarios[0]
        return None

    async def _create_user(
        self, email: str, nombre: str, rol: str, bss_roles: list[str]
    ) -> str | None:
        """
        Llama POST /usuarios/ para crear el usuario y retorna su id.
        """
        base = self._settings.usuarios_api_url.rstrip("/")
        url = f"{base}/usuarios/"

        payload = {
            "nombre": nombre or email.split("@")[0],
            "email": email,
            "rol": rol,
            "bss_roles": bss_roles,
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

    async def _update_user(
        self, user_id: str, rol: str, bss_roles: list[str]
    ) -> None:
        """
        Llama PUT /usuarios/{id} para actualizar el rol escalar y los bss_roles
        del usuario existente. No bloquea si falla — el id ya fue retornado.
        """
        base = self._settings.usuarios_api_url.rstrip("/")
        url = f"{base}/usuarios/{user_id}"

        payload = {
            "rol": rol,
            "bss_roles": bss_roles,
        }

        response = await self._client.put(
            url,
            json=payload,
            headers={"accept": "application/json", "Content-Type": "application/json"},
        )
        response.raise_for_status()
        logger.info(
            "[UsuarioSyncService] Usuario id=%s actualizado: rol=%s bss_roles=%s",
            user_id,
            rol,
            bss_roles,
        )
