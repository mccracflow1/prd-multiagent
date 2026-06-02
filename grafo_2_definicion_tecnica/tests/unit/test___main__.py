"""Tests for grafo_2.__main__ — entry point."""
from __future__ import annotations

from unittest.mock import patch


def test_uvicorn_run_called_with_correct_args() -> None:
    """Verifica que uvicorn.run se llama con los parámetros correctos."""
    with patch("uvicorn.run") as mock_run:
        # Re-ejecutar el bloque __main__ simulando __name__ == "__main__"
        import grafo_2.__main__ as main_mod  # noqa: F401 — importar para side effects

        # El bloque if __name__ == "__main__" no se ejecuta en import,
        # así que lo llamamos directamente.
        with patch.object(main_mod, "__name__", "__main__"):
            # Simular la ejecución del bloque
            import importlib
            with patch("uvicorn.run") as mock_run2:
                # Ejecutar el código del módulo como si fuera __main__
                exec(  # noqa: S102
                    compile(
                        open(main_mod.__file__).read(),  # type: ignore[arg-type]
                        main_mod.__file__,  # type: ignore[arg-type]
                        "exec",
                    ),
                    {"__name__": "__main__", "uvicorn": __import__("uvicorn")},
                )
                mock_run2.assert_called_once_with(
                    "grafo_2.app:app",
                    host="0.0.0.0",
                    port=8004,
                    reload=False,
                    log_config=None,
                )
