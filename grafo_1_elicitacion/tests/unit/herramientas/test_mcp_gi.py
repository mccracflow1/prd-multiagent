"""Unit tests for grafo_1.herramientas.mcp_gi."""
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
async def test_upsert_gi_borrador_calls_gi_escribir():
    from grafo_1.herramientas.mcp_gi import upsert_gi_borrador

    with patch("grafo_1.herramientas.mcp_gi.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_gi.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value={"id": "gi-art-1"})
        result = await upsert_gi_borrador("feat-1", {"featureId": "feat-1"})

    assert result == {"id": "gi-art-1"}
    call_args = mc.call_tool.call_args[1]
    assert call_args["tool_name"] == "gi_escribir"
    assert call_args["arguments"]["grafo_id"] == "GRAFO_1"
    assert call_args["arguments"]["tipo"] == "GI_BORRADOR"


@pytest.mark.asyncio
async def test_upsert_gi_borrador_raises_on_error():
    from grafo_1.herramientas.mcp_gi import upsert_gi_borrador

    with patch("grafo_1.herramientas.mcp_gi.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_gi.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(side_effect=RuntimeError("mcp fail"))
        with pytest.raises(RuntimeError):
            await upsert_gi_borrador("feat-1", {})


@pytest.mark.asyncio
async def test_leer_gi_borrador_returns_result():
    from grafo_1.herramientas.mcp_gi import leer_gi_borrador

    with patch("grafo_1.herramientas.mcp_gi.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_gi.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value={"featureId": "feat-1"})
        result = await leer_gi_borrador("feat-1")

    assert result == {"featureId": "feat-1"}
    call_args = mc.call_tool.call_args[1]
    assert call_args["tool_name"] == "gi_leer"
    assert call_args["arguments"]["tipo"] == "GI_BORRADOR"


@pytest.mark.asyncio
async def test_leer_gi_borrador_returns_none_when_empty():
    from grafo_1.herramientas.mcp_gi import leer_gi_borrador

    with patch("grafo_1.herramientas.mcp_gi.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_gi.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value=None)
        result = await leer_gi_borrador("feat-1")

    assert result is None


@pytest.mark.asyncio
async def test_leer_gi_borrador_raises_on_error():
    from grafo_1.herramientas.mcp_gi import leer_gi_borrador

    with patch("grafo_1.herramientas.mcp_gi.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_gi.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(side_effect=RuntimeError("down"))
        with pytest.raises(RuntimeError):
            await leer_gi_borrador("feat-1")
