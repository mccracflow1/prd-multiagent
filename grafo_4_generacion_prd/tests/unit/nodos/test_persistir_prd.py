"""Unit tests for grafo_4.nodos.persistir_prd."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest


class TestPersistirPrd:
    @pytest.mark.asyncio
    async def test_creates_interrupt_and_broadcasts(self):
        from grafo_4.nodos.persistir_prd import persistir_prd
        estado = {
            "prd_id": "prd-1",
            "feature_id": "feat-1",
            "prd_markdown": "# PRD",
            "mapa_conflictos": {"detectados": [], "resueltos": []},
        }
        with (
            patch("grafo_4.nodos.persistir_prd.prd_actualizar", new_callable=AsyncMock, return_value={}),
            patch("grafo_4.nodos.persistir_prd.crear_interrupt", new_callable=AsyncMock, return_value="int-99"),
            patch("grafo_4.nodos.persistir_prd.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            result = await persistir_prd(estado)

        assert result["interrupt_id_prd"] == "int-99"
        assert result["fase_actual"] == "REVISION_LT"
        mock_ws.broadcast.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_mcp_failure_continues_to_interrupt(self):
        from grafo_4.nodos.persistir_prd import persistir_prd
        estado = {
            "prd_id": "prd-1",
            "feature_id": "feat-1",
            "prd_markdown": None,
            "mapa_conflictos": {"detectados": [], "resueltos": []},
        }
        with (
            patch("grafo_4.nodos.persistir_prd.prd_actualizar", new_callable=AsyncMock, side_effect=RuntimeError("mcp")),
            patch("grafo_4.nodos.persistir_prd.crear_interrupt", new_callable=AsyncMock, return_value="int-88"),
            patch("grafo_4.nodos.persistir_prd.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            result = await persistir_prd(estado)

        assert result["interrupt_id_prd"] == "int-88"
