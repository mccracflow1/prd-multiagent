"""Unit tests for grafo_3.herramientas.mcp_interrupt."""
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


class TestCrearInterrupt:
    @pytest.mark.asyncio
    async def test_returns_interrupt_id(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_interrupt.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_interrupt.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value={"id": "int-1"})
            from grafo_3.herramientas.mcp_interrupt import crear_interrupt
            result = await crear_interrupt.__wrapped__("feat-1", "PLAN_REVISION", {"key": "val"})
        assert result == "int-1"

    @pytest.mark.asyncio
    async def test_sends_grafo_id(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_interrupt.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_interrupt.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value={"id": "int-1"})
            from grafo_3.herramientas.mcp_interrupt import crear_interrupt
            await crear_interrupt.__wrapped__("feat-1", "PLAN_REVISION", {})
            _, args = mock_client.call_tool.call_args[0]
        assert args["grafo_id"] == "GRAFO_3"
        assert args["feature_id"] == "feat-1"
        assert args["tipo"] == "PLAN_REVISION"

    @pytest.mark.asyncio
    async def test_reraises_on_exception(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_interrupt.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_interrupt.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(side_effect=RuntimeError("fail"))
            from grafo_3.herramientas.mcp_interrupt import crear_interrupt
            with pytest.raises(RuntimeError):
                await crear_interrupt.__wrapped__("feat-1", "PLAN_REVISION", {})


class TestLeerInterruptActivo:
    @pytest.mark.asyncio
    async def test_returns_interrupt_dict(self):
        tracer = _make_tracer()
        expected = {"id": "int-1", "tipo": "PLAN_REVISION"}
        with (
            patch("grafo_3.herramientas.mcp_interrupt.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_interrupt.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value=expected)
            from grafo_3.herramientas.mcp_interrupt import leer_interrupt_activo
            result = await leer_interrupt_activo.__wrapped__("feat-1")
        assert result == expected

    @pytest.mark.asyncio
    async def test_returns_none_when_no_interrupt(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_interrupt.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_interrupt.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(return_value=None)
            from grafo_3.herramientas.mcp_interrupt import leer_interrupt_activo
            result = await leer_interrupt_activo.__wrapped__("feat-1")
        assert result is None

    @pytest.mark.asyncio
    async def test_reraises_on_exception(self):
        tracer = _make_tracer()
        with (
            patch("grafo_3.herramientas.mcp_interrupt.get_tracer", return_value=tracer),
            patch("grafo_3.herramientas.mcp_interrupt.mcp_client") as mock_client,
        ):
            mock_client.call_tool = AsyncMock(side_effect=RuntimeError("fail"))
            from grafo_3.herramientas.mcp_interrupt import leer_interrupt_activo
            with pytest.raises(RuntimeError):
                await leer_interrupt_activo.__wrapped__("feat-1")


class TestMarcarProcesado:
    @pytest.mark.asyncio
    async def test_delegates_to_cliente_interno(self):
        with patch("grafo_3.servicios.cliente_interno.marcar_interrupt_procesado", new_callable=AsyncMock, return_value=True):
            from grafo_3.herramientas.mcp_interrupt import marcar_procesado
            result = await marcar_procesado("int-1")
        assert result is True
