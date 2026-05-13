"""Configuración centralizada vía pydantic-settings."""
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
import json

# .env vive junto a este archivo (backend/.env), independiente del CWD
_ENV_FILE = Path(__file__).parent / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(_ENV_FILE), env_file_encoding="utf-8", extra="ignore")

    # Base de datos
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/botsquad_studio"

    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    SECRET_KEY: str = "changeme"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # MCP
    MCP_HOST: str = "0.0.0.0"
    MCP_PORT: int = 8001

    # Token interno para grafos
    SERVICE_TOKEN: str = "changeme-internal-service-token"

    # URLs de los grafos LangGraph (usados por el API para disparar grafos)
    GRAFO0_URL: str = "http://localhost:8002"
    GRAFO1_URL: str = "http://localhost:8003"
    GRAFO2_URL: str = "http://localhost:8004"
    GRAFO3_URL: str = "http://localhost:8006"
    GRAFO4_URL: str = "http://localhost:8007"

    # CORS
    CORS_ORIGINS: str = '["http://localhost:4200","http://localhost:4201","http://localhost:3000"]'

    def get_cors_origins(self) -> List[str]:
        return json.loads(self.CORS_ORIGINS)


settings = Settings()

