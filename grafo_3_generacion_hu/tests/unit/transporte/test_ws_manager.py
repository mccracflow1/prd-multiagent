"""Unit tests for grafo_3.transporte.ws_manager."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import WebSocket


@pytest.fixture
def fresh_manager():
    from grafo_3.transporte.ws_manager import WebSocketManager
    return WebSocketManager()


@pytest.fixture
def mock_ws():
    ws = MagicMock(spec=WebSocket)
    ws.send_text = AsyncMock()
    ws.close = AsyncMock()
    return ws


def _patch_metric():
    """Patch the ws_conexiones_activas metric used inside ws_manager methods."""
    mock_metric = MagicMock()
    mock_metric.labels.return_value.inc = MagicMock()
    mock_metric.labels.return_value.dec = MagicMock()
    return patch("grafo_3.observabilidad.metricas.ws_conexiones_activas", mock_metric), mock_metric


def _patch_tracer():
    span = MagicMock()
    span.__enter__ = MagicMock(return_value=span)
    span.__exit__ = MagicMock(return_value=False)
    tracer = MagicMock()
    tracer.start_as_current_span.return_value = span
    return patch("grafo_3.transporte.ws_manager.WebSocketManager.broadcast", new_callable=AsyncMock)


class TestConnect:
    @pytest.mark.asyncio
    async def test_connect_adds_websocket(self, fresh_manager, mock_ws):
        with patch("grafo_3.observabilidad.metricas.ws_conexiones_activas") as m:
            m.labels.return_value.inc = MagicMock()
            await fresh_manager.connect("feat-1", mock_ws)

        assert mock_ws in fresh_manager._connections.get("feat-1", [])

    @pytest.mark.asyncio
    async def test_connect_pushes_interrupt_activo_when_present(self, fresh_manager, mock_ws):
        interrupt = {"id": "int-1", "tipo": "PLAN_REVISION", "estado": "ESPERANDO_RESPUESTA", "payload": {}}
        with patch("grafo_3.observabilidad.metricas.ws_conexiones_activas") as m:
            m.labels.return_value.inc = MagicMock()
            await fresh_manager.connect("feat-1", mock_ws, interrupt_activo=interrupt)

        mock_ws.send_text.assert_called_once()


class TestDisconnect:
    @pytest.mark.asyncio
    async def test_disconnect_removes_websocket(self, fresh_manager, mock_ws):
        fresh_manager._connections["feat-1"] = [mock_ws]
        with patch("grafo_3.observabilidad.metricas.ws_conexiones_activas") as m:
            m.labels.return_value.dec = MagicMock()
            await fresh_manager.disconnect("feat-1", mock_ws)

        assert mock_ws not in fresh_manager._connections.get("feat-1", [])

    @pytest.mark.asyncio
    async def test_disconnect_cleans_empty_feature(self, fresh_manager, mock_ws):
        fresh_manager._connections["feat-1"] = [mock_ws]
        with patch("grafo_3.observabilidad.metricas.ws_conexiones_activas") as m:
            m.labels.return_value.dec = MagicMock()
            await fresh_manager.disconnect("feat-1", mock_ws)

        assert "feat-1" not in fresh_manager._connections


class TestBroadcast:
    def _make_tracer_span(self):
        span = MagicMock()
        span.__enter__ = MagicMock(return_value=span)
        span.__exit__ = MagicMock(return_value=False)
        tracer = MagicMock()
        tracer.start_as_current_span.return_value = span
        return tracer

    @pytest.mark.asyncio
    async def test_broadcast_sends_to_all_clients(self, fresh_manager, mock_ws):
        ws2 = MagicMock(spec=WebSocket)
        ws2.send_text = AsyncMock()
        fresh_manager._connections["feat-1"] = [mock_ws, ws2]

        from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento
        evento = build_evento(TipoEventoWS.ANALIZANDO, "feat-1", {"msg": "hello"})

        with patch("grafo_3.observabilidad.trazas.get_tracer", return_value=self._make_tracer_span()):
            await fresh_manager.broadcast("feat-1", evento)

        mock_ws.send_text.assert_called_once()
        ws2.send_text.assert_called_once()

    @pytest.mark.asyncio
    async def test_broadcast_noop_when_no_clients(self, fresh_manager):
        from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento
        evento = build_evento(TipoEventoWS.ANALIZANDO, "feat-1", {})

        with patch("grafo_3.observabilidad.trazas.get_tracer", return_value=self._make_tracer_span()):
            # Must not raise
            await fresh_manager.broadcast("feat-no-one", evento)

    @pytest.mark.asyncio
    async def test_broadcast_removes_dead_socket(self, fresh_manager, mock_ws):
        mock_ws.send_text = AsyncMock(side_effect=RuntimeError("dead"))
        fresh_manager._connections["feat-1"] = [mock_ws]

        from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento
        evento = build_evento(TipoEventoWS.ANALIZANDO, "feat-1", {})

        with patch("grafo_3.observabilidad.trazas.get_tracer", return_value=self._make_tracer_span()):
            await fresh_manager.broadcast("feat-1", evento)

        # Dead socket should have been removed
        assert mock_ws not in fresh_manager._connections.get("feat-1", [])


class TestCloseFeatureConnections:
    @pytest.mark.asyncio
    async def test_close_feature_connections(self, fresh_manager, mock_ws):
        fresh_manager._connections["feat-1"] = [mock_ws]
        await fresh_manager.close_feature_connections("feat-1", code=1000)

        mock_ws.close.assert_called_once_with(code=1000)
        assert "feat-1" not in fresh_manager._connections


class TestGetConnectionCount:
    def test_returns_zero_when_no_connections(self, fresh_manager):
        assert fresh_manager.get_connection_count("feat-x") == 0

    def test_returns_count(self, fresh_manager, mock_ws):
        fresh_manager._connections["feat-1"] = [mock_ws, mock_ws]
        assert fresh_manager.get_connection_count("feat-1") == 2
