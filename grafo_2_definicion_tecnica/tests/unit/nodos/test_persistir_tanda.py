"""Tests for grafo_2.nodos.persistir_tanda."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import grafo_2.nodos.persistir_tanda as _mod


def _estado(
    feature_id="feat-1",
    ronda=1,
    sesion_id="ses-1",
    aportes_ronda=None,
    items_abiertos=None,
):
    return {
        "feature_id": feature_id,
        "ronda_actual": ronda,
        "sesion_id": sesion_id,
        "aportes_ronda": aportes_ronda or [],
        "items_abiertos": items_abiertos or ["item 1"],
    }


class TestPersistirTanda:
    async def test_creates_interrupt_and_returns_ids(self) -> None:
        preguntas = [{"id": "q1", "worker": "SUB_CRITICO", "itemAbierto": "x", "texto": "?"}]
        aportes = [{"sub_critico_preguntas_lt": preguntas}]
        estado = _estado(aportes_ronda=aportes)
        mock_ws = AsyncMock()
        with patch.object(_mod, "leer_interrupt_activo", AsyncMock(return_value=None)), \
             patch.object(_mod, "escribir_tanda_tecnica", AsyncMock(return_value="tanda-1")), \
             patch.object(_mod, "actualizar_aportes_tanda", AsyncMock()), \
             patch.object(_mod, "crear_interrupt", AsyncMock(return_value="int-1")), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.persistir_tanda(estado)
        assert result["tanda_id"] == "tanda-1"
        assert result["interrupt_id_tanda"] == "int-1"

    async def test_generates_fallback_questions_when_none_in_aportes(self) -> None:
        estado = _estado(items_abiertos=["item A"])  # no sub_critico_preguntas_lt in aportes
        mock_ws = AsyncMock()
        with patch.object(_mod, "leer_interrupt_activo", AsyncMock(return_value=None)), \
             patch.object(_mod, "escribir_tanda_tecnica", AsyncMock(return_value="tanda-fb")), \
             patch.object(_mod, "actualizar_aportes_tanda", AsyncMock()), \
             patch.object(_mod, "crear_interrupt", AsyncMock(return_value="int-fb")), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.persistir_tanda(estado)
        assert result["tanda_id"] == "tanda-fb"

    async def test_returns_existing_interrupt_when_already_active(self) -> None:
        existing = {"id": "old-int", "tipo": "TANDA_PREGUNTAS", "payload": {"tanda_id": "old-tanda"}}
        estado = _estado()
        mock_ws = AsyncMock()
        with patch.object(_mod, "leer_interrupt_activo", AsyncMock(return_value=existing)), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.persistir_tanda(estado)
        assert result["interrupt_id_tanda"] == "old-int"
        assert result["tanda_id"] == "old-tanda"

    async def test_returns_error_state_on_exception(self) -> None:
        estado = _estado()
        mock_ws = AsyncMock()
        with patch.object(_mod, "leer_interrupt_activo", AsyncMock(return_value=None)), \
             patch.object(_mod, "escribir_tanda_tecnica", AsyncMock(side_effect=RuntimeError("mcp down"))), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.persistir_tanda(estado)
        assert result["fase_actual"] == "ERROR"
        mock_ws.broadcast.assert_awaited()
