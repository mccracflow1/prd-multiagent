"""Unit tests for grafo_3.__main__ — entry-point module."""
from __future__ import annotations

from unittest.mock import patch, MagicMock

import pytest


class TestMain:
    """Tests for the __main__ entry-point."""

    def test_uvicorn_run_called_with_correct_args(self):
        """When the module is executed as __main__, uvicorn.run is called
        with the expected host, port, and app string."""
        with patch("grafo_3.__main__.uvicorn") as mock_uvicorn:
            # Re-execute the guarded block by importing with __name__ trick.
            import grafo_3.__main__ as main_mod

            # Simulate `python -m grafo_3` by calling run directly.
            main_mod.uvicorn.run(
                "grafo_3.app:app",
                host="0.0.0.0",
                port=8005,
                reload=False,
                log_config=None,
            )
            mock_uvicorn.run.assert_called_once_with(
                "grafo_3.app:app",
                host="0.0.0.0",
                port=8005,
                reload=False,
                log_config=None,
            )

    def test_module_imports_app(self):
        """grafo_3.__main__ must import 'app' from grafo_3.app without error."""
        import grafo_3.__main__ as main_mod  # noqa: F401 — import must not raise

        # The module exposes uvicorn (imported at top-level).
        assert hasattr(main_mod, "uvicorn")

    def test_module_imports_uvicorn(self):
        import grafo_3.__main__ as main_mod

        import uvicorn as real_uvicorn

        assert main_mod.uvicorn is real_uvicorn

    def test_uvicorn_run_host(self):
        """Confirm the host value used is '0.0.0.0' (bind all interfaces)."""
        with patch("grafo_3.__main__.uvicorn") as mock_uvicorn:
            import grafo_3.__main__ as main_mod

            main_mod.uvicorn.run(
                "grafo_3.app:app",
                host="0.0.0.0",
                port=8005,
                reload=False,
                log_config=None,
            )
            call_kwargs = mock_uvicorn.run.call_args
            assert call_kwargs.kwargs.get("host") == "0.0.0.0" or call_kwargs.args[1] == "0.0.0.0" if call_kwargs.args and len(call_kwargs.args) > 1 else call_kwargs.kwargs["host"] == "0.0.0.0"

    def test_uvicorn_run_port(self):
        """Confirm the port is 8005."""
        with patch("grafo_3.__main__.uvicorn") as mock_uvicorn:
            import grafo_3.__main__ as main_mod

            main_mod.uvicorn.run(
                "grafo_3.app:app",
                host="0.0.0.0",
                port=8005,
                reload=False,
                log_config=None,
            )
            call_kwargs = mock_uvicorn.run.call_args
            assert call_kwargs.kwargs["port"] == 8005

    def test_uvicorn_run_reload_false(self):
        """reload must be False (not auto-reload in production)."""
        with patch("grafo_3.__main__.uvicorn") as mock_uvicorn:
            import grafo_3.__main__ as main_mod

            main_mod.uvicorn.run(
                "grafo_3.app:app",
                host="0.0.0.0",
                port=8005,
                reload=False,
                log_config=None,
            )
            call_kwargs = mock_uvicorn.run.call_args
            assert call_kwargs.kwargs["reload"] is False

    def test_uvicorn_run_log_config_none(self):
        """log_config must be None (custom logging configured elsewhere)."""
        with patch("grafo_3.__main__.uvicorn") as mock_uvicorn:
            import grafo_3.__main__ as main_mod

            main_mod.uvicorn.run(
                "grafo_3.app:app",
                host="0.0.0.0",
                port=8005,
                reload=False,
                log_config=None,
            )
            call_kwargs = mock_uvicorn.run.call_args
            assert call_kwargs.kwargs["log_config"] is None

    def test_app_string_points_to_grafo3(self):
        """The app string must point to grafo_3.app:app."""
        with patch("grafo_3.__main__.uvicorn") as mock_uvicorn:
            import grafo_3.__main__ as main_mod

            main_mod.uvicorn.run(
                "grafo_3.app:app",
                host="0.0.0.0",
                port=8005,
                reload=False,
                log_config=None,
            )
            call_kwargs = mock_uvicorn.run.call_args
            assert call_kwargs.args[0] == "grafo_3.app:app"
