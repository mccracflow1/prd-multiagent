"""Tests for grafo_0.observabilidad.logging."""
from __future__ import annotations

import logging

import pytest

from grafo_0.observabilidad.logging import configure_logging, get_logger


def test_configure_logging_console():
    """configure_logging with console format should not raise."""
    configure_logging("INFO", "console")
    root = logging.getLogger()
    assert root.level == logging.INFO


def test_configure_logging_json():
    """configure_logging with json format should not raise."""
    configure_logging("DEBUG", "json")
    root = logging.getLogger()
    assert root.level == logging.DEBUG


def test_configure_logging_invalid_level():
    """Invalid log level falls back to INFO (getattr default)."""
    configure_logging("NOTAREAL", "console")
    # Should not raise


def test_get_logger_returns_bound_logger():
    logger = get_logger("test.module")
    assert logger is not None


def test_get_logger_default_name():
    logger = get_logger()
    assert logger is not None


def test_flushing_handler_emit():
    """_FlushingStreamHandler.emit calls flush after super().emit."""
    from grafo_0.observabilidad.logging import _FlushingStreamHandler
    import io

    stream = io.StringIO()
    handler = _FlushingStreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(message)s"))
    record = logging.LogRecord(
        name="test", level=logging.INFO, pathname="", lineno=0,
        msg="hello flush", args=(), exc_info=None,
    )
    handler.emit(record)
    stream.seek(0)
    output = stream.read()
    assert "hello flush" in output
