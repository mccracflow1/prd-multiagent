"""Tests for grafo_3.observabilidad.logging."""
from __future__ import annotations

import logging
import pytest


def test_configure_logging_console(capfd):
    """configure_logging with console format does not raise."""
    from grafo_3.observabilidad.logging import configure_logging

    configure_logging("INFO", "console")
    # structlog configured — no exception


def test_configure_logging_json():
    """configure_logging with json format does not raise."""
    from grafo_3.observabilidad.logging import configure_logging

    configure_logging("DEBUG", "json")


def test_configure_logging_invalid_level():
    """configure_logging falls back to INFO for invalid level strings."""
    from grafo_3.observabilidad.logging import configure_logging

    configure_logging("INVALID_LEVEL", "console")
    # Should not raise — getattr with fallback


def test_configure_logging_silences_noisy_loggers():
    """configure_logging sets WARNING level for httpx, httpcore, uvicorn.access."""
    from grafo_3.observabilidad.logging import configure_logging

    configure_logging("DEBUG", "console")

    for noisy in ("httpx", "httpcore", "uvicorn.access"):
        assert logging.getLogger(noisy).level == logging.WARNING
