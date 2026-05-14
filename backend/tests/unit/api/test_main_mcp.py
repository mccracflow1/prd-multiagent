"""Unit tests for backend.main_mcp.

Strategy
--------
``backend.main_mcp`` calls ``_install_mcp_log_filter()`` at **import time** and
depends on two modules that may not exist in the test environment:

* ``backend.mcp.server``  — the MCP server instance
* ``backend.config``      — application settings

We inject lightweight ``MagicMock`` stubs into ``sys.modules`` *before* each
import so that the module-level code runs under full control.  The module is
evicted from ``sys.modules`` after each test so that every reload is fresh.
"""
from __future__ import annotations

import importlib
import logging
import sys
import types
from unittest.mock import MagicMock, patch


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_mock_settings(host: str = "0.0.0.0", port: int = 8001) -> MagicMock:
    """Return a settings mock with MCP_HOST / MCP_PORT attributes."""
    mock = MagicMock()
    mock.MCP_HOST = host
    mock.MCP_PORT = port
    return mock


def _inject_mcp_modules(mock_mcp: MagicMock, mock_settings: MagicMock) -> None:
    """
    Inject stub modules for ``backend.mcp``, ``backend.mcp.server``, and
    ``backend.config`` into ``sys.modules`` so that ``backend.main_mcp`` can be
    imported without the real sub-packages being present.
    """
    # --- backend.mcp (package stub) -----------------------------------------
    mcp_pkg = types.ModuleType("backend.mcp")
    sys.modules.setdefault("backend.mcp", mcp_pkg)

    # --- backend.mcp.server (module stub with `mcp` attribute) ---------------
    mcp_server_mod = types.ModuleType("backend.mcp.server")
    mcp_server_mod.mcp = mock_mcp  # type: ignore[attr-defined]
    sys.modules["backend.mcp.server"] = mcp_server_mod
    mcp_pkg.server = mcp_server_mod  # type: ignore[attr-defined]

    # --- backend.config (module stub with `settings` attribute) ---------------
    config_mod = types.ModuleType("backend.config")
    config_mod.settings = mock_settings  # type: ignore[attr-defined]
    sys.modules["backend.config"] = config_mod


def _cleanup_modules() -> None:
    """Remove ``backend.main_mcp`` (and optionally the stubs) from sys.modules."""
    for key in ("backend.main_mcp", "backend.mcp.server", "backend.mcp", "backend.config"):
        sys.modules.pop(key, None)


def _load_main_mcp(mock_mcp: MagicMock, mock_settings: MagicMock) -> types.ModuleType:
    """
    Inject dependency stubs then import ``backend.main_mcp`` fresh.

    Returns the loaded module object.
    """
    _cleanup_modules()
    _inject_mcp_modules(mock_mcp, mock_settings)
    import backend.main_mcp as module  # noqa: PLC0415
    return module


# ---------------------------------------------------------------------------
# _SuppressMCPNoise.filter()
# ---------------------------------------------------------------------------

class TestSuppressMCPNoiseFilter:
    """Tests for the logging.Filter subclass ``_SuppressMCPNoise``."""

    def setup_method(self) -> None:
        self._module = _load_main_mcp(MagicMock(), _make_mock_settings())
        self._filter_cls = self._module._SuppressMCPNoise  # type: ignore[attr-defined]
        self._filter = self._filter_cls()

    def teardown_method(self) -> None:
        _cleanup_modules()

    def _make_record(self, message: str) -> logging.LogRecord:
        return logging.LogRecord(
            name="uvicorn.access",
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg=message,
            args=(),
            exc_info=None,
        )

    # --- patterns that should be SUPPRESSED → filter returns False -----------

    def test_filter_suppresses_delete_mcp_http(self) -> None:
        record = self._make_record('"DELETE /mcp HTTP/1.1" 200')
        assert self._filter.filter(record) is False

    def test_filter_suppresses_delete_mcp_http_variant(self) -> None:
        record = self._make_record('127.0.0.1 - - "DELETE /mcp HTTP/2" 200 -')
        assert self._filter.filter(record) is False

    def test_filter_suppresses_delete_mcp_http_11(self) -> None:
        record = self._make_record('"DELETE /mcp HTTP/1.1" 204 -')
        assert self._filter.filter(record) is False

    # --- patterns that should PASS → filter returns True ---------------------

    def test_filter_passes_get_request(self) -> None:
        record = self._make_record('"GET /mcp HTTP/1.1" 200')
        assert self._filter.filter(record) is True

    def test_filter_passes_post_request(self) -> None:
        record = self._make_record('"POST /mcp HTTP/1.1" 200')
        assert self._filter.filter(record) is True

    def test_filter_passes_delete_other_path(self) -> None:
        record = self._make_record('"DELETE /api/v1/session HTTP/1.1" 204')
        assert self._filter.filter(record) is True

    def test_filter_passes_empty_message(self) -> None:
        record = self._make_record("")
        assert self._filter.filter(record) is True

    def test_filter_passes_arbitrary_text(self) -> None:
        record = self._make_record("Application startup complete.")
        assert self._filter.filter(record) is True

    def test_filter_passes_delete_mcp_without_http(self) -> None:
        """Pattern requires the literal ' HTTP' after '/mcp'."""
        record = self._make_record('"DELETE /mcp" 200')
        assert self._filter.filter(record) is True

    def test_filter_instance_is_logging_filter(self) -> None:
        assert isinstance(self._filter, logging.Filter)


# ---------------------------------------------------------------------------
# _install_mcp_log_filter()
# ---------------------------------------------------------------------------

class TestInstallMcpLogFilter:
    """Verify that ``_install_mcp_log_filter`` wires the filter correctly."""

    def teardown_method(self) -> None:
        _cleanup_modules()

    def test_install_adds_suppress_noise_filter_to_uvicorn_access_logger(self) -> None:
        """
        Patch ``logging.getLogger`` *before* the module is imported so we can
        capture the ``addFilter`` call made at module level.
        """
        mock_mcp = MagicMock()
        mock_settings = _make_mock_settings()

        mock_uvicorn_logger = MagicMock(spec=logging.Logger)

        def fake_get_logger(name: str = "") -> object:
            if name == "uvicorn.access":
                return mock_uvicorn_logger
            return logging.getLogger.__wrapped__(name) if hasattr(logging.getLogger, "__wrapped__") else MagicMock()

        _cleanup_modules()
        _inject_mcp_modules(mock_mcp, mock_settings)

        with patch("logging.getLogger", side_effect=fake_get_logger):
            import backend.main_mcp as module  # noqa: PLC0415

        # addFilter must have been called with a _SuppressMCPNoise instance
        assert mock_uvicorn_logger.addFilter.called, "addFilter was never called on uvicorn.access logger"
        added_filter = mock_uvicorn_logger.addFilter.call_args[0][0]
        assert isinstance(added_filter, module._SuppressMCPNoise)  # type: ignore[attr-defined]

    def test_install_adds_filter_to_real_uvicorn_access_logger(self) -> None:
        """
        Without patching getLogger, verify the real uvicorn.access logger gains
        a _SuppressMCPNoise filter after module import.
        """
        module = _load_main_mcp(MagicMock(), _make_mock_settings())

        uvicorn_logger = logging.getLogger("uvicorn.access")
        noise_filters = [f for f in uvicorn_logger.filters if isinstance(f, module._SuppressMCPNoise)]  # type: ignore[attr-defined]
        assert len(noise_filters) >= 1

    def test_install_called_explicitly_adds_another_filter(self) -> None:
        """Calling ``_install_mcp_log_filter()`` again adds another filter instance."""
        module = _load_main_mcp(MagicMock(), _make_mock_settings())

        uvicorn_logger = logging.getLogger("uvicorn.access")
        count_before = len(uvicorn_logger.filters)

        module._install_mcp_log_filter()  # type: ignore[attr-defined]

        assert len(uvicorn_logger.filters) == count_before + 1
        # Clean up extra filter so other tests are not affected.
        uvicorn_logger.filters.pop()


# ---------------------------------------------------------------------------
# main()
# ---------------------------------------------------------------------------

class TestMain:
    """Tests for the ``main()`` entrypoint function."""

    def teardown_method(self) -> None:
        _cleanup_modules()

    def test_main_calls_mcp_run_with_correct_transport_host_port(self) -> None:
        mock_mcp = MagicMock()
        mock_settings = _make_mock_settings(host="127.0.0.1", port=9999)

        module = _load_main_mcp(mock_mcp, mock_settings)
        module.main()

        mock_mcp.run.assert_called_once_with(
            transport="streamable-http",
            host="127.0.0.1",
            port=9999,
        )

    def test_main_uses_settings_host(self) -> None:
        mock_mcp = MagicMock()
        mock_settings = _make_mock_settings(host="10.0.0.1", port=8001)

        module = _load_main_mcp(mock_mcp, mock_settings)
        module.main()

        _, kwargs = mock_mcp.run.call_args
        assert kwargs["host"] == "10.0.0.1"

    def test_main_uses_settings_port(self) -> None:
        mock_mcp = MagicMock()
        mock_settings = _make_mock_settings(host="0.0.0.0", port=5050)

        module = _load_main_mcp(mock_mcp, mock_settings)
        module.main()

        _, kwargs = mock_mcp.run.call_args
        assert kwargs["port"] == 5050

    def test_main_transport_is_streamable_http(self) -> None:
        mock_mcp = MagicMock()

        module = _load_main_mcp(mock_mcp, _make_mock_settings())
        module.main()

        _, kwargs = mock_mcp.run.call_args
        assert kwargs["transport"] == "streamable-http"

    def test_main_calls_run_exactly_once(self) -> None:
        mock_mcp = MagicMock()

        module = _load_main_mcp(mock_mcp, _make_mock_settings())
        module.main()

        assert mock_mcp.run.call_count == 1

    def test_mcp_transport_module_constant(self) -> None:
        """``_MCP_TRANSPORT`` constant must equal ``'streamable-http'``."""
        module = _load_main_mcp(MagicMock(), _make_mock_settings())
        assert module._MCP_TRANSPORT == "streamable-http"  # type: ignore[attr-defined]
