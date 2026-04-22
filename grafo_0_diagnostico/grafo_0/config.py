"""Configuración del servicio grafo_0_diagnostico via pydantic-settings."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- LLM (Azure OpenAI) ---
    azure_openai_api_key: str = ""
    azure_openai_endpoint: str = ""
    azure_openai_deployment: str = "gpt-4o"
    openai_api_version: str = "2024-11-20"

    # --- MCP Server ---
    mcp_server_url: str = "http://localhost:8001"

    # --- API Backend (señalización interna) ---
    api_backend_url: str = "http://localhost:8000"
    service_token: str = ""

    # --- PostgreSQL (LangGraph checkpointer) ---
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/botsquad_grafo0"
    db_pool_size: int = 20
    db_max_overflow: int = 40
    db_pool_recycle: int = 3600

    # --- Observabilidad ---
    log_level: str = "INFO"
    otel_exporter_otlp_endpoint: str = ""  # Vacío = disable
    langchain_tracing_v2: bool = False

    # --- WebSocket ---
    ws_queue_maxsize: int = 1000

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Retorna la instancia cacheada de Settings."""
    return Settings()
