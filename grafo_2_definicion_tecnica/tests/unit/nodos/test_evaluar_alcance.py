"""Tests for grafo_2.nodos.evaluar_alcance."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import grafo_2.nodos.evaluar_alcance as _mod


def _estado(feature_id="feat-1"):
    return {
        "feature_id": feature_id,
        "gi_borrador": {"descripcionFuncional": "test feature"},
        "se_diag": {},
        "se_comp": {},
        "adrs_contexto": [],
    }


def _mock_llm_response(content: str) -> MagicMock:
    resp = MagicMock()
    resp.content = content
    llm = MagicMock()
    llm.ainvoke = AsyncMock(return_value=resp)
    return llm


class TestEvaluarAlcance:
    async def test_returns_plan_on_valid_json(self) -> None:
        plan = {
            "tipoDesarrollo": "GREENFIELD",
            "workersActivos": ["SUB_ARQUITECTO", "SUB_DATOS"],
            "planActivacion": [],
        }
        llm = _mock_llm_response(json.dumps(plan))
        mock_ws = AsyncMock()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.evaluar_alcance(_estado())
        assert result["tipo_desarrollo"] == "GREENFIELD"
        assert "SUB_ARQUITECTO" in result["workers_activos"]
        assert result["fase_actual"] == "LOOP"

    async def test_fallback_on_json_parse_error(self) -> None:
        llm = _mock_llm_response("not json")
        mock_ws = AsyncMock()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.evaluar_alcance(_estado())
        # Falls back to GREENFIELD + all workers
        assert result["tipo_desarrollo"] == "GREENFIELD"
        assert len(result["workers_activos"]) == 8

    async def test_fallback_on_llm_exception(self) -> None:
        llm = MagicMock()
        llm.ainvoke = AsyncMock(side_effect=RuntimeError("llm down"))
        mock_ws = AsyncMock()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.evaluar_alcance(_estado())
        assert result["fase_actual"] == "LOOP"
        assert len(result["workers_activos"]) == 8

    async def test_strips_markdown_fences(self) -> None:
        plan = {"tipoDesarrollo": "BROWNFIELD", "workersActivos": ["SUB_ARQUITECTO"], "planActivacion": []}
        content = f"```json\n{json.dumps(plan)}\n```"
        llm = _mock_llm_response(content)
        mock_ws = AsyncMock()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.evaluar_alcance(_estado())
        assert result["tipo_desarrollo"] == "BROWNFIELD"
