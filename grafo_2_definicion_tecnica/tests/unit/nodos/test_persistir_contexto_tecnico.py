"""Tests for grafo_2.nodos.persistir_contexto_tecnico."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import grafo_2.nodos.persistir_contexto_tecnico as _mod


def _estado(feature_id="feat-1", ronda=1, respuesta_lt=None, aportes=None):
    return {
        "feature_id": feature_id,
        "ronda_actual": ronda,
        "contexto_acumulado": {},
        "aportes_ronda": aportes or [],
        "respuesta_lt": respuesta_lt,
        "gi_borrador": {},
        "adrs_contexto": [],
        "items_abiertos": [],
        "items_confirmados_lt": [],
        "tanda_id": "",
    }


def _mock_llm(content: str) -> MagicMock:
    resp = MagicMock()
    resp.content = content
    llm = MagicMock()
    llm.ainvoke = AsyncMock(return_value=resp)
    return llm


class TestPersistirContextoTecnico:
    async def test_returns_nuevo_contexto_on_success(self) -> None:
        ctx = {"componentesTecnicos": [], "itemsConfirmadosPorLT": []}
        llm = _mock_llm(json.dumps(ctx))
        mock_ws = AsyncMock()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "upsert_contexto_tecnico", AsyncMock()), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.persistir_contexto_tecnico(_estado())
        assert "contexto_acumulado" in result
        assert result["aportes_ronda"] == []
        assert result["respuesta_lt"] is None

    async def test_fallback_on_llm_error(self) -> None:
        llm = MagicMock()
        llm.ainvoke = AsyncMock(side_effect=RuntimeError("llm down"))
        mock_ws = AsyncMock()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.persistir_contexto_tecnico(_estado(aportes=[{"data": 1}]))
        # Fallback still returns dict with aportes_ronda reset
        assert result["aportes_ronda"] == []
        assert "ronda_1" in result["contexto_acumulado"]

    async def test_registers_lt_response_when_tanda_id_set(self) -> None:
        ctx = {"componentesTecnicos": [], "itemsConfirmadosPorLT": ["item A"]}
        llm = _mock_llm(json.dumps(ctx))
        mock_ws = AsyncMock()
        respuesta_lt = {
            "tipo": "RESPUESTA_TANDA",
            "payload": {"respuesta": "ok", "preguntas_tanda": [], "tanda_id": "t1"},
        }
        estado = _estado(respuesta_lt=respuesta_lt)
        estado["tanda_id"] = "t1"
        mock_settings = MagicMock()
        mock_settings.lt_actor_id = "actor-lt"
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "upsert_contexto_tecnico", AsyncMock()), \
             patch.object(_mod, "registrar_respuesta_lt", AsyncMock()) as mock_reg, \
             patch.object(_mod, "get_settings", return_value=mock_settings), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.persistir_contexto_tecnico(estado)
        mock_reg.assert_awaited_once()
        assert "item A" in result["items_confirmados_lt"]

    async def test_items_confirmados_accumulated(self) -> None:
        ctx = {"componentesTecnicos": [], "itemsConfirmadosPorLT": ["item B"]}
        llm = _mock_llm(json.dumps(ctx))
        mock_ws = AsyncMock()
        estado = _estado()
        estado["items_confirmados_lt"] = ["item A"]
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "upsert_contexto_tecnico", AsyncMock()), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.persistir_contexto_tecnico(estado)
        assert "item A" in result["items_confirmados_lt"]
        assert "item B" in result["items_confirmados_lt"]
