"""Unit tests for grafo_1.__main__ — package entry point."""
from __future__ import annotations

from unittest.mock import patch


class TestMain:
    def test_main_is_called_when_run_as_module(self):
        """When __main__.py is executed as __main__, it calls grafo_1.main.main()."""
        with patch("grafo_1.main.main") as mock_main:
            # Simulate executing the module as __main__ by importing and
            # manually triggering the guard block via runpy.
            import runpy

            runpy.run_module("grafo_1", run_name="__main__", alter_sys=False)

        mock_main.assert_called_once()

    def test_main_not_called_on_import(self):
        """Importing grafo_1.__main__ without running as __main__ does NOT call main()."""
        with patch("grafo_1.main.main") as mock_main:
            import grafo_1.__main__  # noqa: F401

        mock_main.assert_not_called()
