"""Tests for grafo_2.config — Settings and get_settings."""
from __future__ import annotations

from functools import lru_cache
from unittest.mock import patch

import pytest

from grafo_2.config import Settings, get_settings


def test_settings_defaults() -> None:
    """Verifica valores por defecto de Settings."""
    s = Settings(_env_file=None)  # type: ignore[call-arg]
    assert s.azure_openai_deployment == "gpt-4o"
    assert s.mcp_server_url == "http://localhost:8001"
    assert s.api_backend_url == "http://localhost:8000"
    assert s.log_level == "INFO"
    assert s.log_format == "console"
    assert s.max_rondas_sin_progreso == 3
    assert s.max_rondas_total == 6
    assert s.min_rondas_antes_cierre == 3
    assert s.lt_actor_id == "28101c20-6916-4e89-ada2-4504cf1c2564"
    assert s.langchain_tracing_v2 is False
    assert s.db_pool_size == 20


def test_settings_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    """Variables de entorno sobreescriben los defaults."""
    monkeypatch.setenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4-turbo")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("MAX_RONDAS_TOTAL", "10")
    s = Settings(_env_file=None)  # type: ignore[call-arg]
    assert s.azure_openai_deployment == "gpt-4-turbo"
    assert s.log_level == "DEBUG"
    assert s.max_rondas_total == 10


def test_get_settings_returns_settings_instance() -> None:
    """get_settings() retorna una instancia de Settings."""
    # Limpiar caché para test aislado
    get_settings.cache_clear()
    s = get_settings()
    assert isinstance(s, Settings)


def test_get_settings_is_cached() -> None:
    """get_settings() retorna la misma instancia en llamadas sucesivas."""
    get_settings.cache_clear()
    s1 = get_settings()
    s2 = get_settings()
    assert s1 is s2


def test_settings_case_insensitive(monkeypatch: pytest.MonkeyPatch) -> None:
    """Configuración es case-insensitive."""
    monkeypatch.setenv("MCP_SERVER_URL", "http://custom:9999")
    s = Settings(_env_file=None)  # type: ignore[call-arg]
    assert s.mcp_server_url == "http://custom:9999"
