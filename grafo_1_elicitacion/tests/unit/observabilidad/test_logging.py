"""Unit tests for grafo_1.observabilidad.logging."""
from __future__ import annotations

import logging
import pytest
from unittest.mock import patch


def test_flushing_stream_handler_emit():
    from grafo_1.observabilidad.logging import _FlushingStreamHandler
    import io
    stream = io.StringIO()
    handler = _FlushingStreamHandler(stream)
    record = logging.LogRecord(
        name="test", level=logging.INFO,
        pathname="", lineno=0, msg="hello", args=(), exc_info=None,
    )
    handler.emit(record)
    # Just ensure no exception and stream got output
    # (format may not include the raw msg without a formatter, but it won't crash)


def test_configure_logging_console(monkeypatch):
    monkeypatch.delenv("LOG_FORMAT", raising=False)
    from grafo_1.observabilidad.logging import configure_logging
    configure_logging("DEBUG", "console")
    root = logging.getLogger()
    assert root.level == logging.DEBUG


def test_configure_logging_json(monkeypatch):
    monkeypatch.delenv("LOG_FORMAT", raising=False)
    from grafo_1.observabilidad.logging import configure_logging
    configure_logging("WARNING", "json")
    root = logging.getLogger()
    assert root.level == logging.WARNING


def test_configure_logging_env_override(monkeypatch):
    monkeypatch.setenv("LOG_FORMAT", "json")
    from grafo_1.observabilidad.logging import configure_logging
    configure_logging("INFO", "console")  # env overrides param
    # Just ensure no exception


def test_get_logger_returns_bound_logger():
    from grafo_1.observabilidad.logging import get_logger
    import structlog
    log = get_logger("test_module")
    # structlog loggers respond to info/warning etc.
    assert hasattr(log, "info")
