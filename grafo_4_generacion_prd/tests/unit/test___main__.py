"""Unit tests for grafo_4.__main__ entry point."""
from __future__ import annotations

from unittest.mock import MagicMock, patch


def test_main_calls_uvicorn_run():
    """Importing __main__ with __name__ == '__main__' triggers uvicorn.run."""
    mock_settings = MagicMock(
        api_host="0.0.0.0",
        api_port=8005,
        log_level="INFO",
    )

    with (
        patch("grafo_4.config.settings", mock_settings),
        patch("uvicorn.run") as mock_run,
    ):
        # Execute the __main__ block by running the module as __main__
        import runpy
        runpy.run_module("grafo_4.__main__", run_name="__main__", alter_sys=False)

    mock_run.assert_called_once()
    call_kwargs = mock_run.call_args[1]
    assert call_kwargs["factory"] is True
    assert call_kwargs["reload"] is False
