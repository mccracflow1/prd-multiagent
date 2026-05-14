"""Unit tests for grafo_1.herramientas.mcp_adr."""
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
async def test_leer_adrs_returns_list_when_result_is_list():
    from grafo_1.herramientas.mcp_adr import leer_adrs

    with patch("grafo_1.herramientas.mcp_adr.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_adr.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value=[{"id": "adr-1"}])
        result = await leer_adrs("proj-1", "feat-1")

    assert result == [{"id": "adr-1"}]


@pytest.mark.asyncio
async def test_leer_adrs_extracts_from_dict():
    from grafo_1.herramientas.mcp_adr import leer_adrs

    with patch("grafo_1.herramientas.mcp_adr.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_adr.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value={"adrs": [{"id": "adr-2"}]})
        result = await leer_adrs("proj-1")

    assert result == [{"id": "adr-2"}]


@pytest.mark.asyncio
async def test_leer_adrs_returns_empty_on_unknown_type():
    from grafo_1.herramientas.mcp_adr import leer_adrs

    with patch("grafo_1.herramientas.mcp_adr.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_adr.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value="unexpected string")
        result = await leer_adrs("proj-1")

    assert result == []


@pytest.mark.asyncio
async def test_leer_adrs_returns_empty_on_exception():
    from grafo_1.herramientas.mcp_adr import leer_adrs

    with patch("grafo_1.herramientas.mcp_adr.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_adr.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(side_effect=RuntimeError("MCP down"))
        result = await leer_adrs("proj-1", "feat-1")

    assert result == []


@pytest.mark.asyncio
async def test_leer_adrs_passes_feature_id_when_provided():
    from grafo_1.herramientas.mcp_adr import leer_adrs

    with patch("grafo_1.herramientas.mcp_adr.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_adr.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value=[])
        await leer_adrs("proj-1", "feat-1")
        call_args = mc.call_tool.call_args
        assert call_args[1]["arguments"]["feature_id"] == "feat-1"


@pytest.mark.asyncio
async def test_leer_adrs_omits_feature_id_when_none():
    from grafo_1.herramientas.mcp_adr import leer_adrs

    with patch("grafo_1.herramientas.mcp_adr.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_adr.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value=[])
        await leer_adrs("proj-1", None)
        call_args = mc.call_tool.call_args
        assert "feature_id" not in call_args[1]["arguments"]
