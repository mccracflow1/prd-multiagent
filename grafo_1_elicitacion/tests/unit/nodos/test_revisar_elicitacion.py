"""Unit tests for grafo_1.nodos.revisar_elicitacion."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_1.nodos.revisar_elicitacion import revisar_elicitacion, routing_revisar_elicitacion


def _make_estado(**overrides):
    base = {
        "feature_id": "feat-rev",
        "interrupt_id_tanda": "int-rev-1",
    }
    base.update(overrides)
    return base


# ---------------------------------------------------------------------------
# routing_revisar_elicitacion
# ---------------------------------------------------------------------------

class TestRoutingRevisarElicitacion:
    def test_po_confirmo_cierre_goes_to_señalizar(self):
        estado = _make_estado(po_confirmo_cierre=True, po_solicito_ajustes=False)
        assert routing_revisar_elicitacion(estado) == "señalizar_completado"

    def test_po_solicito_ajustes_goes_to_consolidar(self):
        estado = _make_estado(po_confirmo_cierre=False, po_solicito_ajustes=True)
        assert routing_revisar_elicitacion(estado) == "consolidar_gi"

    def test_respuesta_tanda_goes_to_workers(self):
        estado = _make_estado(po_confirmo_cierre=False, po_solicito_ajustes=False)
        assert routing_revisar_elicitacion(estado) == "ejecutar_workers_paralelo"


# ---------------------------------------------------------------------------
# revisar_elicitacion — RESPUESTA_TANDA
# ---------------------------------------------------------------------------

class TestRevisarElicitacionRespuestaTanda:
    @pytest.mark.asyncio
    async def test_respuesta_tanda_returns_respuesta_po(self):
        estado = _make_estado()
        respuesta = {
            "tipo": "RESPUESTA_TANDA",
            "payload": {"respuesta": "3 intentos máximo", "tanda_id": "t-1"},
        }

        with (
            patch("grafo_1.nodos.revisar_elicitacion.interrupt", return_value=respuesta),
            patch("grafo_1.nodos.revisar_elicitacion.marcar_procesado", new_callable=AsyncMock, return_value=True),
            patch("grafo_1.nodos.revisar_elicitacion.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            result = await revisar_elicitacion(estado)

        assert result["respuesta_po"] == respuesta
        assert result["po_confirmo_cierre"] is False
        assert result["po_solicito_ajustes"] is False
        assert result["interrupt_id_tanda"] is None

    @pytest.mark.asyncio
    async def test_respuesta_tanda_broadcasts_respuesta_po_recibida(self):
        estado = _make_estado()
        respuesta = {"tipo": "RESPUESTA_TANDA", "payload": {"respuesta": "Ok"}}

        with (
            patch("grafo_1.nodos.revisar_elicitacion.interrupt", return_value=respuesta),
            patch("grafo_1.nodos.revisar_elicitacion.marcar_procesado", new_callable=AsyncMock, return_value=True),
            patch("grafo_1.nodos.revisar_elicitacion.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            await revisar_elicitacion(estado)

        mock_ws.broadcast.assert_awaited_once()


# ---------------------------------------------------------------------------
# revisar_elicitacion — CONFIRMAR_CIERRE
# ---------------------------------------------------------------------------

class TestRevisarElicitacionConfirmarCierre:
    @pytest.mark.asyncio
    async def test_confirmar_cierre_sets_po_confirmo_cierre(self):
        estado = _make_estado()
        respuesta = {"tipo": "CONFIRMAR_CIERRE", "payload": {}}

        with (
            patch("grafo_1.nodos.revisar_elicitacion.interrupt", return_value=respuesta),
            patch("grafo_1.nodos.revisar_elicitacion.marcar_procesado", new_callable=AsyncMock, return_value=True),
            patch("grafo_1.nodos.revisar_elicitacion.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            result = await revisar_elicitacion(estado)

        assert result["po_confirmo_cierre"] is True
        assert result["po_solicito_ajustes"] is False


# ---------------------------------------------------------------------------
# revisar_elicitacion — SOLICITAR_AJUSTES
# ---------------------------------------------------------------------------

class TestRevisarElicitacionSolicitarAjustes:
    @pytest.mark.asyncio
    async def test_solicitar_ajustes_sets_ajustes_po(self):
        estado = _make_estado()
        respuesta = {"tipo": "SOLICITAR_AJUSTES", "payload": {"ajustes": "Agregar más casos de uso"}}

        with (
            patch("grafo_1.nodos.revisar_elicitacion.interrupt", return_value=respuesta),
            patch("grafo_1.nodos.revisar_elicitacion.marcar_procesado", new_callable=AsyncMock, return_value=True),
            patch("grafo_1.nodos.revisar_elicitacion.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            result = await revisar_elicitacion(estado)

        assert result["po_solicito_ajustes"] is True
        assert result["ajustes_po"] == "Agregar más casos de uso"
        assert result["po_confirmo_cierre"] is False


# ---------------------------------------------------------------------------
# revisar_elicitacion — unknown tipo
# ---------------------------------------------------------------------------

class TestRevisarElicitacionTipoDesconocido:
    @pytest.mark.asyncio
    async def test_unknown_tipo_returns_minimal_state(self):
        estado = _make_estado()
        respuesta = {"tipo": "UNKNOWN", "payload": {}}

        with (
            patch("grafo_1.nodos.revisar_elicitacion.interrupt", return_value=respuesta),
            patch("grafo_1.nodos.revisar_elicitacion.marcar_procesado", new_callable=AsyncMock, return_value=True),
            patch("grafo_1.nodos.revisar_elicitacion.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            result = await revisar_elicitacion(estado)

        assert result["respuesta_po"] == respuesta
        assert result["interrupt_id_tanda"] is None


# ---------------------------------------------------------------------------
# revisar_elicitacion — already processed interrupt
# ---------------------------------------------------------------------------

class TestRevisarElicitacionInterruptYaProcesado:
    @pytest.mark.asyncio
    async def test_already_processed_logs_warning_but_continues(self):
        estado = _make_estado()
        respuesta = {"tipo": "RESPUESTA_TANDA", "payload": {"respuesta": "ok"}}

        with (
            patch("grafo_1.nodos.revisar_elicitacion.interrupt", return_value=respuesta),
            patch("grafo_1.nodos.revisar_elicitacion.marcar_procesado", new_callable=AsyncMock, return_value=False),
            patch("grafo_1.nodos.revisar_elicitacion.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            result = await revisar_elicitacion(estado)

        # Should still return valid state
        assert "respuesta_po" in result
