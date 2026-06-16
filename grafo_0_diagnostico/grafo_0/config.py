"""Configuración del servicio grafo_0_diagnostico via pydantic-settings."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Ruta absoluta al .env del proyecto grafo_0_diagnostico
# config.py está en: grafo_0_diagnostico/grafo_0/config.py
# .env está en:      grafo_0_diagnostico/.env
_ENV_FILE = Path(__file__).parent.parent / ".env"


class Settings(BaseSettings):
    # --- LLM (Azure OpenAI) ---
    # La API key se carga desde grafo_0_diagnostico/.env (gitignored) o env var del sistema.
    # Coincide con el patrón usado en grafo_1..grafo_4.
    azure_openai_api_key: str = ""
    azure_openai_endpoint: str = "https://n8n-llm-pruebas.openai.azure.com/"
    azure_openai_deployment: str = "gpt-4o"
    openai_api_version: str = "2024-12-01-preview"

    # --- MCP Server ---
    mcp_server_url: str = "http://localhost:8001"

    # --- API Backend (señalización interna) ---
    api_backend_url: str = "http://localhost:8000"
    service_token: str = ""

    # --- PostgreSQL (LangGraph checkpointer) ---
    # Formato postgresql:// (psycopg3 para AsyncPostgresSaver).
    # asyncpg también acepta este prefijo en el health check de /ready.
    database_url: str = "postgresql://postgres:postgres@localhost:5432/botsquad_grafo0"
    db_pool_size: int = 20
    db_max_overflow: int = 40
    db_pool_recycle: int = 3600

    # --- Observabilidad ---
    log_level: str = "INFO"
    log_format: str = "console"  # "console" | "json"
    otel_exporter_otlp_endpoint: str = ""  # Vacío = disable
    langchain_tracing_v2: bool = False

    # --- WebSocket ---
    ws_queue_maxsize: int = 1000

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Retorna la instancia cacheada de Settings."""
    return Settings()
