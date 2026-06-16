"""
Configuración centralizada del gateway.
Equivalente a appsettings.json + variables de entorno en .NET.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # ── Aplicación ──────────────────────────────────────────────────
    app_name: str = "security-apigateway"
    app_version: str = "1.0.0"
    app_description: str = (
        "API Gateway de seguridad — valida identidad MFA (Fortitoken) "
        "y delega peticiones a backends internos emitiendo JWT propios."
    )
    environment: str = "development"

    # ── JWT ─────────────────────────────────────────────────────────
    jwt_secret_key: str = "K7mN9pQ2rS5tU8vW1xY4zA6bC3dE0fG9hJ2kL5mN8pQ1rS4tU7vW0xY3zA6bC9"
    jwt_issuer: str = "BotSquad"
    jwt_audience: str = "BotSquadStudio"
    jwt_expiration_minutes: int = 60
    jwt_algorithm: str = "HS256"

    # ── Servicios externos ───────────────────────────────────────────
    url_validate_fortitoken: str = ""
    url_info_user: str = ""

    # ── API de Usuarios (microservicio interno) ──────────────────────
    usuarios_api_url: str = "http://localhost:8000"

    # ── Autorización ────────────────────────────────────────────────
    groups_app: str = "bss_admin,bss_lt,bss_po,bss_viewer,bss_dev"   # Grupos permitidos, separados por coma
    # Mapeo grupo MFA → rol BotSquad (mayor privilegio gana: ADMIN > LT > PO)
    role_mapping: str = "bss_admin:ADMIN,bss_lt:LT,bss_dev:LT,bss_po:PO,bss_viewer:PO"

    # ── CORS ────────────────────────────────────────────────────────
    cors_origins: str = ""                # Vacío = modo desarrollo (localhost)
    dominio_tech_app: str = ""            # Origen permitido en Content-Security-Policy

    # ── SSL ─────────────────────────────────────────────────────────
    ssl_verify: bool = False              # False reproduce el comportamiento de InitCertService

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @property
    def allowed_origins(self) -> list[str]:
        if self.cors_origins:
            return [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        return [
            "http://localhost:4200",
            "https://localhost:4200",
            "http://localhost:4201",
            "https://localhost:4201",
        ]

    @property
    def allowed_groups(self) -> list[str]:
        return [g.strip() for g in self.groups_app.split(",") if g.strip()]

    @property
    def parsed_role_mapping(self) -> dict[str, str]:
        """Devuelve el mapeo grupo MFA → rol BotSquad como diccionario."""
        result: dict[str, str] = {}
        for entry in self.role_mapping.split(","):
            entry = entry.strip()
            if ":" in entry:
                group, rol = entry.split(":", 1)
                result[group.strip()] = rol.strip()
        return result


@lru_cache
def get_settings() -> Settings:
    return Settings()
