"""Unit tests for backend.api.logging_filters."""
from __future__ import annotations

import logging

import pytest

from backend.api.logging_filters import (
    SuppressAccessNoise,
    _UVICORN_ACCESS_LOGGER,
    install_suppress_access_noise,
)


# ---------------------------------------------------------------------------
# Constant
# ---------------------------------------------------------------------------


def test_uvicorn_access_logger_constant() -> None:
    assert _UVICORN_ACCESS_LOGGER == "uvicorn.access"


# ---------------------------------------------------------------------------
# SuppressAccessNoise.filter()
# ---------------------------------------------------------------------------


class TestSuppressAccessNoiseFilter:
    """Tests for SuppressAccessNoise.filter()."""

    def _make_filter(self) -> SuppressAccessNoise:
        return SuppressAccessNoise()

    def _record(self, msg: str) -> logging.LogRecord:
        return logging.makeLogRecord({"msg": msg})

    # -- should suppress (return False) ------------------------------------

    def test_suppresses_exact_health_get(self) -> None:
        f = self._make_filter()
        record = self._record('"GET /health HTTP/1.1" 200')
        assert f.filter(record) is False

    def test_suppresses_health_get_with_no_trailing_content(self) -> None:
        f = self._make_filter()
        record = self._record('"GET /health HTTP')
        assert f.filter(record) is False

    def test_suppresses_health_get_different_http_version(self) -> None:
        f = self._make_filter()
        record = self._record('"GET /health HTTP/2" 200 -')
        assert f.filter(record) is False

    def test_suppresses_health_get_with_prefix_text(self) -> None:
        f = self._make_filter()
        record = self._record('127.0.0.1 - - [01/Jan/2024] "GET /health HTTP/1.1" 200 -')
        assert f.filter(record) is False

    # -- should pass through (return True) ---------------------------------

    def test_allows_non_health_get(self) -> None:
        f = self._make_filter()
        record = self._record('"GET /api/bots HTTP/1.1" 200')
        assert f.filter(record) is True

    def test_allows_post_to_health(self) -> None:
        f = self._make_filter()
        record = self._record('"POST /health HTTP/1.1" 200')
        assert f.filter(record) is True

    def test_allows_get_healthz(self) -> None:
        """A different health endpoint path must not be suppressed."""
        f = self._make_filter()
        record = self._record('"GET /healthz HTTP/1.1" 200')
        assert f.filter(record) is True

    def test_allows_empty_message(self) -> None:
        f = self._make_filter()
        record = self._record("")
        assert f.filter(record) is True

    def test_allows_arbitrary_message(self) -> None:
        f = self._make_filter()
        record = self._record("Server started on port 8000")
        assert f.filter(record) is True

    def test_allows_get_health_without_http(self) -> None:
        """Pattern requires 'HTTP' keyword; bare path must not match."""
        f = self._make_filter()
        record = self._record('"GET /health "')
        assert f.filter(record) is True


# ---------------------------------------------------------------------------
# install_suppress_access_noise()
# ---------------------------------------------------------------------------


class TestInstallSuppressAccessNoise:
    """Tests for install_suppress_access_noise()."""

    def test_adds_filter_to_uvicorn_access_logger(self, mocker) -> None:
        mock_logger = mocker.MagicMock(spec=logging.Logger)
        mocker.patch("logging.getLogger", return_value=mock_logger)

        install_suppress_access_noise()

        logging.getLogger.assert_called_once_with("uvicorn.access")
        mock_logger.addFilter.assert_called_once()
        added_filter = mock_logger.addFilter.call_args[0][0]
        assert isinstance(added_filter, SuppressAccessNoise)

    def test_adds_a_new_instance_each_call(self, mocker) -> None:
        """Each call to install should add a fresh SuppressAccessNoise instance."""
        mock_logger = mocker.MagicMock(spec=logging.Logger)
        mocker.patch("logging.getLogger", return_value=mock_logger)

        install_suppress_access_noise()
        install_suppress_access_noise()

        assert mock_logger.addFilter.call_count == 2
        first = mock_logger.addFilter.call_args_list[0][0][0]
        second = mock_logger.addFilter.call_args_list[1][0][0]
        assert first is not second
        assert isinstance(first, SuppressAccessNoise)
        assert isinstance(second, SuppressAccessNoise)
