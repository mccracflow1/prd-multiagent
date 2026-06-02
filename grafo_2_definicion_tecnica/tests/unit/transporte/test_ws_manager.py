"""Tests for grafo_2.transporte.ws_manager — WebSocketManager."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_2.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_2.transporte.ws_manager import WebSocketManager

# ws_conexiones_activas is imported lazily INSIDE connect()/disconnect() bodies,
# so we must patch at the module where it lives, not where ws_manager would import it.
_METRIC_PATCH = "grafo_2.observabilidad.metricas.ws_conexiones_activas"


def _make_ws() -> AsyncMock:
    ws = AsyncMock()
    ws.send_text = AsyncMock()
    ws.close = AsyncMock()
    return ws


def _make_span() -> MagicMock:
    span = MagicMock()
    span.__enter__ = MagicMock(return_value=span)
    span.__exit__ = MagicMock(return_value=False)
    span.set_attribute = MagicMock()
    return span


def _make_tracer(span: MagicMock) -> MagicMock:
    t = MagicMock()
    t.start_as_current_span.return_value = span
    return t


class TestWebSocketManagerConnect:
    async def test_connect_adds_websocket(self) -> None:
        mgr = WebSocketManager()
        ws = _make_ws()
        with patch(_METRIC_PATCH) as mock_metric:
            mock_metric.labels.return_value = MagicMock()
            await mgr.connect("feat-x", ws)
        assert mgr.get_connection_count("feat-x") == 1

    async def test_connect_multiple_clients_same_feature(self) -> None:
        mgr = WebSocketManager()
        ws1, ws2 = _make_ws(), _make_ws()
        with patch(_METRIC_PATCH) as mock_metric:
            mock_metric.labels.return_value = MagicMock()
            await mgr.connect("feat-x", ws1)
            await mgr.connect("feat-x", ws2)
        assert mgr.get_connection_count("feat-x") == 2

    async def test_connect_with_interrupt_activo_pushes_event(self) -> None:
        mgr = WebSocketManager()
        ws = _make_ws()
        interrupt = {"id": "int-1", "tipo": "TANDA_PREGUNTAS", "estado": "ESPERANDO_RESPUESTA", "payload": {}}
        with patch(_METRIC_PATCH) as mock_metric:
            mock_metric.labels.return_value = MagicMock()
            await mgr.connect("feat-x", ws, interrupt_activo=interrupt)
        ws.send_text.assert_awaited_once()
        sent = ws.send_text.call_args[0][0]
        assert "INTERRUPT_HITL" in sent

    async def test_connect_without_interrupt_does_not_push(self) -> None:
        mgr = WebSocketManager()
        ws = _make_ws()
        with patch(_METRIC_PATCH) as mock_metric:
            mock_metric.labels.return_value = MagicMock()
            await mgr.connect("feat-x", ws)
        ws.send_text.assert_not_awaited()


class TestWebSocketManagerDisconnect:
    async def test_disconnect_removes_websocket(self) -> None:
        mgr = WebSocketManager()
        ws = _make_ws()
        with patch(_METRIC_PATCH) as mock_metric:
            mock_metric.labels.return_value = MagicMock()
            await mgr.connect("feat-x", ws)
            await mgr.disconnect("feat-x", ws)
        assert mgr.get_connection_count("feat-x") == 0

    async def test_disconnect_removes_feature_key_if_empty(self) -> None:
        mgr = WebSocketManager()
        ws = _make_ws()
        with patch(_METRIC_PATCH) as mock_metric:
            mock_metric.labels.return_value = MagicMock()
            await mgr.connect("feat-x", ws)
            await mgr.disconnect("feat-x", ws)
        assert "feat-x" not in mgr._connections

    async def test_disconnect_unknown_websocket_does_not_raise(self) -> None:
        mgr = WebSocketManager()
        ws = _make_ws()
        with patch(_METRIC_PATCH) as mock_metric:
            mock_metric.labels.return_value = MagicMock()
            await mgr.connect("feat-x", ws)
            other_ws = _make_ws()
            # Disconnecting a ws that was never connected should not raise
            await mgr.disconnect("feat-x", other_ws)


class TestWebSocketManagerBroadcast:
    async def test_broadcast_sends_to_all_clients(self) -> None:
        mgr = WebSocketManager()
        ws1, ws2 = _make_ws(), _make_ws()
        span = _make_span()
        tracer = _make_tracer(span)

        with patch(_METRIC_PATCH) as mock_metric, \
             patch("grafo_2.observabilidad.trazas.get_tracer", return_value=tracer):
            mock_metric.labels.return_value = MagicMock()
            await mgr.connect("feat-x", ws1)
            await mgr.connect("feat-x", ws2)
            evento = build_evento(TipoEventoWS.GRAFO_INICIADO, "feat-x")
            await mgr.broadcast("feat-x", evento)

        ws1.send_text.assert_awaited_once()
        ws2.send_text.assert_awaited_once()

    async def test_broadcast_no_clients_does_not_raise(self) -> None:
        mgr = WebSocketManager()
        span = _make_span()
        tracer = _make_tracer(span)
        evento = build_evento(TipoEventoWS.GRAFO_INICIADO, "feat-x")
        with patch("grafo_2.observabilidad.trazas.get_tracer", return_value=tracer):
            await mgr.broadcast("feat-x", evento)

    async def test_broadcast_removes_disconnected_client(self) -> None:
        mgr = WebSocketManager()
        ws = _make_ws()
        ws.send_text = AsyncMock(side_effect=RuntimeError("disconnected"))
        span = _make_span()
        tracer = _make_tracer(span)

        with patch(_METRIC_PATCH) as mock_metric, \
             patch("grafo_2.observabilidad.trazas.get_tracer", return_value=tracer):
            mock_metric.labels.return_value = MagicMock()
            await mgr.connect("feat-x", ws)
            evento = build_evento(TipoEventoWS.GRAFO_ERROR, "feat-x")
            await mgr.broadcast("feat-x", evento)

        # Dead socket should have been removed
        assert ws not in mgr._connections.get("feat-x", [])


class TestWebSocketManagerPushInterruptActivo:
    async def test_pushes_interrupt_hitl_event(self) -> None:
        mgr = WebSocketManager()
        ws = _make_ws()
        interrupt = {"id": "int-1", "tipo": "GI_REVISION", "estado": "ESPERANDO_RESPUESTA", "payload": {}}
        await mgr.push_interrupt_activo("feat-x", ws, interrupt)
        ws.send_text.assert_awaited_once()
        text = ws.send_text.call_args[0][0]
        assert "INTERRUPT_HITL" in text
        assert "int-1" in text

    async def test_push_silences_send_error(self) -> None:
        mgr = WebSocketManager()
        ws = _make_ws()
        ws.send_text = AsyncMock(side_effect=RuntimeError("broken"))
        interrupt = {"id": "int-1", "tipo": "TANDA_PREGUNTAS", "estado": "ESPERANDO_RESPUESTA", "payload": {}}
        # Should not raise
        await mgr.push_interrupt_activo("feat-x", ws, interrupt)


class TestWebSocketManagerCloseFeature:
    async def test_closes_all_connections(self) -> None:
        mgr = WebSocketManager()
        ws1, ws2 = _make_ws(), _make_ws()
        with patch(_METRIC_PATCH) as mock_metric:
            mock_metric.labels.return_value = MagicMock()
            await mgr.connect("feat-x", ws1)
            await mgr.connect("feat-x", ws2)
        await mgr.close_feature_connections("feat-x")
        ws1.close.assert_awaited_once_with(code=1000)
        ws2.close.assert_awaited_once_with(code=1000)
        assert "feat-x" not in mgr._connections

    async def test_get_connection_count_returns_zero_for_unknown(self) -> None:
        mgr = WebSocketManager()
        assert mgr.get_connection_count("unknown-feature") == 0
