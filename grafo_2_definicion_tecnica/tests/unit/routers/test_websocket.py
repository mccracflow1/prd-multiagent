"""Tests for grafo_2.routers.websocket."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import WebSocketDisconnect

import grafo_2.routers.websocket as _mod


def _make_ws(messages=None, disconnect_after=0) -> AsyncMock:
    """Build a mock WebSocket that raises WebSocketDisconnect after a number of receives."""
    ws = AsyncMock()
    ws.accept = AsyncMock()
    ws.send_text = AsyncMock()
    call_count = [0]

    async def _receive():
        call_count[0] += 1
        if call_count[0] > disconnect_after:
            raise WebSocketDisconnect(code=1000)
        return (messages or ["ping"])[call_count[0] - 1]

    ws.receive_text = _receive
    return ws


class TestWebsocketEndpoint:
    async def test_accepts_connection_and_disconnects_cleanly(self) -> None:
        ws = _make_ws(disconnect_after=0)
        mock_ws_manager = AsyncMock()

        with patch.object(_mod, "leer_interrupt_activo", AsyncMock(return_value=None)), \
             patch.object(_mod, "ws_manager", mock_ws_manager):
            await _mod.websocket_endpoint(ws, "feat-x")

        ws.accept.assert_awaited_once()
        mock_ws_manager.connect.assert_awaited_once()
        mock_ws_manager.disconnect.assert_awaited_once()

    async def test_passes_interrupt_activo_to_connect(self) -> None:
        ws = _make_ws(disconnect_after=0)
        interrupt = {"id": "i1", "tipo": "GI_REVISION"}
        mock_ws_manager = AsyncMock()

        with patch.object(_mod, "leer_interrupt_activo", AsyncMock(return_value=interrupt)), \
             patch.object(_mod, "ws_manager", mock_ws_manager):
            await _mod.websocket_endpoint(ws, "feat-x")

        _, call_kwargs = mock_ws_manager.connect.call_args
        # interrupt_activo can be positional or kwarg
        args = mock_ws_manager.connect.call_args[0]
        assert interrupt in args or mock_ws_manager.connect.call_args[1].get("interrupt_activo") == interrupt

    async def test_responds_pong_to_ping(self) -> None:
        ws = _make_ws(messages=["ping"], disconnect_after=1)
        mock_ws_manager = AsyncMock()

        with patch.object(_mod, "leer_interrupt_activo", AsyncMock(return_value=None)), \
             patch.object(_mod, "ws_manager", mock_ws_manager):
            await _mod.websocket_endpoint(ws, "feat-x")

        ws.send_text.assert_awaited_once_with("pong")

    async def test_interrupt_activo_error_does_not_block_connect(self) -> None:
        ws = _make_ws(disconnect_after=0)
        mock_ws_manager = AsyncMock()

        with patch.object(_mod, "leer_interrupt_activo", AsyncMock(side_effect=RuntimeError("mcp down"))), \
             patch.object(_mod, "ws_manager", mock_ws_manager):
            # Should not raise
            await _mod.websocket_endpoint(ws, "feat-x")

        mock_ws_manager.connect.assert_awaited_once()

    async def test_disconnect_called_on_unexpected_receive_error(self) -> None:
        """An unexpected error during receive_text still calls disconnect in finally."""
        ws = _make_ws(disconnect_after=0)
        ws.receive_text = AsyncMock(side_effect=RuntimeError("receive broken"))
        mock_ws_manager = AsyncMock()

        with patch.object(_mod, "leer_interrupt_activo", AsyncMock(return_value=None)), \
             patch.object(_mod, "ws_manager", mock_ws_manager):
            # The except block catches unexpected errors and logs them; finally disconnects
            await _mod.websocket_endpoint(ws, "feat-x")

        mock_ws_manager.disconnect.assert_awaited_once()
