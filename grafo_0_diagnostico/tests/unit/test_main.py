"""Tests unitarios para main.py (thin uvicorn wrapper)."""
from __future__ import annotations

from unittest.mock import patch, MagicMock

import main as main_module


def test_main_llama_uvicorn_run() -> None:
    """main() debe llamar a uvicorn.run con los parámetros correctos."""
    with patch("main.uvicorn") as mock_uvicorn:
        mock_uvicorn.run = MagicMock()
        main_module.main()

    mock_uvicorn.run.assert_called_once_with(
        "grafo_0.app:app",
        host="0.0.0.0",
        port=8002,
        reload=False,
        log_config=None,
    )


def test_main_constantes() -> None:
    assert main_module._HOST == "0.0.0.0"
    assert main_module._PORT == 8002


def test_main_modulo_importable() -> None:
    """El módulo main se importa sin errores."""
    import importlib
    import sys

    # Forzar reimport limpio
    if "main" in sys.modules:
        del sys.modules["main"]

    with patch("uvicorn.run"):
        import main as m
        assert hasattr(m, "main")
