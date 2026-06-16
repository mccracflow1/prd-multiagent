"""
Schemas Pydantic del gateway.
Equivalente a la capa Models/ en .NET (MfaModel.cs, resTokenPkceModel.cs, etc.).
"""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


# ── Respuesta estándar ───────────────────────────────────────────────────────

class GatewayResponse(BaseModel):
    """
    Envoltorio de respuesta uniforme.
    Equivalente a la clase Result de UResult.cs.
    """

    error: int = Field(..., description="0 = éxito, 1 = error")
    message: str = Field(..., description="Mensaje descriptivo del resultado")
    values: Any | None = Field(None, description="Payload de la respuesta")
    code: int = Field(..., description="Código HTTP asociado")


# ── Modelos de usuario / MFA ─────────────────────────────────────────────────

class MfaInfoUserModel(BaseModel):
    """
    Información del usuario devuelta por el proveedor MFA.
    Equivalente a MfaInfoUserModel.cs.
    """

    username: str | None = Field(None, alias="Username")
    group: list[str] | None = Field(None, alias="Group")
    first_name: str | None = Field(None, alias="First name")
    last_name: str | None = Field(None, alias="Last name")
    email: str | None = Field(None, alias="Email")
    access_token: str | None = None
    # Campo interno — se rellena tras el upsert en /usuarios/
    user_id: str | None = None

    model_config = {
        "populate_by_name": True,
        "extra": "ignore",  # Ignorar campos adicionales que no están en el modelo
    }


# ── Modelos de token PKCE / OAuth ────────────────────────────────────────────

class TokenPkceModel(BaseModel):
    """Respuesta de token OAuth/PKCE. Equivalente a resTokenPkceModel.cs."""

    token_type: str | None = None
    expires_in: int | None = None
    ext_expires_in: int | None = None
    access_token: str | None = None


class TokenValidationRequest(BaseModel):
    """Cuerpo de validación de token. Equivalente a TokenValidationrequest.cs."""

    client_id: str | None = None
    grant_type: str | None = None
    client_secret: str | None = None
    scope: str | None = None
    channel: str | None = None


class GetTokenModel(BaseModel):
    """Modelo mínimo de token. Equivalente a GetTokenModel.cs."""

    access_token: str | None = None


# ── Modelos de respuesta de login externo ────────────────────────────────────

class UserInfo(BaseModel):
    """Información básica de usuario. Equivalente a User.cs."""

    name: str | None = None


class MessageModel(BaseModel):
    """Mensaje de respuesta del servicio de login. Equivalente a Message.cs."""

    groups: list[str] | None = None
    user: UserInfo | None = None


class ServiceResponse(BaseModel):
    """Cuerpo de respuesta del servicio externo. Equivalente a ServiceResponse.cs."""

    message: MessageModel | None = None
    username: str | None = None


class ResponseServiceLoginModel(BaseModel):
    """Respuesta completa de login externo. Equivalente a ResponseServiceLoginModel.cs."""

    code: int | None = None
    service_response: ServiceResponse | None = None


# ── Credenciales (contingencia LDAP) ─────────────────────────────────────────

class CredentialsModel(BaseModel):
    """Credenciales básicas usuario/contraseña. Equivalente a CredentialsModel.cs."""

    username: str = Field(..., description="Nombre de usuario")
    password: str = Field(..., description="Contraseña del usuario")


# ── Auth/me ───────────────────────────────────────────────────────────────────

class AuthMeResponse(BaseModel):
    """Payload devuelto por GET /auth/me."""

    username: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    roles: list[str] = []
    user_id: str | None = None
