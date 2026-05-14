"""Unit tests for grafo_1.routers.websocket."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from fastapi.websockets import WebSocketDisconnect

from grafo_1.app import app

FEATURE_ID = "feat-ws"


class TestWebsocketRouter:
    def test_ws_connect_and_disconnect(self):
        """WebSocket accepts connection, enters loop, and disconnects cleanly."""

        with (
            patch("grafo_1.routers.websocket.leer_interrupt_activo", new_callable=AsyncMock, return_value=None),
            patch("grafo_1.routers.websocket.ws_manager") as mock_ws_mgr,
        ):
            mock_ws_mgr.connect = AsyncMock()
            mock_ws_mgr.disconnect = AsyncMock()

            client = TestClient(app)
            with client.websocket_connect(f"/ws/features/{FEATURE_ID}") as ws:
                ws.close()

        mock_ws_mgr.connect.assert_awaited_once()
        mock_ws_mgr.disconnect.assert_awaited_once()

    def test_ws_connect_with_interrupt_activo(self):
        """When interrupt is active, it is passed to ws_manager.connect."""
        interrupt = {"id": "int-1", "estado": "ESPERANDO_RESPUESTA"}

        with (
            patch("grafo_1.routers.websocket.leer_interrupt_activo", new_callable=AsyncMock, return_value=interrupt),
            patch("grafo_1.routers.websocket.ws_manager") as mock_ws_mgr,
        ):
            mock_ws_mgr.connect = AsyncMock()
            mock_ws_mgr.disconnect = AsyncMock()

            client = TestClient(app)
            with client.websocket_connect(f"/ws/features/{FEATURE_ID}") as ws:
                ws.close()

        call_kwargs = mock_ws_mgr.connect.call_args
        # Third positional arg (or keyword) should be the interrupt
        assert interrupt in call_kwargs[0] or call_kwargs[1].get("interrupt_activo") == interrupt

    def test_ws_connect_handles_leer_interrupt_exception_gracefully(self):
        """If leer_interrupt_activo raises, the WS still connects (interrupt_activo = None)."""

        with (
            patch(
                "grafo_1.routers.websocket.leer_interrupt_activo",
                new_callable=AsyncMock,
                side_effect=RuntimeError("MCP down"),
            ),
            patch("grafo_1.routers.websocket.ws_manager") as mock_ws_mgr,
        ):
            mock_ws_mgr.connect = AsyncMock()
            mock_ws_mgr.disconnect = AsyncMock()

            client = TestClient(app)
            with client.websocket_connect(f"/ws/features/{FEATURE_ID}") as ws:
                ws.close()

        # connect called with interrupt_activo=None
        mock_ws_mgr.connect.assert_awaited_once()
        args = mock_ws_mgr.connect.call_args[0]
        assert args[2] is None
