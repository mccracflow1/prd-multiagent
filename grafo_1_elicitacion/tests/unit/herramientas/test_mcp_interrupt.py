"""Unit tests for grafo_1.herramientas.mcp_interrupt."""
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
async def test_crear_interrupt_returns_id():
    from grafo_1.herramientas.mcp_interrupt import crear_interrupt

    with patch("grafo_1.herramientas.mcp_interrupt.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_interrupt.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value={"id": "int-999"})
        result = await crear_interrupt("feat-1", "TANDA_PREGUNTAS", {"key": "val"})

    assert result == "int-999"
    call_args = mc.call_tool.call_args[1]
    assert call_args["tool_name"] == "interrupt_crear"
    assert call_args["arguments"]["grafo_id"] == "GRAFO_1"
    assert call_args["arguments"]["feature_id"] == "feat-1"
    assert call_args["arguments"]["thread_id"] == "feat-1"


@pytest.mark.asyncio
async def test_crear_interrupt_raises_on_error():
    from grafo_1.herramientas.mcp_interrupt import crear_interrupt

    with patch("grafo_1.herramientas.mcp_interrupt.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_interrupt.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(side_effect=RuntimeError("mcp fail"))
        with pytest.raises(RuntimeError):
            await crear_interrupt("feat-1", "TANDA_PREGUNTAS", {})


@pytest.mark.asyncio
async def test_leer_interrupt_activo_returns_dict():
    from grafo_1.herramientas.mcp_interrupt import leer_interrupt_activo

    with patch("grafo_1.herramientas.mcp_interrupt.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_interrupt.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value={"id": "int-1", "estado": "ESPERANDO_RESPUESTA"})
        result = await leer_interrupt_activo("feat-1")

    assert result == {"id": "int-1", "estado": "ESPERANDO_RESPUESTA"}
    call_args = mc.call_tool.call_args[1]
    assert call_args["arguments"]["grafo_id"] == "GRAFO_1"


@pytest.mark.asyncio
async def test_leer_interrupt_activo_returns_none_when_empty():
    from grafo_1.herramientas.mcp_interrupt import leer_interrupt_activo

    with patch("grafo_1.herramientas.mcp_interrupt.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_interrupt.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value=None)
        result = await leer_interrupt_activo("feat-1")

    assert result is None


@pytest.mark.asyncio
async def test_leer_interrupt_activo_raises_on_error():
    from grafo_1.herramientas.mcp_interrupt import leer_interrupt_activo

    with patch("grafo_1.herramientas.mcp_interrupt.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_interrupt.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(side_effect=RuntimeError("mcp fail"))
        with pytest.raises(RuntimeError):
            await leer_interrupt_activo("feat-1")


@pytest.mark.asyncio
async def test_marcar_procesado_delegates_to_cliente_interno():
    from grafo_1.herramientas.mcp_interrupt import marcar_procesado

    # marcar_interrupt_procesado is a lazy import inside marcar_procesado;
    # patch at the source module, not at mcp_interrupt's namespace.
    with patch("grafo_1.servicios.cliente_interno.marcar_interrupt_procesado", new_callable=AsyncMock) as m:
        m.return_value = True
        result = await marcar_procesado("int-1")

    assert result is True
    m.assert_called_once_with("int-1")
