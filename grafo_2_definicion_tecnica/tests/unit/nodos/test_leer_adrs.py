"""Tests for grafo_2.nodos.leer_adrs."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import grafo_2.nodos.leer_adrs as _mod


def _estado(feature_id="feat-1", proyecto_id="proj-1"):
    return {"feature_id": feature_id, "proyecto_id": proyecto_id}


class TestLeerAdrs:
    async def test_returns_adrs_list(self) -> None:
        adrs = [{"id": "adr-1"}]
        mock_ws = AsyncMock()
        with patch.object(_mod, "mcp_leer_adrs", AsyncMock(return_value=adrs)), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.leer_adrs(_estado())
        assert result["adrs_contexto"] == adrs

    async def test_broadcasts_analizando(self) -> None:
        mock_ws = AsyncMock()
        with patch.object(_mod, "mcp_leer_adrs", AsyncMock(return_value=[])), \
             patch.object(_mod, "ws_manager", mock_ws):
            await _mod.leer_adrs(_estado())
        mock_ws.broadcast.assert_awaited_once()

    async def test_empty_adrs_returns_empty_list(self) -> None:
        mock_ws = AsyncMock()
        with patch.object(_mod, "mcp_leer_adrs", AsyncMock(return_value=[])), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.leer_adrs(_estado())
        assert result["adrs_contexto"] == []
