"""Tests for grafo_3.herramientas.mcp_adr."""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


def _mock_tracer_ctx():
    span = MagicMock()
    span.__enter__ = MagicMock(return_value=span)
    span.__exit__ = MagicMock(return_value=False)
    tracer = MagicMock()
    tracer.start_as_current_span.return_value = span
    return tracer


@pytest.mark.asyncio
async def test_leer_adrs_returns_list_result():
    """leer_adrs returns list when MCP returns a list."""
    with patch("grafo_3.herramientas.mcp_adr.mcp_client") as mock_client, \
         patch("grafo_3.herramientas.mcp_adr.get_tracer", return_value=_mock_tracer_ctx()):

        mock_client.call_tool = AsyncMock(return_value=[{"id": "adr-1"}])
        from grafo_3.herramientas.mcp_adr import leer_adrs

        result = await leer_adrs("proj-1", "feat-1")

    assert result == [{"id": "adr-1"}]


@pytest.mark.asyncio
async def test_leer_adrs_returns_adrs_from_dict_result():
    """leer_adrs extracts 'adrs' when MCP returns a dict."""
    with patch("grafo_3.herramientas.mcp_adr.mcp_client") as mock_client, \
         patch("grafo_3.herramientas.mcp_adr.get_tracer", return_value=_mock_tracer_ctx()):

        mock_client.call_tool = AsyncMock(return_value={"adrs": [{"id": "adr-2"}], "total": 1})
        from grafo_3.herramientas.mcp_adr import leer_adrs

        result = await leer_adrs("proj-1", "feat-1")

    assert result == [{"id": "adr-2"}]


@pytest.mark.asyncio
async def test_leer_adrs_returns_empty_on_unexpected_type():
    """leer_adrs returns [] when MCP returns unexpected type."""
    with patch("grafo_3.herramientas.mcp_adr.mcp_client") as mock_client, \
         patch("grafo_3.herramientas.mcp_adr.get_tracer", return_value=_mock_tracer_ctx()):

        mock_client.call_tool = AsyncMock(return_value="unexpected string")
        from grafo_3.herramientas.mcp_adr import leer_adrs

        result = await leer_adrs("proj-1", None)

    assert result == []


@pytest.mark.asyncio
async def test_leer_adrs_returns_empty_on_exception():
    """leer_adrs returns [] gracefully on MCP error (tenacity reraise=True but final except)."""
    with patch("grafo_3.herramientas.mcp_adr.mcp_client") as mock_client, \
         patch("grafo_3.herramientas.mcp_adr.get_tracer", return_value=_mock_tracer_ctx()):

        mock_client.call_tool = AsyncMock(side_effect=RuntimeError("MCP down"))

        # tenacity has reraise=True — but the outer except catches and returns []
        from grafo_3.herramientas.mcp_adr import leer_adrs

        # The function has a bare except that returns []
        result = await leer_adrs.__wrapped__("proj-1", "feat-1")  # bypass tenacity

    assert result == []


@pytest.mark.asyncio
async def test_leer_adrs_without_feature_id():
    """leer_adrs calls MCP with only proyecto_id when feature_id is None."""
    with patch("grafo_3.herramientas.mcp_adr.mcp_client") as mock_client, \
         patch("grafo_3.herramientas.mcp_adr.get_tracer", return_value=_mock_tracer_ctx()):

        mock_client.call_tool = AsyncMock(return_value=[])
        from grafo_3.herramientas.mcp_adr import leer_adrs

        await leer_adrs("proj-1", None)

    call_args = mock_client.call_tool.call_args
    assert "feature_id" not in call_args[0][1]
