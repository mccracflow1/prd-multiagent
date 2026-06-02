"""Tests for grafo_2.nodos.sub_critico."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import grafo_2.nodos.sub_critico as _mod


def _estado(feature_id="feat-1", ronda=1, completitud=False, items_abiertos=None):
    return {
        "feature_id": feature_id,
        "ronda_actual": ronda,
        "workers_activos": ["SUB_ARQUITECTO"],
        "plan_activacion": [],
        "contexto_acumulado": {},
        "aportes_ronda": [],
        "rondas_sin_progreso": 0,
        "items_abiertos": items_abiertos or [],
        "adrs_escritos": [],
        "gi_borrador": {},
        "respuesta_lt": None,
        "repo_context": None,
        "items_confirmados_lt": [],
        "tanda_id": "",
    }


def _mock_settings(max_rondas=5, min_rondas=2, max_sin_progreso=2) -> MagicMock:
    s = MagicMock()
    s.max_rondas_total = max_rondas
    s.min_rondas_antes_cierre = min_rondas
    s.max_rondas_sin_progreso = max_sin_progreso
    return s


def _mock_llm(content: str) -> MagicMock:
    resp = MagicMock()
    resp.content = content
    llm = MagicMock()
    llm.ainvoke = AsyncMock(return_value=resp)
    return llm


class TestSubCritico:
    async def test_completitud_true_when_llm_says_so(self) -> None:
        result_json = {
            "itemsAbiertos": [],
            "itemsCerrados": ["x"],
            "completitudTotal": True,
            "workersConItemsAbiertos": [],
            "preguntasLT": [],
            "preguntasParaWorkers": {},
            "analisis": "done",
        }
        llm = _mock_llm(json.dumps(result_json))
        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()
        settings = _mock_settings()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "get_settings", return_value=settings), \
             patch.object(_mod, "subcritico_items_abiertos", mock_metric), \
             patch.object(_mod, "actualizar_aportes_tanda", AsyncMock()), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.sub_critico(_estado(ronda=2))
        assert result["completitud_alcanzada"] is True

    async def test_error_fallback_resets_aportes(self) -> None:
        llm = MagicMock()
        llm.ainvoke = AsyncMock(side_effect=RuntimeError("llm fail"))
        mock_ws = AsyncMock()
        settings = _mock_settings()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "get_settings", return_value=settings), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.sub_critico(_estado())
        assert result["completitud_alcanzada"] is False
        assert result["aportes_ronda"] == []

    async def test_propagates_items_confirmados_lt(self) -> None:
        result_json = {
            "itemsAbiertos": [],
            "itemsCerrados": [],
            "completitudTotal": False,
            "workersConItemsAbiertos": [],
            "preguntasLT": [],
            "preguntasParaWorkers": {},
            "analisis": "",
        }
        llm = _mock_llm(json.dumps(result_json))
        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()
        settings = _mock_settings()
        estado = _estado()
        estado["items_confirmados_lt"] = ["confirmed item"]
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "get_settings", return_value=settings), \
             patch.object(_mod, "subcritico_items_abiertos", mock_metric), \
             patch.object(_mod, "actualizar_aportes_tanda", AsyncMock()), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.sub_critico(estado)
        assert "confirmed item" in result["items_confirmados_lt"]


class TestRoutingSubCritico:
    def test_completitud_and_min_ronda_routes_to_consolidar(self) -> None:
        settings = _mock_settings(min_rondas=2)
        estado = {"completitud_alcanzada": True, "ronda_actual": 2, "aportes_ronda": []}
        with patch.object(_mod, "get_settings", return_value=settings):
            assert _mod.routing_sub_critico(estado) == "consolidar_gi_final"

    def test_preguntas_lt_routes_to_persistir_tanda(self) -> None:
        settings = _mock_settings(max_rondas=5)
        preguntas = [{"id": "q1"}]
        estado = {
            "completitud_alcanzada": False,
            "ronda_actual": 2,
            "aportes_ronda": [{"sub_critico_preguntas_lt": preguntas}],
        }
        with patch.object(_mod, "get_settings", return_value=settings):
            assert _mod.routing_sub_critico(estado) == "persistir_tanda"

    def test_hard_cap_routes_to_consolidar(self) -> None:
        settings = _mock_settings(max_rondas=5)
        estado = {"completitud_alcanzada": False, "ronda_actual": 5, "aportes_ronda": []}
        with patch.object(_mod, "get_settings", return_value=settings):
            assert _mod.routing_sub_critico(estado) == "consolidar_gi_final"

    def test_default_routes_to_ejecutar_workers(self) -> None:
        settings = _mock_settings(max_rondas=5)
        estado = {"completitud_alcanzada": False, "ronda_actual": 2, "aportes_ronda": []}
        with patch.object(_mod, "get_settings", return_value=settings):
            assert _mod.routing_sub_critico(estado) == "ejecutar_workers_paralelo"
