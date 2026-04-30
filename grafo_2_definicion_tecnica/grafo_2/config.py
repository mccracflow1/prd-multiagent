"""Configuración del servicio grafo_2_definicion_tecnica via pydantic-settings."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# config.py está en: grafo_2_definicion_tecnica/grafo_2/config.py
# .env está en:      grafo_2_definicion_tecnica/.env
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
    database_url: str = "postgresql://postgres:postgres@localhost:5432/botsquad_grafo2"
    db_pool_size: int = 20

    # --- Observabilidad ---
    log_level: str = "INFO"
    log_format: str = "console"  # "console" | "json"
    otel_exporter_otlp_endpoint: str = ""  # Vacío = disable
    langchain_tracing_v2: bool = False

    # --- Loop de definición técnica ---
    max_rondas_sin_progreso: int = 3  # Escala items sin progreso al LT
    max_rondas_total: int = 6         # Hard limit — consolida GI Final con lo disponible
    min_rondas_antes_cierre: int = 3  # El Sub Crítico NO puede declarar completitud antes de esta ronda

    # --- Actor LT (Carlos Mendiola — usuario fijo del sistema) ---
    lt_actor_id: str = "28101c20-6916-4e89-ada2-4504cf1c2564"

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Retorna la instancia cacheada de Settings."""
    return Settings()
