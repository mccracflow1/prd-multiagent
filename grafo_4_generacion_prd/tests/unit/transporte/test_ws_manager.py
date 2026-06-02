"""Unit tests for grafo_4.transporte.ws_manager."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


@pytest.fixture
def fresh_manager():
    from grafo_4.transporte.ws_manager import WebSocketManager
    return WebSocketManager()


class TestWebSocketManagerConnect:
    @pytest.mark.asyncio
    async def test_connect_registers_ws(self, fresh_manager):
        ws = MagicMock()
        ws.send_text = AsyncMock()
        with patch("grafo_4.observabilidad.metricas.ws_conexiones_activas") as mock_metric:
            mock_metric.labels.return_value.inc = MagicMock()
            await fresh_manager.connect("prd-1", ws)
        assert fresh_manager.get_connection_count("prd-1") == 1

    @pytest.mark.asyncio
    async def test_connect_pushes_interrupt_if_active(self, fresh_manager):
        ws = MagicMock()
        ws.send_text = AsyncMock()
        with patch("grafo_4.observabilidad.metricas.ws_conexiones_activas") as mock_metric:
            mock_metric.labels.return_value.inc = MagicMock()
            await fresh_manager.connect("prd-1", ws, interrupt_activo={"id": "int-1", "tipo": "PRD_REVISION"})
        ws.send_text.assert_awaited_once()


class TestWebSocketManagerDisconnect:
    @pytest.mark.asyncio
    async def test_disconnect_removes_ws(self, fresh_manager):
        ws = MagicMock()
        ws.send_text = AsyncMock()
        with patch("grafo_4.observabilidad.metricas.ws_conexiones_activas") as mock_metric:
            mock_metric.labels.return_value.inc = MagicMock()
            mock_metric.labels.return_value.dec = MagicMock()
            await fresh_manager.connect("prd-1", ws)
            await fresh_manager.disconnect("prd-1", ws)
        assert fresh_manager.get_connection_count("prd-1") == 0


class TestWebSocketManagerBroadcast:
    @pytest.mark.asyncio
    async def test_broadcast_sends_json(self, fresh_manager):
        ws = MagicMock()
        ws.send_text = AsyncMock()
        from grafo_4.transporte.evento_ws import TipoEventoWS, build_evento
        evento = build_evento(TipoEventoWS.GRAFO_INICIADO, "prd-1")
        with patch("grafo_4.observabilidad.metricas.ws_conexiones_activas") as mock_metric:
            mock_metric.labels.return_value.inc = MagicMock()
            await fresh_manager.connect("prd-1", ws)
        await fresh_manager.broadcast("prd-1", evento)
        ws.send_text.assert_awaited()

    @pytest.mark.asyncio
    async def test_broadcast_no_clients_skips(self, fresh_manager):
        from grafo_4.transporte.evento_ws import TipoEventoWS, build_evento
        evento = build_evento(TipoEventoWS.GRAFO_ERROR, "prd-x")
        # Should not raise even with no clients
        await fresh_manager.broadcast("prd-x", evento)

    @pytest.mark.asyncio
    async def test_broadcast_removes_dead_socket(self, fresh_manager):
        ws = MagicMock()
        ws.send_text = AsyncMock(side_effect=RuntimeError("dead"))
        from grafo_4.transporte.evento_ws import TipoEventoWS, build_evento
        evento = build_evento(TipoEventoWS.GRAFO_ERROR, "prd-1")
        with patch("grafo_4.observabilidad.metricas.ws_conexiones_activas") as mock_metric:
            mock_metric.labels.return_value.inc = MagicMock()
            await fresh_manager.connect("prd-1", ws)
        await fresh_manager.broadcast("prd-1", evento)
        assert fresh_manager.get_connection_count("prd-1") == 0


class TestClosePrdConnections:
    @pytest.mark.asyncio
    async def test_close_removes_all(self, fresh_manager):
        ws = MagicMock()
        ws.send_text = AsyncMock()
        ws.close = AsyncMock()
        with patch("grafo_4.observabilidad.metricas.ws_conexiones_activas") as mock_metric:
            mock_metric.labels.return_value.inc = MagicMock()
            await fresh_manager.connect("prd-1", ws)
        await fresh_manager.close_prd_connections("prd-1")
        assert fresh_manager.get_connection_count("prd-1") == 0
