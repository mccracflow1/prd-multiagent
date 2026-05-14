"""Unit tests for grafo_4.herramientas.mcp_gi."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _mock_tracer():
    mock_span = MagicMock()
    mock_span.__enter__ = MagicMock(return_value=mock_span)
    mock_span.__exit__ = MagicMock(return_value=False)
    mock_tracer = MagicMock()
    mock_tracer.start_as_current_span.return_value = mock_span
    return mock_tracer


class TestLeerGiBorrador:
    @pytest.mark.asyncio
    async def test_returns_dict(self):
        from grafo_4.herramientas.mcp_gi import leer_gi_borrador
        with (
            patch("grafo_4.herramientas.mcp_gi.mcp_client") as mock_client,
            patch("grafo_4.herramientas.mcp_gi.get_tracer", return_value=_mock_tracer()),
        ):
            mock_client.call_tool = AsyncMock(return_value={"contenido": {}})
            result = await leer_gi_borrador.__wrapped__("feat-1")
        assert result == {"contenido": {}}

    @pytest.mark.asyncio
    async def test_returns_none_if_empty(self):
        from grafo_4.herramientas.mcp_gi import leer_gi_borrador
        with (
            patch("grafo_4.herramientas.mcp_gi.mcp_client") as mock_client,
            patch("grafo_4.herramientas.mcp_gi.get_tracer", return_value=_mock_tracer()),
        ):
            mock_client.call_tool = AsyncMock(return_value=None)
            result = await leer_gi_borrador.__wrapped__("feat-1")
        assert result is None


class TestLeerGiFinal:
    @pytest.mark.asyncio
    async def test_returns_dict(self):
        from grafo_4.herramientas.mcp_gi import leer_gi_final
        with (
            patch("grafo_4.herramientas.mcp_gi.mcp_client") as mock_client,
            patch("grafo_4.herramientas.mcp_gi.get_tracer", return_value=_mock_tracer()),
        ):
            mock_client.call_tool = AsyncMock(return_value={"tipo": "GI_FINAL"})
            result = await leer_gi_final.__wrapped__("feat-1")
        assert result == {"tipo": "GI_FINAL"}

    @pytest.mark.asyncio
    async def test_raises_on_error(self):
        from grafo_4.herramientas.mcp_gi import leer_gi_final
        with (
            patch("grafo_4.herramientas.mcp_gi.mcp_client") as mock_client,
            patch("grafo_4.herramientas.mcp_gi.get_tracer", return_value=_mock_tracer()),
        ):
            mock_client.call_tool = AsyncMock(side_effect=RuntimeError("mcp fail"))
            with pytest.raises(RuntimeError):
                await leer_gi_final.__wrapped__("feat-1")
