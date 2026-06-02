"""Tests for grafo_0.config — Settings and get_settings."""
from __future__ import annotations

import pytest

from grafo_0.config import Settings, get_settings


def test_settings_defaults():
    """Settings can be instantiated without env vars (uses defaults)."""
    s = Settings()
    assert s.mcp_server_url == "http://localhost:8001"
    assert s.log_level == "INFO"
    assert s.log_format == "console"
    assert s.db_pool_size == 20
    assert s.ws_queue_maxsize == 1000


def test_get_settings_returns_settings_instance():
    """get_settings returns a Settings object."""
    s = get_settings()
    assert isinstance(s, Settings)


def test_get_settings_is_cached():
    """get_settings is lru_cache'd — same object returned each call."""
    s1 = get_settings()
    s2 = get_settings()
    assert s1 is s2


def test_settings_env_override(monkeypatch):
    """Settings reads overrides from env vars."""
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("WS_QUEUE_MAXSIZE", "500")
    # Create a fresh Settings instance (not through lru_cache)
    s = Settings()
    assert s.log_level == "DEBUG"
    assert s.ws_queue_maxsize == 500
