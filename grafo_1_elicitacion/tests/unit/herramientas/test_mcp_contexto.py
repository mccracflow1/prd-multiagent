"""Unit tests for grafo_1.herramientas.mcp_contexto."""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


def _make_tracer():
    tracer = MagicMock()
    span = MagicMock()
    tracer.start_as_current_span.return_value.__enter__ = MagicMock(return_value=span)
    tracer.start_as_current_span.return_value.__exit__ = MagicMock(return_value=False)
    return tracer


@pytest.mark.asyncio
async def test_leer_se_diag_extracts_contenido():
    from grafo_1.herramientas.mcp_contexto import leer_se_diag

    with patch("grafo_1.herramientas.mcp_contexto.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_contexto.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value={"contenido": {"titulo": "Feature X"}, "id": "art-1"})
        result = await leer_se_diag("feat-1")

    assert result == {"titulo": "Feature X"}


@pytest.mark.asyncio
async def test_leer_se_diag_returns_raw_when_no_contenido():
    from grafo_1.herramientas.mcp_contexto import leer_se_diag

    with patch("grafo_1.herramientas.mcp_contexto.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_contexto.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value={"titulo": "Feature X"})
        result = await leer_se_diag("feat-1")

    assert result == {"titulo": "Feature X"}


@pytest.mark.asyncio
async def test_leer_se_diag_returns_none_when_empty():
    from grafo_1.herramientas.mcp_contexto import leer_se_diag

    with patch("grafo_1.herramientas.mcp_contexto.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_contexto.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value=None)
        result = await leer_se_diag("feat-1")

    assert result is None


@pytest.mark.asyncio
async def test_leer_se_diag_raises_on_error():
    from grafo_1.herramientas.mcp_contexto import leer_se_diag

    with patch("grafo_1.herramientas.mcp_contexto.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_contexto.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(side_effect=RuntimeError("boom"))
        with pytest.raises(RuntimeError):
            await leer_se_diag("feat-1")


@pytest.mark.asyncio
async def test_leer_se_comp_extracts_contenido():
    from grafo_1.herramientas.mcp_contexto import leer_se_comp

    with patch("grafo_1.herramientas.mcp_contexto.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_contexto.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value={"contenido": {"comp": "data"}})
        result = await leer_se_comp("feat-1")

    assert result == {"comp": "data"}


@pytest.mark.asyncio
async def test_upsert_contexto_sesion_calls_mcp():
    from grafo_1.herramientas.mcp_contexto import upsert_contexto_sesion

    with patch("grafo_1.herramientas.mcp_contexto.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_contexto.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value={"id": "ctx-1"})
        result = await upsert_contexto_sesion("feat-1", {"key": "val"})

    mc.call_tool.assert_called_once()
    call_args = mc.call_tool.call_args[1]
    assert call_args["tool_name"] == "contexto_upsert"
    assert call_args["arguments"]["grafo_id"] == "GRAFO_1"
    assert call_args["arguments"]["feature_id"] == "feat-1"


@pytest.mark.asyncio
async def test_leer_contexto_sesion_returns_contenido():
    from grafo_1.herramientas.mcp_contexto import leer_contexto_sesion

    with patch("grafo_1.herramientas.mcp_contexto.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_contexto.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value={"contenido": {"reglasNegocio": ["r1"]}})
        result = await leer_contexto_sesion("feat-1")

    assert result == {"reglasNegocio": ["r1"]}


@pytest.mark.asyncio
async def test_leer_contexto_sesion_returns_empty_on_none():
    from grafo_1.herramientas.mcp_contexto import leer_contexto_sesion

    with patch("grafo_1.herramientas.mcp_contexto.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_contexto.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value=None)
        result = await leer_contexto_sesion("feat-1")

    assert result == {}


@pytest.mark.asyncio
async def test_leer_contexto_sesion_returns_empty_on_exception():
    from grafo_1.herramientas.mcp_contexto import leer_contexto_sesion

    with patch("grafo_1.herramientas.mcp_contexto.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_contexto.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(side_effect=RuntimeError("mcp down"))
        result = await leer_contexto_sesion("feat-1")

    assert result == {}
