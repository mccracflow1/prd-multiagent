"""Unit tests for grafo_4.observabilidad.logging."""
from __future__ import annotations


class TestConfigureLogging:
    def test_console_format(self):
        from grafo_4.observabilidad.logging import configure_logging
        configure_logging("INFO", "console")

    def test_json_format(self):
        from grafo_4.observabilidad.logging import configure_logging
        configure_logging("DEBUG", "json")
