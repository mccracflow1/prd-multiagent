"""Tests for grafo_3.config — Settings and get_settings()."""
from __future__ import annotations

import pytest
from unittest.mock import patch


def test_settings_defaults():
    """Settings can be instantiated with defaults (no .env needed)."""
    from grafo_3.config import Settings

    s = Settings(_env_file=None)
    assert s.mcp_server_url == "http://localhost:8001"
    assert s.log_level == "INFO"
    assert s.log_format == "console"
    assert s.max_rondas_total == 1
    assert s.max_rondas_sin_progreso == 2
    assert s.min_rondas_antes_cierre == 1
    assert s.db_pool_size == 20
    assert s.po_actor_id == "00000000-0000-0000-0000-000000000001"


def test_settings_env_override(monkeypatch):
    """Environment variables override defaults."""
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("MCP_SERVER_URL", "http://mcp:9999")
    monkeypatch.setenv("MAX_RONDAS_TOTAL", "5")

    from grafo_3.config import Settings

    s = Settings(_env_file=None)
    assert s.log_level == "DEBUG"
    assert s.mcp_server_url == "http://mcp:9999"
    assert s.max_rondas_total == 5


def test_get_settings_returns_singleton():
    """get_settings() returns a cached instance (lru_cache)."""
    from grafo_3.config import get_settings

    s1 = get_settings()
    s2 = get_settings()
    assert s1 is s2


def test_settings_azure_fields():
    """Azure OpenAI fields have expected defaults."""
    from grafo_3.config import Settings

    s = Settings(_env_file=None)
    assert s.azure_openai_deployment == "gpt-4o"
    assert s.openai_api_version == "2024-12-01-preview"
    assert "openai.azure.com" in s.azure_openai_endpoint


def test_settings_database_url():
    """Database URL has expected default."""
    from grafo_3.config import Settings

    s = Settings(_env_file=None)
    assert "botsquad_grafo3" in s.database_url
    assert "postgresql" in s.database_url
