"""Unit tests for grafo_4.herramientas.mcp_interrupt."""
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


class TestCrearInterrupt:
    @pytest.mark.asyncio
    async def test_returns_interrupt_id(self):
        from grafo_4.herramientas.mcp_interrupt import crear_interrupt
        with (
            patch("grafo_4.herramientas.mcp_interrupt.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_interrupt.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(return_value={"id": "int-42"})
            result = await crear_interrupt.__wrapped__("prd-1", "feat-1", "PRD_REVISION", {})
        assert result == "int-42"

    @pytest.mark.asyncio
    async def test_raises_on_error(self):
        from grafo_4.herramientas.mcp_interrupt import crear_interrupt
        with (
            patch("grafo_4.herramientas.mcp_interrupt.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_interrupt.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(side_effect=RuntimeError("fail"))
            with pytest.raises(RuntimeError):
                await crear_interrupt.__wrapped__("prd-1", "feat-1", "PRD_REVISION", {})


class TestLeerInterruptActivo:
    @pytest.mark.asyncio
    async def test_returns_interrupt(self):
        from grafo_4.herramientas.mcp_interrupt import leer_interrupt_activo
        with (
            patch("grafo_4.herramientas.mcp_interrupt.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_interrupt.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(return_value={"id": "int-1", "tipo": "PRD_REVISION"})
            result = await leer_interrupt_activo.__wrapped__("prd-1")
        assert result["id"] == "int-1"

    @pytest.mark.asyncio
    async def test_returns_none_if_no_interrupt(self):
        from grafo_4.herramientas.mcp_interrupt import leer_interrupt_activo
        with (
            patch("grafo_4.herramientas.mcp_interrupt.mcp_client") as mc,
            patch("grafo_4.herramientas.mcp_interrupt.get_tracer", return_value=_mock_tracer()),
        ):
            mc.call_tool = AsyncMock(return_value=None)
            result = await leer_interrupt_activo.__wrapped__("prd-1")
        assert result is None


class TestMarcarProcesado:
    @pytest.mark.asyncio
    async def test_delegates_to_cliente_interno(self):
        from grafo_4.herramientas.mcp_interrupt import marcar_procesado
        with patch("grafo_4.servicios.cliente_interno.marcar_interrupt_procesado", new_callable=AsyncMock, return_value=True) as mock_fn:
            result = await marcar_procesado("int-1")
        assert result is True
