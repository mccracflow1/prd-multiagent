"""Unit tests for grafo_1.nodos.leer_contexto_inicial."""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from grafo_1.estado import estado_inicial


def _patch_ws():
    return patch("grafo_1.nodos.leer_contexto_inicial.ws_manager")


@pytest.mark.asyncio
async def test_leer_contexto_inicial_happy_path():
    from grafo_1.nodos.leer_contexto_inicial import leer_contexto_inicial

    estado = estado_inicial("feat-1")
    se_diag = {"titulo": "Feature X"}
    se_comp = {"comp": "data"}

    with patch("grafo_1.nodos.leer_contexto_inicial.leer_se_diag", new_callable=AsyncMock, return_value=se_diag), \
         patch("grafo_1.nodos.leer_contexto_inicial.leer_se_comp", new_callable=AsyncMock, return_value=se_comp), \
         patch("grafo_1.nodos.leer_contexto_inicial.crear_sesion_elicitacion", new_callable=AsyncMock, return_value="ses-1"), \
         _patch_ws() as mws:
        mws.broadcast = AsyncMock()
        result = await leer_contexto_inicial(estado)

    assert result["se_diag"] == se_diag
    assert result["se_comp"] == se_comp
    assert result["sesion_id"] == "ses-1"
    assert result["fase_actual"] == "INICIANDO"


@pytest.mark.asyncio
async def test_leer_contexto_inicial_missing_se_diag():
    from grafo_1.nodos.leer_contexto_inicial import leer_contexto_inicial

    estado = estado_inicial("feat-1")

    with patch("grafo_1.nodos.leer_contexto_inicial.leer_se_diag", new_callable=AsyncMock, return_value=None), \
         patch("grafo_1.nodos.leer_contexto_inicial.leer_se_comp", new_callable=AsyncMock, return_value={"comp": "ok"}), \
         patch("grafo_1.nodos.leer_contexto_inicial.crear_sesion_elicitacion", new_callable=AsyncMock), \
         _patch_ws() as mws:
        mws.broadcast = AsyncMock()
        result = await leer_contexto_inicial(estado)

    assert result["fase_actual"] == "ERROR"
    assert "SE_DIAG" in result["error_mensaje"]


@pytest.mark.asyncio
async def test_leer_contexto_inicial_missing_se_comp():
    from grafo_1.nodos.leer_contexto_inicial import leer_contexto_inicial

    estado = estado_inicial("feat-1")

    with patch("grafo_1.nodos.leer_contexto_inicial.leer_se_diag", new_callable=AsyncMock, return_value={"d": 1}), \
         patch("grafo_1.nodos.leer_contexto_inicial.leer_se_comp", new_callable=AsyncMock, return_value=None), \
         patch("grafo_1.nodos.leer_contexto_inicial.crear_sesion_elicitacion", new_callable=AsyncMock), \
         _patch_ws() as mws:
        mws.broadcast = AsyncMock()
        result = await leer_contexto_inicial(estado)

    assert result["fase_actual"] == "ERROR"
    assert "SE_COMP" in result["error_mensaje"]


@pytest.mark.asyncio
async def test_leer_contexto_inicial_missing_feature_id():
    from grafo_1.nodos.leer_contexto_inicial import leer_contexto_inicial

    estado = estado_inicial("feat-1")
    estado["feature_id"] = ""  # type: ignore[index]

    result = await leer_contexto_inicial(estado)

    assert result["fase_actual"] == "ERROR"
    assert "feature_id" in result["error_mensaje"]


@pytest.mark.asyncio
async def test_leer_contexto_inicial_exception_path():
    from grafo_1.nodos.leer_contexto_inicial import leer_contexto_inicial

    estado = estado_inicial("feat-1")

    with patch("grafo_1.nodos.leer_contexto_inicial.leer_se_diag", new_callable=AsyncMock, side_effect=RuntimeError("mcp boom")), \
         patch("grafo_1.nodos.leer_contexto_inicial.leer_se_comp", new_callable=AsyncMock, return_value={}), \
         _patch_ws() as mws:
        mws.broadcast = AsyncMock()
        result = await leer_contexto_inicial(estado)

    assert result["fase_actual"] == "ERROR"
    assert "mcp boom" in result["error_mensaje"]
