"""Unit tests for grafo_3.nodos.persistir_hus."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _estado(**kwargs) -> dict:
    base = {
        "feature_id": "feat-1",
        "plan_id": "plan-1",
        "ronda_actual": 2,
        "hus_generadas": [{"id": "hu-1"}, {"id": "hu-2"}],
    }
    base.update(kwargs)
    return base


class TestPersistirHus:
    @pytest.mark.asyncio
    async def test_refreshes_hus_from_mcp(self):
        hus_mcp = [{"id": "hu-1"}, {"id": "hu-2"}, {"id": "hu-3"}]
        with (
            patch("grafo_3.nodos.persistir_hus.ws_manager") as mock_ws,
            patch("grafo_3.nodos.persistir_hus.leer_hus", new_callable=AsyncMock, return_value=hus_mcp),
            patch("grafo_3.nodos.persistir_hus.crear_interrupt", new_callable=AsyncMock, return_value="int-2"),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.persistir_hus import persistir_hus
            result = await persistir_hus(_estado())

        assert len(result["hus_generadas"]) == 3
        assert result["interrupt_id_hus"] == "int-2"

    @pytest.mark.asyncio
    async def test_uses_estado_hus_when_mcp_empty(self):
        with (
            patch("grafo_3.nodos.persistir_hus.ws_manager") as mock_ws,
            patch("grafo_3.nodos.persistir_hus.leer_hus", new_callable=AsyncMock, return_value=[]),
            patch("grafo_3.nodos.persistir_hus.crear_interrupt", new_callable=AsyncMock, return_value="int-2"),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.persistir_hus import persistir_hus
            result = await persistir_hus(_estado())

        # Falls back to estado hus_generadas (2 items)
        assert len(result["hus_generadas"]) == 2

    @pytest.mark.asyncio
    async def test_skips_mcp_refresh_when_no_plan_id(self):
        with (
            patch("grafo_3.nodos.persistir_hus.ws_manager") as mock_ws,
            patch("grafo_3.nodos.persistir_hus.leer_hus", new_callable=AsyncMock) as mock_leer,
            patch("grafo_3.nodos.persistir_hus.crear_interrupt", new_callable=AsyncMock, return_value="int-2"),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.persistir_hus import persistir_hus
            await persistir_hus(_estado(plan_id=""))

        mock_leer.assert_not_called()

    @pytest.mark.asyncio
    async def test_sets_fase_actual_revision_hu(self):
        with (
            patch("grafo_3.nodos.persistir_hus.ws_manager") as mock_ws,
            patch("grafo_3.nodos.persistir_hus.leer_hus", new_callable=AsyncMock, return_value=[]),
            patch("grafo_3.nodos.persistir_hus.crear_interrupt", new_callable=AsyncMock, return_value="int-2"),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.persistir_hus import persistir_hus
            result = await persistir_hus(_estado())

        assert result["fase_actual"] == "REVISION_HU"
