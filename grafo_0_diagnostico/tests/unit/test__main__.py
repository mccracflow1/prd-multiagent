"""Tests unitarios para grafo_0.__main__ (entry point uvicorn)."""
from __future__ import annotations

import sys
from unittest.mock import MagicMock, patch


def test_dunder_main_main_llama_uvicorn() -> None:
    """grafo_0.__main__.main() invoca uvicorn.run con los parámetros correctos."""
    # Re-import para aislar
    if "grafo_0.__main__" in sys.modules:
        del sys.modules["grafo_0.__main__"]

    with patch("uvicorn.run") as mock_run:
        from grafo_0.__main__ import main
        main()

    mock_run.assert_called_once_with(
        "grafo_0.app:app",
        host="0.0.0.0",
        port=8002,
        reload=mock_run.call_args[1]["reload"],  # valor viene del env _RELOAD
        log_config=None,
    )


def test_dunder_main_reload_default_false() -> None:
    """_RELOAD debe ser False si UVICORN_RELOAD no está seteado."""
    if "grafo_0.__main__" in sys.modules:
        del sys.modules["grafo_0.__main__"]

    with (
        patch.dict("os.environ", {}, clear=False),
        patch("uvicorn.run"),
    ):
        # Eliminar UVICORN_RELOAD si existe
        import os
        os.environ.pop("UVICORN_RELOAD", None)

        import importlib
        import grafo_0.__main__ as m
        importlib.reload(m)

        assert m._RELOAD is False


def test_dunder_main_reload_true_cuando_env_seteado() -> None:
    """_RELOAD debe ser True cuando UVICORN_RELOAD=true."""
    if "grafo_0.__main__" in sys.modules:
        del sys.modules["grafo_0.__main__"]

    with (
        patch.dict("os.environ", {"UVICORN_RELOAD": "true"}),
        patch("uvicorn.run"),
    ):
        import importlib
        import grafo_0.__main__ as m
        importlib.reload(m)

        assert m._RELOAD is True


def test_dunder_main_win32_event_loop_policy() -> None:
    """En win32, WindowsSelectorEventLoopPolicy debe configurarse."""
    import asyncio

    if sys.platform == "win32":
        # En Windows, verificar que el módulo setea el policy correcto
        if "grafo_0.__main__" in sys.modules:
            del sys.modules["grafo_0.__main__"]

        with patch("uvicorn.run"):
            import grafo_0.__main__  # noqa: F401

        policy = asyncio.get_event_loop_policy()
        assert isinstance(policy, asyncio.WindowsSelectorEventLoopPolicy)
    else:
        # En Linux/Mac, simplemente verificar que el módulo importa sin error
        if "grafo_0.__main__" in sys.modules:
            del sys.modules["grafo_0.__main__"]

        with patch("uvicorn.run"):
            import grafo_0.__main__  # noqa: F401
