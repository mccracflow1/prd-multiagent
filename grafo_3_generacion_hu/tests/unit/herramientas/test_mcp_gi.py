"""Unit tests for grafo_3.herramientas.mcp_gi."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _make_tracer():
    span = MagicMock()
    span.__enter__ = MagicMock(return_value=span)
    span.__exit__ = MagicMock(return_value=False)
    tracer = MagicMock()
    tracer.start_as_current_span.return_value = span
    return tracer


class TestLeerGiFinal:
    @pytest.mark.asyncio
    async def test_returns_gi_dict(self):
        tracer = _make_tracer()
        expected = {"id": "gi-1", "contenido": {"titulo": "GI"}}
        with (
            patch("grafo_3.herramientas.mcp_gi.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_gi.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value=expected)
            from grafo_3.herramientas.mcp_gi import leer_gi_final
            result = await leer_gi_final.__wrapped__("feat-1")
        assert result == expected

    @pytest.mark.asyncio
    async def test_returns_none_when_empty(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_gi.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_gi.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value=None)
            from grafo_3.herramientas.mcp_gi import leer_gi_final
            result = await leer_gi_final.__wrapped__("feat-1")
        assert result is None

    @pytest.mark.asyncio
    async def test_passes_gi_final_type(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_gi.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_gi.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value={})
            from grafo_3.herramientas.mcp_gi import leer_gi_final
            await leer_gi_final.__wrapped__("feat-1")
            _, args = mock_client.call_tool.call_args[0]
        assert args["tipo"] == "GI_FINAL"

    @pytest.mark.asyncio
    async def test_reraises_on_exception(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_gi.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_gi.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(side_effect=RuntimeError("mcp down"))
            from grafo_3.herramientas.mcp_gi import leer_gi_final
            with pytest.raises(RuntimeError):
                await leer_gi_final.__wrapped__("feat-1")


class TestLeerGiBorrador:
    @pytest.mark.asyncio
    async def test_returns_borrador_dict(self):
        tracer = _make_tracer()
        expected = {"id": "gi-2", "contenido": {"casosDeUso": []}}
        with (
            patch("grafo_3.herramientas.mcp_gi.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_gi.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value=expected)
            from grafo_3.herramientas.mcp_gi import leer_gi_borrador
            result = await leer_gi_borrador.__wrapped__("feat-1")
        assert result == expected

    @pytest.mark.asyncio
    async def test_passes_gi_borrador_type(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_gi.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_gi.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value={})
            from grafo_3.herramientas.mcp_gi import leer_gi_borrador
            await leer_gi_borrador.__wrapped__("feat-1")
            _, args = mock_client.call_tool.call_args[0]
        assert args["tipo"] == "GI_BORRADOR"

    @pytest.mark.asyncio
    async def test_reraises_on_exception(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_gi.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_gi.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(side_effect=RuntimeError("fail"))
            from grafo_3.herramientas.mcp_gi import leer_gi_borrador
            with pytest.raises(RuntimeError):
                await leer_gi_borrador.__wrapped__("feat-1")
