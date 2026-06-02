"""Unit tests for grafo_4.nodos.finalizar_prd."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest


class TestFinalizarPrd:
    @pytest.mark.asyncio
    async def test_happy_path(self):
        from grafo_4.nodos.finalizar_prd import finalizar_prd
        estado = {
            "prd_id": "prd-1",
            "feature_id": "feat-1",
            "hu_ids_seleccionadas": ["hu-1"],
            "prd_markdown": "# PRD",
            "mapa_conflictos": {"detectados": [], "resueltos": []},
        }
        with (
            patch("grafo_4.nodos.finalizar_prd.marcar_hus_con_prd", new_callable=AsyncMock),
            patch("grafo_4.nodos.finalizar_prd.prd_actualizar", new_callable=AsyncMock, return_value={}),
            patch("grafo_4.servicios.cliente_interno.notificar_prd_aprobado", new_callable=AsyncMock),
            patch("grafo_4.nodos.finalizar_prd.ws_manager") as mock_ws,
            patch("grafo_4.nodos.finalizar_prd.grafo_duracion_segundos") as mock_metric,
        ):
            mock_ws.broadcast = AsyncMock()
            mock_ws.close_prd_connections = AsyncMock()
            mock_metric.labels.return_value.observe = MagicMock()
            result = await finalizar_prd(estado)

        assert result["fase_actual"] == "COMPLETADO"
        mock_ws.close_prd_connections.assert_awaited_once_with("prd-1", code=1000)

    @pytest.mark.asyncio
    async def test_failures_do_not_raise(self):
        from grafo_4.nodos.finalizar_prd import finalizar_prd
        estado = {
            "prd_id": "prd-1",
            "feature_id": "feat-1",
            "hu_ids_seleccionadas": [],
            "prd_markdown": None,
            "mapa_conflictos": {"detectados": [], "resueltos": []},
        }
        with (
            patch("grafo_4.nodos.finalizar_prd.marcar_hus_con_prd", new_callable=AsyncMock, side_effect=RuntimeError("fail")),
            patch("grafo_4.nodos.finalizar_prd.prd_actualizar", new_callable=AsyncMock, side_effect=RuntimeError("fail")),
            patch("grafo_4.servicios.cliente_interno.notificar_prd_aprobado", new_callable=AsyncMock, side_effect=RuntimeError("fail")),
            patch("grafo_4.nodos.finalizar_prd.ws_manager") as mock_ws,
            patch("grafo_4.nodos.finalizar_prd.grafo_duracion_segundos") as mock_metric,
        ):
            mock_ws.broadcast = AsyncMock()
            mock_ws.close_prd_connections = AsyncMock()
            mock_metric.labels.return_value.observe = MagicMock()
            result = await finalizar_prd(estado)

        assert result["fase_actual"] == "COMPLETADO"


from unittest.mock import MagicMock
