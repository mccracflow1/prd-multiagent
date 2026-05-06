"""Configuración del servicio grafo_3_generacion_hu via pydantic-settings."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# config.py está en: grafo_3_generacion_hu/grafo_3/config.py
# .env está en:      grafo_3_generacion_hu/.env
_ENV_FILE = Path(__file__).parent.parent / ".env"


class Settings(BaseSettings):
    # --- LLM (Azure OpenAI) ---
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
    database_url: str = "postgresql://postgres:postgres@localhost:5432/botsquad_grafo3"
    db_pool_size: int = 20

    # --- Observabilidad ---
    log_level: str = "INFO"
    log_format: str = "console"  # "console" | "json"
    otel_exporter_otlp_endpoint: str = ""  # Vacío = disable
    langchain_tracing_v2: bool = False

    # --- Loop de generación de HUs ---
    max_rondas_sin_progreso: int = 2   # Escala HUs sin cobertura al PO
    max_rondas_total: int = 1          # Hard limit — 1 ronda produce exactamente las HUs planificadas
    min_rondas_antes_cierre: int = 1   # El Sub Crítico puede declarar completitud desde ronda 1

    # --- Actor PO (usuario fijo del sistema) ---
    po_actor_id: str = "00000000-0000-0000-0000-000000000001"

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Retorna la instancia cacheada de Settings."""
    return Settings()
