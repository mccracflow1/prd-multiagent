"""Tests for grafo_2.nodos.revisar_gi_final."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import grafo_2.nodos.revisar_gi_final as _mod


def _estado(
    feature_id="feat-1",
    interrupt_id_revision="int-rev-1",
    interrupt_id_tanda=None,
):
    return {
        "feature_id": feature_id,
        "interrupt_id_revision": interrupt_id_revision,
        "interrupt_id_tanda": interrupt_id_tanda,
    }


class TestRevisarGiFinal:
    async def test_confirmar_cierre_returns_lt_conforme(self) -> None:
        respuesta = {"tipo": "CONFIRMAR_CIERRE", "payload": {}}
        mock_ws = AsyncMock()
        with patch("grafo_2.nodos.revisar_gi_final.interrupt", return_value=respuesta), \
             patch.object(_mod, "marcar_procesado", AsyncMock(return_value=True)), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.revisar_gi_final(_estado())
        assert result["lt_conforme"] is True
        assert result["lt_solicito_ajustes"] is False

    async def test_solicitar_ajustes_sets_flag(self) -> None:
        respuesta = {
            "tipo": "SOLICITAR_AJUSTES",
            "payload": {"ajustes": "cambiar NFRs", "secciones": ["nfrs"]},
        }
        mock_ws = AsyncMock()
        with patch("grafo_2.nodos.revisar_gi_final.interrupt", return_value=respuesta), \
             patch.object(_mod, "marcar_procesado", AsyncMock(return_value=True)), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.revisar_gi_final(_estado())
        assert result["lt_solicito_ajustes"] is True
        assert result["ajustes_lt"] == "cambiar NFRs"
        assert result["secciones_ajustadas"] == ["nfrs"]

    async def test_respuesta_tanda_routes_to_workers(self) -> None:
        respuesta = {"tipo": "RESPUESTA_TANDA", "payload": {"respuesta": "ok"}}
        mock_ws = AsyncMock()
        with patch("grafo_2.nodos.revisar_gi_final.interrupt", return_value=respuesta), \
             patch.object(_mod, "marcar_procesado", AsyncMock(return_value=True)), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.revisar_gi_final(_estado())
        assert result["lt_conforme"] is False
        assert result["lt_solicito_ajustes"] is False

    async def test_already_processed_emits_duplicada_ignorada(self) -> None:
        respuesta = {"tipo": "CONFIRMAR_CIERRE", "payload": {}}
        mock_ws = AsyncMock()
        with patch("grafo_2.nodos.revisar_gi_final.interrupt", return_value=respuesta), \
             patch.object(_mod, "marcar_procesado", AsyncMock(return_value=False)), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.revisar_gi_final(_estado())
        # Should still broadcast RESPUESTA_DUPLICADA_IGNORADA
        assert mock_ws.broadcast.await_count >= 1

    async def test_unknown_tipo_returns_partial(self) -> None:
        respuesta = {"tipo": "UNKNOWN", "payload": {}}
        mock_ws = AsyncMock()
        with patch("grafo_2.nodos.revisar_gi_final.interrupt", return_value=respuesta), \
             patch.object(_mod, "marcar_procesado", AsyncMock(return_value=True)), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.revisar_gi_final(_estado())
        assert "respuesta_lt" in result


class TestRoutingRevisarGiFinal:
    def test_lt_conforme_routes_to_señalizar(self) -> None:
        estado = {"lt_conforme": True, "lt_solicito_ajustes": False}
        assert _mod.routing_revisar_gi_final(estado) == "señalizar_gi_final_pendiente"

    def test_lt_solicito_ajustes_routes_to_consolidar(self) -> None:
        estado = {"lt_conforme": False, "lt_solicito_ajustes": True}
        assert _mod.routing_revisar_gi_final(estado) == "consolidar_gi_final"

    def test_default_routes_to_ejecutar_workers(self) -> None:
        estado = {"lt_conforme": False, "lt_solicito_ajustes": False}
        assert _mod.routing_revisar_gi_final(estado) == "ejecutar_workers_paralelo"
