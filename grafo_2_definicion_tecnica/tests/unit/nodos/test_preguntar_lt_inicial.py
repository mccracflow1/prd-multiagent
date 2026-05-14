"""Tests for grafo_2.nodos.preguntar_lt_inicial."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import grafo_2.nodos.preguntar_lt_inicial as _mod


def _estado():
    return {
        "feature_id": "feat-1",
        "gi_borrador": {"descripcionFuncional": "test"},
        "plan_activacion": [],
        "workers_activos": ["SUB_ARQUITECTO"],
        "tipo_desarrollo": "GREENFIELD",
        "adrs_contexto": [],
    }


def _mock_llm(content: str) -> MagicMock:
    resp = MagicMock()
    resp.content = content
    llm = MagicMock()
    llm.ainvoke = AsyncMock(return_value=resp)
    return llm


class TestPreguntarLtInicial:
    async def test_returns_preguntas_on_valid_response(self) -> None:
        preguntas = [{"id": "lt-1", "area": "STACK", "texto": "?", "contexto": "c"}]
        content = json.dumps({"preguntas": preguntas, "resumen": "ok"})
        llm = _mock_llm(content)
        mock_ws = AsyncMock()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.preguntar_lt_inicial(_estado())
        assert len(result["aportes_ronda"]) == 1
        assert result["aportes_ronda"][0]["sub_critico_preguntas_lt"] == preguntas
        assert result["ronda_actual"] == 0

    async def test_fallback_preguntas_on_empty_json(self) -> None:
        content = json.dumps({"preguntas": [], "resumen": ""})
        llm = _mock_llm(content)
        mock_ws = AsyncMock()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.preguntar_lt_inicial(_estado())
        # Should produce 3 generic questions
        assert len(result["aportes_ronda"][0]["sub_critico_preguntas_lt"]) == 3

    async def test_fallback_on_llm_error(self) -> None:
        llm = MagicMock()
        llm.ainvoke = AsyncMock(side_effect=RuntimeError("llm down"))
        mock_ws = AsyncMock()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.preguntar_lt_inicial(_estado())
        # Fallback still produces aportes
        assert len(result["aportes_ronda"]) == 1
        assert result["ronda_actual"] == 0
