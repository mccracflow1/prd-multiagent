"""
Servicio JWT — genera y valida tokens propios del gateway.
Equivalente a JwtTokenService.cs en .NET.
"""

import logging
from datetime import datetime, timezone, timedelta

import jwt

from app.core.config import get_settings
from app.models.schemas import MfaInfoUserModel

logger = logging.getLogger(__name__)

APPS_CLAIMS = ["botsquad_studio"]


class JwtTokenService:
    """
    Genera tokens JWT firmados con HMAC-SHA256.
    El token incluye claims de identidad, grupos (roles) y aplicaciones.
    """

    def __init__(self) -> None:
        self._settings = get_settings()

    def generate_token(self, user: MfaInfoUserModel) -> str:
        """
        Genera un JWT para el usuario validado por MFA.
        Equivalente a JwtTokenService.GenerateToken() en .NET.
        """
        secret = self._settings.jwt_secret_key
        if not secret:
            raise ValueError("JWT SecretKey no está configurada")

        now = datetime.now(tz=timezone.utc)
        expires = now + timedelta(minutes=self._settings.jwt_expiration_minutes)

        payload: dict = {
            # Claims estándar
            "sub": user.username or "",
            "iss": self._settings.jwt_issuer,
            "aud": self._settings.jwt_audience,
            "iat": now,
            "exp": expires,
            # Claims de identidad
            "name": user.username or "",
            "firstName": user.first_name or "",
            "lastName": user.last_name or "",
            "email": user.email or "",
            # Aplicaciones autorizadas
            "app": APPS_CLAIMS,
            # Roles bss_* raw del IdP MFA (sin traducir)
            "roles": user.group or [],
            # ID interno del usuario en el microservicio de usuarios
            "user_id": user.user_id or "",
        }

        token = jwt.encode(
            payload,
            secret,
            algorithm=self._settings.jwt_algorithm,
        )

        logger.info("[JwtTokenService] Token generado para usuario: %s", user.username)
        return token

    def decode_token(self, token: str) -> dict:
        """
        Decodifica y valida un JWT emitido por este gateway.
        Lanza jwt.ExpiredSignatureError o jwt.InvalidTokenError ante fallos.
        """
        return jwt.decode(
            token,
            self._settings.jwt_secret_key,
            algorithms=[self._settings.jwt_algorithm],
            issuer=self._settings.jwt_issuer,
            audience=self._settings.jwt_audience,
        )
