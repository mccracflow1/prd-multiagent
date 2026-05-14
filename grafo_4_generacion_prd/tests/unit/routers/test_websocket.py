"""Unit tests for grafo_4.routers.websocket."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


class TestWebsocketEndpoint:
    @pytest.mark.asyncio
    async def test_connect_ping_pong_disconnect(self):
        from fastapi import WebSocketDisconnect
        from grafo_4.routers.websocket import websocket_endpoint

        mock_ws = MagicMock()
        mock_ws.accept = AsyncMock()
        mock_ws.send_text = AsyncMock()
        mock_ws.receive_text = AsyncMock(side_effect=["ping", WebSocketDisconnect()])

        with (
            patch("grafo_4.routers.websocket.leer_interrupt_activo", new_callable=AsyncMock, return_value=None),
            patch("grafo_4.routers.websocket.ws_manager") as mock_mgr,
        ):
            mock_mgr.connect = AsyncMock()
            mock_mgr.disconnect = AsyncMock()
            await websocket_endpoint(mock_ws, "prd-1")

        mock_ws.accept.assert_awaited_once()
        mock_mgr.disconnect.assert_awaited_once()
        mock_ws.send_text.assert_awaited_once_with("pong")

    @pytest.mark.asyncio
    async def test_interrupt_error_swallowed(self):
        from fastapi import WebSocketDisconnect
        from grafo_4.routers.websocket import websocket_endpoint

        mock_ws = MagicMock()
        mock_ws.accept = AsyncMock()
        mock_ws.send_text = AsyncMock()
        mock_ws.receive_text = AsyncMock(side_effect=WebSocketDisconnect())

        with (
            patch("grafo_4.routers.websocket.leer_interrupt_activo", new_callable=AsyncMock,
                  side_effect=RuntimeError("mcp down")),
            patch("grafo_4.routers.websocket.ws_manager") as mock_mgr,
        ):
            mock_mgr.connect = AsyncMock()
            mock_mgr.disconnect = AsyncMock()
            await websocket_endpoint(mock_ws, "prd-2")

        mock_mgr.connect.assert_awaited_once_with("prd-2", mock_ws, None)

    @pytest.mark.asyncio
    async def test_interrupt_activo_forwarded(self):
        from fastapi import WebSocketDisconnect
        from grafo_4.routers.websocket import websocket_endpoint

        interrupt_data = {"id": "int-1", "tipo": "PRD_REVISION"}
        mock_ws = MagicMock()
        mock_ws.accept = AsyncMock()
        mock_ws.send_text = AsyncMock()
        mock_ws.receive_text = AsyncMock(side_effect=WebSocketDisconnect())

        with (
            patch("grafo_4.routers.websocket.leer_interrupt_activo", new_callable=AsyncMock, return_value=interrupt_data),
            patch("grafo_4.routers.websocket.ws_manager") as mock_mgr,
        ):
            mock_mgr.connect = AsyncMock()
            mock_mgr.disconnect = AsyncMock()
            await websocket_endpoint(mock_ws, "prd-3")

        mock_mgr.connect.assert_awaited_once_with("prd-3", mock_ws, interrupt_data)
