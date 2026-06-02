"""Unit tests for grafo_4.config."""
from __future__ import annotations


class TestSettings:
    def test_defaults(self):
        from grafo_4.config import Settings
        s = Settings(_env_file=None)
        assert s.api_port == 8005
        assert s.azure_openai_deployment == "gpt-4o"
        assert s.max_rondas_generacion == 4

    def test_get_settings_returns_singleton(self):
        from grafo_4.config import get_settings
        a = get_settings()
        b = get_settings()
        assert a is b

    def test_module_level_settings_is_settings_instance(self):
        from grafo_4.config import Settings, settings
        assert isinstance(settings, Settings)
