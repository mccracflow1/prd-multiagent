"""Unit tests for grafo_4.nodos.leer_contexto."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _estado():
    return {
        "prd_id": "prd-1",
        "feature_id": "feat-1",
        "proyecto_id": "proj-1",
        "hu_ids_seleccionadas": ["hu-1"],
    }


class TestLeerContexto:
    @pytest.mark.asyncio
    async def test_happy_path_returns_context(self):
        from grafo_4.nodos.leer_contexto import leer_contexto
        with (
            patch("grafo_4.nodos.leer_contexto.ws_manager") as mock_ws,
            patch("grafo_4.nodos.leer_contexto.prd_crear", new_callable=AsyncMock, return_value={"id": "prd-1"}),
            patch("grafo_4.nodos.leer_contexto.leer_hus_por_ids", new_callable=AsyncMock, return_value=[{"id": "hu-1"}]),
            patch("grafo_4.nodos.leer_contexto.leer_hus_por_feature", new_callable=AsyncMock, return_value=[]),
            patch("grafo_4.nodos.leer_contexto.leer_gi_borrador", new_callable=AsyncMock, return_value=None),
            patch("grafo_4.nodos.leer_contexto.leer_gi_final", new_callable=AsyncMock, return_value=None),
            patch("grafo_4.nodos.leer_contexto.leer_plan", new_callable=AsyncMock, return_value=None),
            patch("grafo_4.nodos.leer_contexto.leer_adrs", new_callable=AsyncMock, return_value=[]),
            patch("grafo_4.nodos.leer_contexto.prd_leer_por_feature", new_callable=AsyncMock, return_value=[]),
        ):
            mock_ws.broadcast = AsyncMock()
            result = await leer_contexto(_estado())

        assert result["fase_actual"] == "GENERANDO"
        assert result["hus_seleccionadas"] == [{"id": "hu-1"}]

    @pytest.mark.asyncio
    async def test_prd_crear_failure_continues(self):
        """prd_crear failing should not stop execution."""
        from grafo_4.nodos.leer_contexto import leer_contexto
        with (
            patch("grafo_4.nodos.leer_contexto.ws_manager") as mock_ws,
            patch("grafo_4.nodos.leer_contexto.prd_crear", new_callable=AsyncMock, side_effect=RuntimeError("mcp down")),
            patch("grafo_4.nodos.leer_contexto.leer_hus_por_ids", new_callable=AsyncMock, return_value=[]),
            patch("grafo_4.nodos.leer_contexto.leer_hus_por_feature", new_callable=AsyncMock, return_value=[]),
            patch("grafo_4.nodos.leer_contexto.leer_gi_borrador", new_callable=AsyncMock, return_value=None),
            patch("grafo_4.nodos.leer_contexto.leer_gi_final", new_callable=AsyncMock, return_value=None),
            patch("grafo_4.nodos.leer_contexto.leer_plan", new_callable=AsyncMock, return_value=None),
            patch("grafo_4.nodos.leer_contexto.leer_adrs", new_callable=AsyncMock, return_value=[]),
            patch("grafo_4.nodos.leer_contexto.prd_leer_por_feature", new_callable=AsyncMock, return_value=[]),
        ):
            mock_ws.broadcast = AsyncMock()
            result = await leer_contexto(_estado())

        assert result["fase_actual"] == "GENERANDO"
