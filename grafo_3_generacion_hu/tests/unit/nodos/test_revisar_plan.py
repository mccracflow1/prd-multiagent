"""Unit tests for grafo_3.nodos.revisar_plan."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _estado(**kwargs) -> dict:
    base = {
        "feature_id": "feat-1",
        "interrupt_id_plan": "int-1",
        "plan_id": "plan-1",
    }
    base.update(kwargs)
    return base


class TestRevisarPlan:
    @pytest.mark.asyncio
    async def test_aprobar_plan_returns_po_aprobo_true(self):
        respuesta = {"tipo": "APROBAR_PLAN", "payload": {}}
        with (
            patch("grafo_3.nodos.revisar_plan.ws_manager") as mock_ws,
            patch("grafo_3.nodos.revisar_plan.interrupt", return_value=respuesta),
            patch("grafo_3.nodos.revisar_plan.marcar_procesado", new_callable=AsyncMock, return_value=True),
            patch("grafo_3.nodos.revisar_plan.aprobar_plan", new_callable=AsyncMock, return_value={}),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.revisar_plan import revisar_plan
            result = await revisar_plan(_estado())

        assert result["po_aprobo_plan"] is True
        assert result["po_rechazo_plan"] is False
        assert result["interrupt_id_plan"] is None

    @pytest.mark.asyncio
    async def test_rechazar_plan_returns_po_rechazo_true(self):
        respuesta = {"tipo": "RECHAZAR_PLAN", "payload": {"feedback": "falta seguridad"}}
        with (
            patch("grafo_3.nodos.revisar_plan.ws_manager") as mock_ws,
            patch("grafo_3.nodos.revisar_plan.interrupt", return_value=respuesta),
            patch("grafo_3.nodos.revisar_plan.marcar_procesado", new_callable=AsyncMock, return_value=True),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.revisar_plan import revisar_plan
            result = await revisar_plan(_estado())

        assert result["po_rechazo_plan"] is True
        assert result["ajustes_plan_po"] == "falta seguridad"

    @pytest.mark.asyncio
    async def test_unknown_tipo_defaults_to_aprobado(self):
        respuesta = {"tipo": "DESCONOCIDO", "payload": {}}
        with (
            patch("grafo_3.nodos.revisar_plan.ws_manager") as mock_ws,
            patch("grafo_3.nodos.revisar_plan.interrupt", return_value=respuesta),
            patch("grafo_3.nodos.revisar_plan.marcar_procesado", new_callable=AsyncMock, return_value=True),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.revisar_plan import revisar_plan
            result = await revisar_plan(_estado())

        assert result["po_aprobo_plan"] is True

    @pytest.mark.asyncio
    async def test_broadcasts_duplicado_when_not_marcado(self):
        respuesta = {"tipo": "APROBAR_PLAN", "payload": {}}
        with (
            patch("grafo_3.nodos.revisar_plan.ws_manager") as mock_ws,
            patch("grafo_3.nodos.revisar_plan.interrupt", return_value=respuesta),
            patch("grafo_3.nodos.revisar_plan.marcar_procesado", new_callable=AsyncMock, return_value=False),
            patch("grafo_3.nodos.revisar_plan.aprobar_plan", new_callable=AsyncMock, return_value={}),
        ):
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.revisar_plan import revisar_plan
            await revisar_plan(_estado())

        # Should have called broadcast (at least the duplicado warning)
        assert mock_ws.broadcast.called


class TestRoutingRevisarPlan:
    def test_routes_to_generar_plan_when_rechazado(self):
        from grafo_3.nodos.revisar_plan import routing_revisar_plan
        estado = {"po_rechazo_plan": True}
        assert routing_revisar_plan(estado) == "generar_plan_hu"

    def test_routes_to_ejecutar_workers_when_aprobado(self):
        from grafo_3.nodos.revisar_plan import routing_revisar_plan
        estado = {"po_rechazo_plan": False}
        assert routing_revisar_plan(estado) == "ejecutar_workers_paralelo"
