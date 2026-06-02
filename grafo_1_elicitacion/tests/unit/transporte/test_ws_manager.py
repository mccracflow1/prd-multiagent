"""Unit tests for grafo_1.transporte.ws_manager."""
from __future__ import annotations

import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from grafo_1.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_1.transporte.ws_manager import WebSocketManager


def _make_ws(send_raises=False):
    ws = AsyncMock()
    if send_raises:
        ws.send_text.side_effect = Exception("socket closed")
    return ws


@pytest.mark.asyncio
async def test_connect_registers_socket():
    mgr = WebSocketManager()
    ws = _make_ws()
    with patch("grafo_1.observabilidad.metricas.ws_conexiones_activas") as m:
        m.labels.return_value = MagicMock()
        await mgr.connect("feat-1", ws)
    assert mgr.get_connection_count("feat-1") == 1


@pytest.mark.asyncio
async def test_disconnect_removes_socket():
    mgr = WebSocketManager()
    ws = _make_ws()
    with patch("grafo_1.observabilidad.metricas.ws_conexiones_activas") as m:
        m.labels.return_value = MagicMock()
        await mgr.connect("feat-1", ws)
        await mgr.disconnect("feat-1", ws)
    assert mgr.get_connection_count("feat-1") == 0


@pytest.mark.asyncio
async def test_disconnect_cleans_empty_feature():
    mgr = WebSocketManager()
    ws = _make_ws()
    with patch("grafo_1.observabilidad.metricas.ws_conexiones_activas") as m:
        m.labels.return_value = MagicMock()
        await mgr.connect("feat-1", ws)
        await mgr.disconnect("feat-1", ws)
    assert "feat-1" not in mgr._connections


@pytest.mark.asyncio
async def test_broadcast_sends_to_all_sockets():
    mgr = WebSocketManager()
    ws1, ws2 = _make_ws(), _make_ws()
    with patch("grafo_1.observabilidad.metricas.ws_conexiones_activas") as m:
        m.labels.return_value = MagicMock()
        await mgr.connect("feat-1", ws1)
        await mgr.connect("feat-1", ws2)
    evento = build_evento(TipoEventoWS.GRAFO_INICIADO, "feat-1")
    with patch("grafo_1.observabilidad.trazas.get_tracer") as mt:
        mt.return_value = MagicMock()
        mt.return_value.start_as_current_span.return_value.__enter__ = MagicMock(return_value=MagicMock())
        mt.return_value.start_as_current_span.return_value.__exit__ = MagicMock(return_value=False)
        await mgr.broadcast("feat-1", evento)
    ws1.send_text.assert_called_once()
    ws2.send_text.assert_called_once()


@pytest.mark.asyncio
async def test_broadcast_no_clients_noop():
    mgr = WebSocketManager()
    evento = build_evento(TipoEventoWS.GRAFO_INICIADO, "feat-x")
    with patch("grafo_1.observabilidad.trazas.get_tracer") as mt:
        mt.return_value = MagicMock()
        mt.return_value.start_as_current_span.return_value.__enter__ = MagicMock(return_value=MagicMock())
        mt.return_value.start_as_current_span.return_value.__exit__ = MagicMock(return_value=False)
        await mgr.broadcast("feat-x", evento)  # should not raise


@pytest.mark.asyncio
async def test_broadcast_removes_dead_socket():
    mgr = WebSocketManager()
    ws_ok = _make_ws()
    ws_dead = _make_ws(send_raises=True)
    with patch("grafo_1.observabilidad.metricas.ws_conexiones_activas") as m:
        m.labels.return_value = MagicMock()
        await mgr.connect("feat-1", ws_ok)
        await mgr.connect("feat-1", ws_dead)
    evento = build_evento(TipoEventoWS.GRAFO_INICIADO, "feat-1")
    with patch("grafo_1.observabilidad.trazas.get_tracer") as mt:
        mt.return_value = MagicMock()
        mt.return_value.start_as_current_span.return_value.__enter__ = MagicMock(return_value=MagicMock())
        mt.return_value.start_as_current_span.return_value.__exit__ = MagicMock(return_value=False)
        await mgr.broadcast("feat-1", evento)


@pytest.mark.asyncio
async def test_push_interrupt_activo_sends_event():
    mgr = WebSocketManager()
    ws = _make_ws()
    interrupt = {"id": "int-1", "tipo": "TANDA_PREGUNTAS", "estado": "ESPERANDO_RESPUESTA", "payload": {}}
    await mgr.push_interrupt_activo("feat-1", ws, interrupt)
    ws.send_text.assert_called_once()
    call_arg = ws.send_text.call_args[0][0]
    assert "INTERRUPT_HITL" in call_arg


@pytest.mark.asyncio
async def test_push_interrupt_activo_handles_send_error():
    mgr = WebSocketManager()
    ws = _make_ws(send_raises=True)
    interrupt = {"id": "int-1", "tipo": "TANDA_PREGUNTAS", "estado": "ESPERANDO_RESPUESTA", "payload": {}}
    # Should not raise
    await mgr.push_interrupt_activo("feat-1", ws, interrupt)


@pytest.mark.asyncio
async def test_connect_pushes_interrupt_if_provided():
    mgr = WebSocketManager()
    ws = _make_ws()
    interrupt = {"id": "int-1", "tipo": "TANDA_PREGUNTAS", "estado": "ESPERANDO_RESPUESTA", "payload": {}}
    with patch("grafo_1.observabilidad.metricas.ws_conexiones_activas") as m:
        m.labels.return_value = MagicMock()
        await mgr.connect("feat-1", ws, interrupt_activo=interrupt)
    ws.send_text.assert_called_once()


@pytest.mark.asyncio
async def test_close_feature_connections():
    mgr = WebSocketManager()
    ws = _make_ws()
    with patch("grafo_1.observabilidad.metricas.ws_conexiones_activas") as m:
        m.labels.return_value = MagicMock()
        await mgr.connect("feat-1", ws)
    await mgr.close_feature_connections("feat-1")
    ws.close.assert_called_once()
    assert mgr.get_connection_count("feat-1") == 0


def test_get_connection_count_zero_unknown_feature():
    mgr = WebSocketManager()
    assert mgr.get_connection_count("unknown") == 0
