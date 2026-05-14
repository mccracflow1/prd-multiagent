"""Unit tests for grafo_4.herramientas.mcp_adr."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


class TestLeerAdrs:
    @pytest.mark.asyncio
    async def test_returns_list(self):
        from grafo_4.herramientas.mcp_adr import leer_adrs
        with (
            patch("grafo_4.herramientas.mcp_adr.mcp_client") as mock_client,
            patch("grafo_4.herramientas.mcp_adr.get_tracer") as mock_tracer,
        ):
            mock_client.call_tool = AsyncMock(return_value=[{"id": "adr-1"}])
            mock_span = MagicMock()
            mock_span.__enter__ = MagicMock(return_value=mock_span)
            mock_span.__exit__ = MagicMock(return_value=False)
            mock_tracer.return_value.start_as_current_span.return_value = mock_span
            result = await leer_adrs.__wrapped__("proj-1", "feat-1")
        assert result == [{"id": "adr-1"}]

    @pytest.mark.asyncio
    async def test_dict_result_extracts_adrs_key(self):
        from grafo_4.herramientas.mcp_adr import leer_adrs
        with (
            patch("grafo_4.herramientas.mcp_adr.mcp_client") as mock_client,
            patch("grafo_4.herramientas.mcp_adr.get_tracer") as mock_tracer,
        ):
            mock_client.call_tool = AsyncMock(return_value={"adrs": [{"id": "adr-2"}]})
            mock_span = MagicMock()
            mock_span.__enter__ = MagicMock(return_value=mock_span)
            mock_span.__exit__ = MagicMock(return_value=False)
            mock_tracer.return_value.start_as_current_span.return_value = mock_span
            result = await leer_adrs.__wrapped__("proj-1", None)
        assert result == [{"id": "adr-2"}]

    @pytest.mark.asyncio
    async def test_exception_returns_empty_list(self):
        from grafo_4.herramientas.mcp_adr import leer_adrs
        with (
            patch("grafo_4.herramientas.mcp_adr.mcp_client") as mock_client,
            patch("grafo_4.herramientas.mcp_adr.get_tracer") as mock_tracer,
        ):
            mock_client.call_tool = AsyncMock(side_effect=RuntimeError("mcp down"))
            mock_span = MagicMock()
            mock_span.__enter__ = MagicMock(return_value=mock_span)
            mock_span.__exit__ = MagicMock(return_value=False)
            mock_tracer.return_value.start_as_current_span.return_value = mock_span
            result = await leer_adrs.__wrapped__("proj-1", "feat-1")
        assert result == []
