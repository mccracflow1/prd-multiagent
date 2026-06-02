"""Unit tests for grafo_3.routers.websocket."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# websocket_endpoint
# ---------------------------------------------------------------------------

class TestWebsocketEndpoint:
    @pytest.mark.asyncio
    async def test_accept_connect_disconnect_normal(self):
        """Happy path: connect → ping/pong → WebSocketDisconnect → disconnect."""
        from fastapi import WebSocketDisconnect
        from grafo_3.routers.websocket import websocket_endpoint

        mock_ws = MagicMock()
        mock_ws.accept = AsyncMock()
        mock_ws.send_text = AsyncMock()
        # First call returns "ping", second raises WebSocketDisconnect
        mock_ws.receive_text = AsyncMock(side_effect=["ping", WebSocketDisconnect()])

        with (
            patch("grafo_3.routers.websocket.leer_interrupt_activo", new_callable=AsyncMock, return_value=None),
            patch("grafo_3.routers.websocket.ws_manager") as mock_mgr,
        ):
            mock_mgr.connect = AsyncMock()
            mock_mgr.disconnect = AsyncMock()

            await websocket_endpoint(mock_ws, "feat-1")

        mock_ws.accept.assert_awaited_once()
        mock_mgr.connect.assert_awaited_once_with("feat-1", mock_ws, None)
        mock_mgr.disconnect.assert_awaited_once_with("feat-1", mock_ws)
        mock_ws.send_text.assert_awaited_once_with("pong")

    @pytest.mark.asyncio
    async def test_interrupt_activo_error_is_swallowed(self):
        """leer_interrupt_activo raising should not abort the connection."""
        from fastapi import WebSocketDisconnect
        from grafo_3.routers.websocket import websocket_endpoint

        mock_ws = MagicMock()
        mock_ws.accept = AsyncMock()
        mock_ws.send_text = AsyncMock()
        mock_ws.receive_text = AsyncMock(side_effect=WebSocketDisconnect())

        with (
            patch(
                "grafo_3.routers.websocket.leer_interrupt_activo",
                new_callable=AsyncMock,
                side_effect=RuntimeError("mcp down"),
            ),
            patch("grafo_3.routers.websocket.ws_manager") as mock_mgr,
        ):
            mock_mgr.connect = AsyncMock()
            mock_mgr.disconnect = AsyncMock()

            await websocket_endpoint(mock_ws, "feat-2")

        # Should still connect even after leer_interrupt_activo raised
        mock_mgr.connect.assert_awaited_once_with("feat-2", mock_ws, None)
        mock_mgr.disconnect.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_unexpected_exception_in_receive_calls_disconnect(self):
        """An unexpected exception in receive_text still triggers disconnect."""
        from grafo_3.routers.websocket import websocket_endpoint

        mock_ws = MagicMock()
        mock_ws.accept = AsyncMock()
        mock_ws.send_text = AsyncMock()
        mock_ws.receive_text = AsyncMock(side_effect=OSError("connection reset"))

        with (
            patch("grafo_3.routers.websocket.leer_interrupt_activo", new_callable=AsyncMock, return_value=None),
            patch("grafo_3.routers.websocket.ws_manager") as mock_mgr,
        ):
            mock_mgr.connect = AsyncMock()
            mock_mgr.disconnect = AsyncMock()

            await websocket_endpoint(mock_ws, "feat-3")

        mock_mgr.disconnect.assert_awaited_once_with("feat-3", mock_ws)

    @pytest.mark.asyncio
    async def test_interrupt_activo_passed_to_connect(self):
        """If leer_interrupt_activo returns data, it's forwarded to ws_manager.connect."""
        from fastapi import WebSocketDisconnect
        from grafo_3.routers.websocket import websocket_endpoint

        interrupt_data = {"tipo": "PLAN_REVISION", "id": "int-42"}
        mock_ws = MagicMock()
        mock_ws.accept = AsyncMock()
        mock_ws.send_text = AsyncMock()
        mock_ws.receive_text = AsyncMock(side_effect=WebSocketDisconnect())

        with (
            patch(
                "grafo_3.routers.websocket.leer_interrupt_activo",
                new_callable=AsyncMock,
                return_value=interrupt_data,
            ),
            patch("grafo_3.routers.websocket.ws_manager") as mock_mgr,
        ):
            mock_mgr.connect = AsyncMock()
            mock_mgr.disconnect = AsyncMock()

            await websocket_endpoint(mock_ws, "feat-4")

        mock_mgr.connect.assert_awaited_once_with("feat-4", mock_ws, interrupt_data)
