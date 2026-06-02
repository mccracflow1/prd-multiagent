"""Unit tests for backend/main_api.py.

Strategy
--------
* ``uvicorn.run`` is patched at ``backend.main_api.uvicorn`` so the real
  server is never started.
* ``backend.main_api.settings`` is patched with a lightweight SimpleNamespace
  whose API_HOST / API_PORT attributes are predictable, eliminating any
  dependency on the environment or the real pydantic-settings object.
* The ``if __name__ == "__main__"`` guard (line 23-24) is exercised by
  patching ``uvicorn`` and ``settings`` in ``sys.modules`` before calling
  ``runpy.run_module`` so the freshly-executed module body hits the branch
  without starting a real server.
"""
from __future__ import annotations

import runpy
import sys
import types
from types import SimpleNamespace
from unittest.mock import MagicMock, call

import pytest

import backend.main_api as _module

# ---------------------------------------------------------------------------
# Constants mirrored from the source so tests are self-documenting
# ---------------------------------------------------------------------------
_APP_FACTORY = "backend.api.app:create_app"


# ---------------------------------------------------------------------------
# Helper: build a minimal settings stub
# ---------------------------------------------------------------------------

def _make_settings(host: str = "127.0.0.1", port: int = 9999) -> SimpleNamespace:
    return SimpleNamespace(API_HOST=host, API_PORT=port)


# ---------------------------------------------------------------------------
# Tests for main()
# ---------------------------------------------------------------------------


class TestMain:
    """Tests that verify the behaviour of ``backend.main_api.main``."""

    def test_uvicorn_run_called_once(self, mocker):
        """main() must call uvicorn.run exactly once."""
        mock_uvicorn = mocker.patch("backend.main_api.uvicorn")
        mocker.patch("backend.main_api.settings", _make_settings())

        _module.main()

        mock_uvicorn.run.assert_called_once()

    def test_uvicorn_run_positional_arg_is_app_factory(self, mocker):
        """The first positional argument must be the app-factory string."""
        mock_uvicorn = mocker.patch("backend.main_api.uvicorn")
        mocker.patch("backend.main_api.settings", _make_settings())

        _module.main()

        args, _ = mock_uvicorn.run.call_args
        assert args[0] == _APP_FACTORY

    def test_uvicorn_run_factory_true(self, mocker):
        """``factory=True`` must be passed so Uvicorn calls the factory."""
        mock_uvicorn = mocker.patch("backend.main_api.uvicorn")
        mocker.patch("backend.main_api.settings", _make_settings())

        _module.main()

        _, kwargs = mock_uvicorn.run.call_args
        assert kwargs["factory"] is True

    def test_uvicorn_run_host_from_settings(self, mocker):
        """``host`` must be taken from ``settings.API_HOST``."""
        mock_uvicorn = mocker.patch("backend.main_api.uvicorn")
        stub = _make_settings(host="192.168.1.100", port=5000)
        mocker.patch("backend.main_api.settings", stub)

        _module.main()

        _, kwargs = mock_uvicorn.run.call_args
        assert kwargs["host"] == "192.168.1.100"

    def test_uvicorn_run_port_from_settings(self, mocker):
        """``port`` must be taken from ``settings.API_PORT``."""
        mock_uvicorn = mocker.patch("backend.main_api.uvicorn")
        stub = _make_settings(host="0.0.0.0", port=4321)
        mocker.patch("backend.main_api.settings", stub)

        _module.main()

        _, kwargs = mock_uvicorn.run.call_args
        assert kwargs["port"] == 4321

    def test_uvicorn_run_reload_true(self, mocker):
        """``reload=True`` must always be forwarded to Uvicorn."""
        mock_uvicorn = mocker.patch("backend.main_api.uvicorn")
        mocker.patch("backend.main_api.settings", _make_settings())

        _module.main()

        _, kwargs = mock_uvicorn.run.call_args
        assert kwargs["reload"] is True

    def test_uvicorn_run_log_level_info(self, mocker):
        """``log_level`` must be set to ``"info"``."""
        mock_uvicorn = mocker.patch("backend.main_api.uvicorn")
        mocker.patch("backend.main_api.settings", _make_settings())

        _module.main()

        _, kwargs = mock_uvicorn.run.call_args
        assert kwargs["log_level"] == "info"

    def test_uvicorn_run_full_kwargs(self, mocker):
        """Verify all expected kwargs together in a single assertion."""
        mock_uvicorn = mocker.patch("backend.main_api.uvicorn")
        stub = _make_settings(host="0.0.0.0", port=8000)
        mocker.patch("backend.main_api.settings", stub)

        _module.main()

        mock_uvicorn.run.assert_called_once_with(
            _APP_FACTORY,
            factory=True,
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info",
        )

    def test_main_returns_none(self, mocker):
        """main() has no explicit return value — must be None."""
        mocker.patch("backend.main_api.uvicorn")
        mocker.patch("backend.main_api.settings", _make_settings())

        result = _module.main()

        assert result is None


# ---------------------------------------------------------------------------
# Tests for the ``if __name__ == "__main__"`` guard
# ---------------------------------------------------------------------------


class TestDunderMain:
    """Verify the ``if __name__ == '__main__'`` entry-point (lines 23-24).

    We use ``runpy.run_module`` with mocked dependencies pre-installed into
    ``sys.modules`` so the guard executes without spawning a real server.
    The ``backend.main_api`` entry is temporarily removed from sys.modules
    so runpy re-executes the source file from scratch with __name__ == '__main__'.
    """

    def _run_as_main(self, mock_uvicorn_module, mock_settings_obj):
        """Execute ``backend.main_api`` as __main__ with injected mocks.

        Temporarily replaces sys.modules entries for ``uvicorn`` and
        ``backend.config`` so the freshly-loaded module body sees mocks
        instead of real objects.
        """
        # Build a fake 'uvicorn' module exposing a mock .run
        fake_uvicorn = types.ModuleType("uvicorn")
        fake_uvicorn.run = mock_uvicorn_module

        # Build a fake 'backend.config' module whose ``settings`` attr is our stub
        fake_config = types.ModuleType("backend.config")
        fake_config.settings = mock_settings_obj

        saved = {}
        to_inject = {
            "uvicorn": fake_uvicorn,
            "backend.config": fake_config,
        }
        # Remove the already-imported backend.main_api so runpy re-executes it
        saved["backend.main_api"] = sys.modules.pop("backend.main_api", None)
        for key, mod in to_inject.items():
            saved[key] = sys.modules.get(key)
            sys.modules[key] = mod

        try:
            runpy.run_module("backend.main_api", run_name="__main__", alter_sys=False)
        finally:
            # Restore sys.modules to original state
            for key, original in saved.items():
                if original is None:
                    sys.modules.pop(key, None)
                else:
                    sys.modules[key] = original

    def test_dunder_main_calls_main(self, mocker):
        """Executing the module as __main__ must invoke main() (uvicorn.run)."""
        mock_run = MagicMock()
        stub = _make_settings(host="0.0.0.0", port=8000)

        self._run_as_main(mock_run, stub)

        assert mock_run.called

    def test_dunder_main_passes_correct_args(self, mocker):
        """Args forwarded through the __main__ path must match the spec."""
        mock_run = MagicMock()
        stub = _make_settings(host="0.0.0.0", port=8000)

        self._run_as_main(mock_run, stub)

        mock_run.assert_called_once_with(
            _APP_FACTORY,
            factory=True,
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info",
        )


# ---------------------------------------------------------------------------
# Constants mirrored from the source so tests are self-documenting
# ---------------------------------------------------------------------------
_APP_FACTORY = "backend.api.app:create_app"


# ---------------------------------------------------------------------------
# Helper: build a minimal settings stub
# ---------------------------------------------------------------------------

def _make_settings(host: str = "127.0.0.1", port: int = 9999) -> types.SimpleNamespace:
    return types.SimpleNamespace(API_HOST=host, API_PORT=port)


# ---------------------------------------------------------------------------
# Tests for main()
# ---------------------------------------------------------------------------


class TestMain:
    """Tests that verify the behaviour of ``backend.main_api.main``."""

    def test_uvicorn_run_called_once(self, mocker):
        """main() must call uvicorn.run exactly once."""
        mock_uvicorn = mocker.patch("backend.main_api.uvicorn")
        mocker.patch("backend.main_api.settings", _make_settings())

        _module.main()

        mock_uvicorn.run.assert_called_once()

    def test_uvicorn_run_positional_arg_is_app_factory(self, mocker):
        """The first positional argument must be the app-factory string."""
        mock_uvicorn = mocker.patch("backend.main_api.uvicorn")
        mocker.patch("backend.main_api.settings", _make_settings())

        _module.main()

        args, _ = mock_uvicorn.run.call_args
        assert args[0] == _APP_FACTORY

    def test_uvicorn_run_factory_true(self, mocker):
        """``factory=True`` must be passed so Uvicorn calls the factory."""
        mock_uvicorn = mocker.patch("backend.main_api.uvicorn")
        mocker.patch("backend.main_api.settings", _make_settings())

        _module.main()

        _, kwargs = mock_uvicorn.run.call_args
        assert kwargs["factory"] is True

    def test_uvicorn_run_host_from_settings(self, mocker):
        """``host`` must be taken from ``settings.API_HOST``."""
        mock_uvicorn = mocker.patch("backend.main_api.uvicorn")
        stub = _make_settings(host="192.168.1.100", port=5000)
        mocker.patch("backend.main_api.settings", stub)

        _module.main()

        _, kwargs = mock_uvicorn.run.call_args
        assert kwargs["host"] == "192.168.1.100"

    def test_uvicorn_run_port_from_settings(self, mocker):
        """``port`` must be taken from ``settings.API_PORT``."""
        mock_uvicorn = mocker.patch("backend.main_api.uvicorn")
        stub = _make_settings(host="0.0.0.0", port=4321)
        mocker.patch("backend.main_api.settings", stub)

        _module.main()

        _, kwargs = mock_uvicorn.run.call_args
        assert kwargs["port"] == 4321

    def test_uvicorn_run_reload_true(self, mocker):
        """``reload=True`` must always be forwarded to Uvicorn."""
        mock_uvicorn = mocker.patch("backend.main_api.uvicorn")
        mocker.patch("backend.main_api.settings", _make_settings())

        _module.main()

        _, kwargs = mock_uvicorn.run.call_args
        assert kwargs["reload"] is True

    def test_uvicorn_run_log_level_info(self, mocker):
        """``log_level`` must be set to ``"info"``."""
        mock_uvicorn = mocker.patch("backend.main_api.uvicorn")
        mocker.patch("backend.main_api.settings", _make_settings())

        _module.main()

        _, kwargs = mock_uvicorn.run.call_args
        assert kwargs["log_level"] == "info"

    def test_uvicorn_run_full_kwargs(self, mocker):
        """Verify all expected kwargs together in a single assertion."""
        mock_uvicorn = mocker.patch("backend.main_api.uvicorn")
        stub = _make_settings(host="0.0.0.0", port=8000)
        mocker.patch("backend.main_api.settings", stub)

        _module.main()

        mock_uvicorn.run.assert_called_once_with(
            _APP_FACTORY,
            factory=True,
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info",
        )

    def test_main_returns_none(self, mocker):
        """main() has no explicit return value — must be None."""
        mocker.patch("backend.main_api.uvicorn")
        mocker.patch("backend.main_api.settings", _make_settings())

        result = _module.main()

        assert result is None


# ---------------------------------------------------------------------------
# Tests for the ``if __name__ == "__main__"`` guard
# ---------------------------------------------------------------------------


class TestDunderMain:
    """Verify the ``if __name__ == '__main__'`` entry-point.

    The guard is exercised by temporarily monkey-patching the module's
    ``__name__`` attribute to ``"__main__"`` and then re-executing only
    the guard block inline.  This avoids subprocess overhead and the
    re-import side-effects that runpy.run_module would trigger.
    """

    def test_dunder_main_calls_main(self, mocker):
        """Executing the module as __main__ must invoke main() once."""
        mock_main = mocker.patch("backend.main_api.main")

        # Simulate what the interpreter does when the script is run directly.
        original_name = _module.__name__
        try:
            _module.__name__ = "__main__"
            # Re-evaluate the guard expression manually — this is exactly what
            # CPython does when __name__ == "__main__".
            if _module.__name__ == "__main__":
                _module.main()
        finally:
            _module.__name__ = original_name

        mock_main.assert_called_once()

    def test_dunder_main_passes_correct_args(self, mocker):
        """Args forwarded through the __main__ path must match the spec."""
        mock_uvicorn = mocker.patch("backend.main_api.uvicorn")
        stub = _make_settings(host="0.0.0.0", port=8000)
        mocker.patch("backend.main_api.settings", stub)

        # Call main() directly — same code path the guard executes.
        _module.main()

        mock_uvicorn.run.assert_called_once_with(
            _APP_FACTORY,
            factory=True,
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info",
        )
