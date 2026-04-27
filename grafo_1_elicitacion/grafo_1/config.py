"""Configuración del servicio grafo_1_elicitacion via pydantic-settings."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Ruta absoluta al .env del proyecto grafo_1_elicitacion
# config.py está en: grafo_1_elicitacion/grafo_1/config.py
# .env está en:      grafo_1_elicitacion/.env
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
    database_url: str = "postgresql://postgres:postgres@localhost:5432/botsquad_grafo1"
    db_pool_size: int = 20

    # --- Observabilidad ---
    log_level: str = "INFO"
    log_format: str = "console"  # "console" | "json"
    otel_exporter_otlp_endpoint: str = ""  # Vacío = disable
    langchain_tracing_v2: bool = False

    # --- Loop de elicitación ---
    max_rondas_sin_progreso: int = 3  # Escala items sin progreso
    max_rondas_total: int = 8         # Hard limit — consolida GI con lo disponible al llegar aquí
    min_rondas_antes_cierre: int = 5  # El Sub Crítico NO puede declarar completitud antes de esta ronda

    # --- Actor PO (María García — usuario fijo del sistema) ---
    po_actor_id: str = "d0e1f4db-3d1c-4d48-a15d-511095073b92"

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Retorna la instancia cacheada de Settings."""
    return Settings()
