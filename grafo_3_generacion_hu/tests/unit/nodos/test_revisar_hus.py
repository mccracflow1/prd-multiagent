"""Unit tests for grafo_3.nodos.revisar_hus."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _estado(**kwargs) -> dict:
    base = {
        "feature_id": "feat-1",
        "interrupt_id_hus": "int-1",
    }
    base.update(kwargs)
    return base


class TestRevisarHus:
    @pytest.mark.asyncio
    async def test_aprobar_hus_returns_po_aprobo_true(self):
        respuesta = {"tipo": "APROBAR_HUS", "payload": {}}
        with (
            patch("grafo_3.nodos.revisar_hus.ws_manager") as mock_ws,
            patch("grafo_3.nodos.revisar_hus.interrupt", return_value=respuesta),
            patch("grafo_3.nodos.revisar_hus.marcar_procesado", new_callable=AsyncMock, return_value=True),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.revisar_hus import revisar_hus
            result = await revisar_hus(_estado())

        assert result["po_aprobo_hus"] is True
        assert result["po_solicito_iteracion"] is False
        assert result["hus_en_iteracion"] == []

    @pytest.mark.asyncio
    async def test_solicitar_iteracion_marks_hus_and_returns(self):
        respuesta = {
            "tipo": "SOLICITAR_ITERACION",
            "payload": {
                "hu_ids": ["hu-1", "hu-2"],
                "comentarios": {"hu-1": "Falta criterio"},
            },
        }
        with (
            patch("grafo_3.nodos.revisar_hus.ws_manager") as mock_ws,
            patch("grafo_3.nodos.revisar_hus.interrupt", return_value=respuesta),
            patch("grafo_3.nodos.revisar_hus.marcar_procesado", new_callable=AsyncMock, return_value=True),
            patch("grafo_3.nodos.revisar_hus.actualizar_hu", new_callable=AsyncMock, return_value={}),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.revisar_hus import revisar_hus
            result = await revisar_hus(_estado())

        assert result["po_solicito_iteracion"] is True
        assert "hu-1" in result["hus_en_iteracion"]
        assert result["comentarios_po"]["hu-1"] == "Falta criterio"

    @pytest.mark.asyncio
    async def test_unknown_tipo_defaults_to_aprobado(self):
        respuesta = {"tipo": "RARO", "payload": {}}
        with (
            patch("grafo_3.nodos.revisar_hus.ws_manager") as mock_ws,
            patch("grafo_3.nodos.revisar_hus.interrupt", return_value=respuesta),
            patch("grafo_3.nodos.revisar_hus.marcar_procesado", new_callable=AsyncMock, return_value=True),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.revisar_hus import revisar_hus
            result = await revisar_hus(_estado())

        assert result["po_aprobo_hus"] is True

    @pytest.mark.asyncio
    async def test_broadcasts_duplicado_when_not_marcado(self):
        respuesta = {"tipo": "APROBAR_HUS", "payload": {}}
        with (
            patch("grafo_3.nodos.revisar_hus.ws_manager") as mock_ws,
            patch("grafo_3.nodos.revisar_hus.interrupt", return_value=respuesta),
            patch("grafo_3.nodos.revisar_hus.marcar_procesado", new_callable=AsyncMock, return_value=False),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.revisar_hus import revisar_hus
            await revisar_hus(_estado())

        assert mock_ws.broadcast.called

    @pytest.mark.asyncio
    async def test_actualizar_hu_error_does_not_propagate(self):
        respuesta = {
            "tipo": "SOLICITAR_ITERACION",
            "payload": {"hu_ids": ["hu-bad"], "comentarios": {}},
        }
        with (
            patch("grafo_3.nodos.revisar_hus.ws_manager") as mock_ws,
            patch("grafo_3.nodos.revisar_hus.interrupt", return_value=respuesta),
            patch("grafo_3.nodos.revisar_hus.marcar_procesado", new_callable=AsyncMock, return_value=True),
            patch("grafo_3.nodos.revisar_hus.actualizar_hu", new_callable=AsyncMock, side_effect=RuntimeError("mcp err")),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.revisar_hus import revisar_hus
            result = await revisar_hus(_estado())  # must not raise

        assert result["po_solicito_iteracion"] is True


class TestRoutingRevisarHus:
    def test_routes_to_workers_when_iteracion(self):
        from grafo_3.nodos.revisar_hus import routing_revisar_hus
        assert routing_revisar_hus({"po_solicito_iteracion": True}) == "ejecutar_workers_paralelo"

    def test_routes_to_señalizar_when_aprobado(self):
        from grafo_3.nodos.revisar_hus import routing_revisar_hus
        assert routing_revisar_hus({"po_solicito_iteracion": False}) == "señalizar_hu_aprobadas"
