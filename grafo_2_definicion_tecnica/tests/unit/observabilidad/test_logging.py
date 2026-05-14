"""Tests for grafo_2.observabilidad.logging — configure_logging."""
from __future__ import annotations

import logging
from unittest.mock import MagicMock, patch

import pytest

from grafo_2.observabilidad.logging import configure_logging


def test_configure_logging_console_format() -> None:
    """Configura structlog en modo console sin lanzar excepciones."""
    with patch("structlog.configure") as mock_configure, \
         patch("logging.basicConfig") as mock_basic:
        configure_logging(log_level="INFO", log_format="console")
        mock_configure.assert_called_once()
        mock_basic.assert_called_once()


def test_configure_logging_json_format() -> None:
    """En modo json se agrega JSONRenderer al pipeline de processors."""
    with patch("structlog.configure") as mock_configure, \
         patch("logging.basicConfig"):
        configure_logging(log_level="DEBUG", log_format="json")
        call_kwargs = mock_configure.call_args[1]
        processor_types = [type(p).__name__ for p in call_kwargs["processors"]]
        assert "JSONRenderer" in processor_types


def test_configure_logging_silences_noisy_loggers() -> None:
    """Los loggers ruidosos quedan en WARNING."""
    with patch("structlog.configure"), patch("logging.basicConfig"):
        configure_logging()
    for name in ("httpx", "httpcore", "uvicorn.access"):
        assert logging.getLogger(name).level == logging.WARNING


def test_configure_logging_invalid_level_falls_back_to_info() -> None:
    """Un log_level inválido no lanza excepción (fallback a INFO)."""
    with patch("structlog.configure"), patch("logging.basicConfig") as mock_basic:
        configure_logging(log_level="NONEXISTENT")
        _, kwargs = mock_basic.call_args
        assert kwargs["level"] == logging.INFO


def test_configure_logging_debug_level() -> None:
    """El nivel DEBUG se mapea correctamente."""
    with patch("structlog.configure"), patch("logging.basicConfig") as mock_basic:
        configure_logging(log_level="DEBUG")
        _, kwargs = mock_basic.call_args
        assert kwargs["level"] == logging.DEBUG
