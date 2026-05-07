"""Configuración centralizada vía pydantic-settings."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # ── Servidor ──────────────────────────────────────────────────────────────
    api_host: str = "0.0.0.0"
    api_port: int = 8005

    # ── Azure OpenAI ──────────────────────────────────────────────────────────
    azure_openai_api_key: str = ""
    azure_openai_endpoint: str = ""
    azure_openai_deployment: str = "gpt-4o"
    openai_api_version: str = "2024-12-01-preview"

    # ── Servicios internos ────────────────────────────────────────────────────
    mcp_server_url: str = "http://localhost:8001"
    api_backend_url: str = "http://localhost:8000"
    service_token: str = "changeme-internal-service-token"

    # ── PostgreSQL (checkpointer LangGraph) ───────────────────────────────────
    database_url: str = "postgresql://postgres:postgres@localhost:5432/botsquad_grafo4"
    db_pool_size: int = 20

    # ── Observabilidad ────────────────────────────────────────────────────────
    log_level: str = "INFO"
    log_format: str = "console"
    otel_exporter_otlp_endpoint: str = ""

    # ── Lógica de negocio ─────────────────────────────────────────────────────
    max_rondas_generacion: int = 4
    lt_actor_id: str = "00000000-0000-0000-0000-000000000002"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
