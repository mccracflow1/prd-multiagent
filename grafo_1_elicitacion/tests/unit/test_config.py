"""Unit tests for grafo_1.config."""
from __future__ import annotations

import pytest
from unittest.mock import patch


def test_get_settings_returns_settings():
    from grafo_1.config import get_settings, Settings
    # Clear lru_cache before calling
    get_settings.cache_clear()
    s = get_settings()
    assert isinstance(s, Settings)


def test_settings_defaults():
    from grafo_1.config import Settings
    s = Settings(
        _env_file=None,  # type: ignore[call-arg]
    )
    assert s.mcp_server_url == "http://localhost:8001"
    assert s.log_level == "INFO"
    assert s.log_format == "console"
    assert s.db_pool_size == 20
    assert s.max_rondas_sin_progreso == 3


def test_get_settings_cached():
    from grafo_1.config import get_settings
    get_settings.cache_clear()
    s1 = get_settings()
    s2 = get_settings()
    assert s1 is s2
    get_settings.cache_clear()
