"""Centralised application configuration via pydantic-settings.

All settings are read from environment variables and/or the .env file
located in the same directory as this module.  Each logical concern
(database, API, MCP, internal service auth, upstream GRAFO services, CORS)
has its own focused settings class; AppSettings composes them and also
exposes a flat compatibility layer so that existing callers that access
``settings.DATABASE_URL`` (etc.) continue to work without modification.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# ---------------------------------------------------------------------------
# Named constants – replace every magic literal used as a default value
# ---------------------------------------------------------------------------

_ENV_FILE: Path = Path(__file__).parent / ".env"

# Database
_DEFAULT_DATABASE_URL: str = (
    "postgresql+asyncpg://postgres:postgres@localhost:5432/botsquad_studio"
)

# API / Auth
_DEFAULT_API_HOST: str = "0.0.0.0"
_DEFAULT_API_PORT: int = 8000
_DEFAULT_SECRET_KEY: str = "changeme"  # MUST be overridden in production
_DEFAULT_ALGORITHM: str = "HS256"
_DEFAULT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

# MCP server
_DEFAULT_MCP_HOST: str = "0.0.0.0"
_DEFAULT_MCP_PORT: int = 8001

# Internal service auth
_DEFAULT_SERVICE_TOKEN: str = "changeme-internal-service-token"  # MUST be overridden

# GRAFO upstream services
_DEFAULT_GRAFO0_URL: str = "http://localhost:8002"
_DEFAULT_GRAFO1_URL: str = "http://localhost:8003"
_DEFAULT_GRAFO2_URL: str = "http://localhost:8004"
_DEFAULT_GRAFO3_URL: str = "http://localhost:8006"
_DEFAULT_GRAFO4_URL: str = "http://localhost:8007"

# CORS
_DEFAULT_CORS_ORIGINS: list[str] = [
    "http://localhost:4200",
    "http://localhost:4201",
    "http://localhost:3000",
    "http://localhost:8080",
]


# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------


class ConfigurationError(RuntimeError):
    """Raised when the application configuration is invalid or incomplete.

    Use this instead of generic Exception/ValueError so that callers can
    catch configuration problems specifically.
    """


# ---------------------------------------------------------------------------
# Focused settings sub-classes (Single Responsibility)
# ---------------------------------------------------------------------------


class DatabaseSettings(BaseModel):
    """Settings that govern the primary database connection.

    Attributes:
        DATABASE_URL: Full async SQLAlchemy connection string for PostgreSQL.
    """

    DATABASE_URL: str = Field(
        default=_DEFAULT_DATABASE_URL,
        description="Async SQLAlchemy connection string (postgresql+asyncpg://).",
    )


class ApiSettings(BaseModel):
    """Settings for the HTTP API server and JWT authentication.

    Attributes:
        API_HOST: Bind address for the Uvicorn/FastAPI server.
        API_PORT: Bind port for the Uvicorn/FastAPI server.
        SECRET_KEY: Secret used to sign JWT tokens. Must be changed in production.
        ALGORITHM: JWT signing algorithm (e.g. HS256).
        ACCESS_TOKEN_EXPIRE_MINUTES: Lifetime of issued access tokens in minutes.
        CORS_ORIGINS: List of allowed CORS origin URLs.
    """

    API_HOST: str = Field(
        default=_DEFAULT_API_HOST,
        description="Bind address for the API server.",
    )
    API_PORT: int = Field(
        default=_DEFAULT_API_PORT,
        description="Bind port for the API server.",
        ge=1,
        le=65535,
    )
    SECRET_KEY: str = Field(
        default=_DEFAULT_SECRET_KEY,
        description="JWT signing secret. Override in production.",
    )
    ALGORITHM: str = Field(
        default=_DEFAULT_ALGORITHM,
        description="JWT signing algorithm.",
    )
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=_DEFAULT_ACCESS_TOKEN_EXPIRE_MINUTES,
        description="Access token lifetime in minutes.",
        ge=1,
    )
    CORS_ORIGINS: list[str] = Field(
        default=_DEFAULT_CORS_ORIGINS,
        description=(
            "Allowed CORS origins. May be supplied as a JSON-encoded list string "
            "via the CORS_ORIGINS environment variable."
        ),
    )


class McpSettings(BaseModel):
    """Settings for the Model Context Protocol (MCP) internal server.

    Attributes:
        MCP_HOST: Bind address for the MCP server.
        MCP_PORT: Bind port for the MCP server.
    """

    MCP_HOST: str = Field(
        default=_DEFAULT_MCP_HOST,
        description="Bind address for the MCP server.",
    )
    MCP_PORT: int = Field(
        default=_DEFAULT_MCP_PORT,
        description="Bind port for the MCP server.",
        ge=1,
        le=65535,
    )


class ServiceSettings(BaseModel):
    """Settings for internal service-to-service authentication.

    Attributes:
        SERVICE_TOKEN: Shared bearer token used by internal services. Must be
            changed in production.
    """

    SERVICE_TOKEN: str = Field(
        default=_DEFAULT_SERVICE_TOKEN,
        description="Internal service bearer token. Override in production.",
    )


class GrafoSettings(BaseModel):
    """Settings for upstream GRAFO inference-service URLs.

    Each GRAFO instance is identified by an integer index (0-4) and has
    a dedicated URL field so that individual instances can be overridden
    via environment variables independently.

    Attributes:
        GRAFO0_URL: Base URL of GRAFO instance 0.
        GRAFO1_URL: Base URL of GRAFO instance 1.
        GRAFO2_URL: Base URL of GRAFO instance 2.
        GRAFO3_URL: Base URL of GRAFO instance 3.
        GRAFO4_URL: Base URL of GRAFO instance 4.
    """

    GRAFO0_URL: str = Field(
        default=_DEFAULT_GRAFO0_URL,
        description="Base URL of GRAFO instance 0.",
    )
    GRAFO1_URL: str = Field(
        default=_DEFAULT_GRAFO1_URL,
        description="Base URL of GRAFO instance 1.",
    )
    GRAFO2_URL: str = Field(
        default=_DEFAULT_GRAFO2_URL,
        description="Base URL of GRAFO instance 2.",
    )
    GRAFO3_URL: str = Field(
        default=_DEFAULT_GRAFO3_URL,
        description="Base URL of GRAFO instance 3.",
    )
    GRAFO4_URL: str = Field(
        default=_DEFAULT_GRAFO4_URL,
        description="Base URL of GRAFO instance 4.",
    )

    @property
    def urls(self) -> list[str]:
        """Return all GRAFO URLs as an ordered list.

        Returns:
            Ordered list of GRAFO instance URLs from index 0 to 4.
        """
        return [
            self.GRAFO0_URL,
            self.GRAFO1_URL,
            self.GRAFO2_URL,
            self.GRAFO3_URL,
            self.GRAFO4_URL,
        ]


# ---------------------------------------------------------------------------
# Root settings class – composes sub-settings and provides flat compat API
# ---------------------------------------------------------------------------


class AppSettings(BaseSettings):
    """Root application settings loaded from environment variables and .env file.

    Sub-settings are nested under logical groupings but a flat compatibility
    layer (via properties) preserves the original public attribute API so
    that existing callers require no changes.

    Environment variable mapping uses double-underscore as the nested
    delimiter, e.g. ``DATABASE__DATABASE_URL`` overrides
    ``settings.database.DATABASE_URL``.

    Example::

        # Access via grouped sub-settings
        settings.database.DATABASE_URL
        settings.grafo.urls

        # Access via flat compatibility properties (original API)
        settings.DATABASE_URL
        settings.API_PORT
        settings.get_cors_origins()
    """

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        env_nested_delimiter="__",
    )

    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    api: ApiSettings = Field(default_factory=ApiSettings)
    mcp: McpSettings = Field(default_factory=McpSettings)
    service: ServiceSettings = Field(default_factory=ServiceSettings)
    grafo: GrafoSettings = Field(default_factory=GrafoSettings)

    # ------------------------------------------------------------------
    # Flat backward-compatibility properties
    # These preserve the original public API: settings.DATABASE_URL, etc.
    # ------------------------------------------------------------------

    @property
    def DATABASE_URL(self) -> str:  # noqa: N802
        """Backward-compatible access to the database URL.

        Returns:
            The configured database connection string.
        """
        return self.database.DATABASE_URL

    @property
    def API_HOST(self) -> str:  # noqa: N802
        """Backward-compatible access to the API bind host.

        Returns:
            The configured API host string.
        """
        return self.api.API_HOST

    @property
    def API_PORT(self) -> int:  # noqa: N802
        """Backward-compatible access to the API bind port.

        Returns:
            The configured API port number.
        """
        return self.api.API_PORT

    @property
    def SECRET_KEY(self) -> str:  # noqa: N802
        """Backward-compatible access to the JWT secret key.

        Returns:
            The configured JWT signing secret.
        """
        return self.api.SECRET_KEY

    @property
    def ALGORITHM(self) -> str:  # noqa: N802
        """Backward-compatible access to the JWT algorithm.

        Returns:
            The configured JWT signing algorithm identifier.
        """
        return self.api.ALGORITHM

    @property
    def ACCESS_TOKEN_EXPIRE_MINUTES(self) -> int:  # noqa: N802
        """Backward-compatible access to the token expiry setting.

        Returns:
            Access token lifetime in minutes.
        """
        return self.api.ACCESS_TOKEN_EXPIRE_MINUTES

    @property
    def MCP_HOST(self) -> str:  # noqa: N802
        """Backward-compatible access to the MCP bind host.

        Returns:
            The configured MCP server host string.
        """
        return self.mcp.MCP_HOST

    @property
    def MCP_PORT(self) -> int:  # noqa: N802
        """Backward-compatible access to the MCP bind port.

        Returns:
            The configured MCP server port number.
        """
        return self.mcp.MCP_PORT

    @property
    def SERVICE_TOKEN(self) -> str:  # noqa: N802
        """Backward-compatible access to the internal service token.

        Returns:
            The configured internal service bearer token.
        """
        return self.service.SERVICE_TOKEN

    @property
    def GRAFO0_URL(self) -> str:  # noqa: N802
        """Backward-compatible access to GRAFO instance 0 URL.

        Returns:
            Base URL of GRAFO instance 0.
        """
        return self.grafo.GRAFO0_URL

    @property
    def GRAFO1_URL(self) -> str:  # noqa: N802
        """Backward-compatible access to GRAFO instance 1 URL.

        Returns:
            Base URL of GRAFO instance 1.
        """
        return self.grafo.GRAFO1_URL

    @property
    def GRAFO2_URL(self) -> str:  # noqa: N802
        """Backward-compatible access to GRAFO instance 2 URL.

        Returns:
            Base URL of GRAFO instance 2.
        """
        return self.grafo.GRAFO2_URL

    @property
    def GRAFO3_URL(self) -> str:  # noqa: N802
        """Backward-compatible access to GRAFO instance 3 URL.

        Returns:
            Base URL of GRAFO instance 3.
        """
        return self.grafo.GRAFO3_URL

    @property
    def GRAFO4_URL(self) -> str:  # noqa: N802
        """Backward-compatible access to GRAFO instance 4 URL.

        Returns:
            Base URL of GRAFO instance 4.
        """
        return self.grafo.GRAFO4_URL

    @property
    def CORS_ORIGINS(self) -> list[str]:  # noqa: N802
        """Backward-compatible access to the CORS origin list.

        Returns:
            List of allowed CORS origin URL strings.
        """
        return self.api.CORS_ORIGINS

    def get_cors_origins(self) -> list[str]:
        """Return the list of allowed CORS origins.

        This method is retained for backward compatibility.  Prefer accessing
        ``settings.CORS_ORIGINS`` or ``settings.api.CORS_ORIGINS`` directly.

        Returns:
            List of allowed CORS origin URL strings.
        """
        return self.api.CORS_ORIGINS


# ---------------------------------------------------------------------------
# Module-level singleton – retained for drop-in backward compatibility.
# For test isolation, instantiate AppSettings() directly with env overrides.
# ---------------------------------------------------------------------------

settings: AppSettings = AppSettings()
