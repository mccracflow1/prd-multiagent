"""Tests for grafo_2.nodos.workers — ejecutar_worker + ejecutar_workers_paralelo."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import grafo_2.nodos.workers as _mod


def _mock_llm(content: str) -> MagicMock:
    resp = MagicMock()
    resp.content = content
    llm = MagicMock()
    llm.ainvoke = AsyncMock(return_value=resp)
    return llm


def _estado_paralelo(feature_id="feat-1", ronda=0, workers=None):
    return {
        "feature_id": feature_id,
        "ronda_actual": ronda,
        "workers_activos": workers or ["SUB_ARQUITECTO"],
        "workers_con_items_abiertos": [],
        "items_abiertos": [],
        "contexto_acumulado": {},
        "gi_borrador": {},
        "adrs_contexto": [],
        "tipo_desarrollo": "GREENFIELD",
        "respuesta_lt": None,
        "preguntas_delegadas": {},
        "secciones_ajustadas": [],
        "se_diag": {},
        "se_comp": {},
        "repo_context": None,
        "adrs_escritos": [],
        "proyecto_id": "proj-1",
    }


class TestEjecutarWorker:
    async def test_returns_aporte_on_success(self) -> None:
        aporte = {"worker": "SUB_ARQUITECTO", "itemsNuevos": [], "adrs": [], "itemsCerrados": []}
        llm = _mock_llm(json.dumps(aporte))
        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws), \
             patch.object(_mod, "definicion_workers_ejecutados_total", mock_metric):
            result = await _mod.ejecutar_worker(
                worker_name="SUB_ARQUITECTO",
                feature_id="feat-1",
                proyecto_id="proj-1",
                ronda=1,
                gi_borrador={},
                contexto_acumulado={},
                items_abiertos_del_worker=[],
                adrs=[],
                tipo_desarrollo="GREENFIELD",
            )
        assert result["worker"] == "SUB_ARQUITECTO"
        assert "_adrs_escritos" in result

    async def test_returns_error_aporte_on_unknown_worker(self) -> None:
        mock_ws = AsyncMock()
        result = await _mod.ejecutar_worker(
            worker_name="UNKNOWN_WORKER",
            feature_id="feat-1",
            proyecto_id="proj-1",
            ronda=1,
            gi_borrador={},
            contexto_acumulado={},
            items_abiertos_del_worker=[],
            adrs=[],
            tipo_desarrollo="GREENFIELD",
        )
        assert "error" in result

    async def test_returns_fallback_on_llm_error(self) -> None:
        llm = MagicMock()
        llm.ainvoke = AsyncMock(side_effect=RuntimeError("llm fail"))
        mock_ws = AsyncMock()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws):
            result = await _mod.ejecutar_worker(
                worker_name="SUB_ARQUITECTO",
                feature_id="feat-1",
                proyecto_id="proj-1",
                ronda=1,
                gi_borrador={},
                contexto_acumulado={},
                items_abiertos_del_worker=[],
                adrs=[],
                tipo_desarrollo="GREENFIELD",
            )
        assert result["error"] == "llm fail"

    async def test_writes_adr_formal_for_sub_arquitecto(self) -> None:
        adr = {"titulo": "Use PostgreSQL", "contexto": "c", "alternativas": [], "decisionElegida": "pg", "consecuencias": "ok"}
        aporte = {"worker": "SUB_ARQUITECTO", "itemsNuevos": [], "adrs": [adr], "itemsCerrados": []}
        llm = _mock_llm(json.dumps(aporte))
        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()
        mock_adr_result = {"id": "adr-1", "titulo": "Use PostgreSQL"}
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws), \
             patch.object(_mod, "escribir_adr_formal", AsyncMock(return_value=mock_adr_result)), \
             patch.object(_mod, "definicion_workers_ejecutados_total", mock_metric):
            result = await _mod.ejecutar_worker(
                worker_name="SUB_ARQUITECTO",
                feature_id="feat-1",
                proyecto_id="proj-1",
                ronda=1,
                gi_borrador={},
                contexto_acumulado={},
                items_abiertos_del_worker=[],
                adrs=[],
                tipo_desarrollo="GREENFIELD",
            )
        assert len(result["_adrs_escritos"]) == 1


class TestEjecutarWorkersParalelo:
    async def test_increments_ronda_and_collects_aportes(self) -> None:
        aporte = {"worker": "SUB_ARQUITECTO", "itemsNuevos": [], "adrs": [], "itemsCerrados": [], "_adrs_escritos": []}
        llm = _mock_llm(json.dumps(aporte))
        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()
        mock_rondas = MagicMock()
        mock_rondas.labels.return_value = MagicMock()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws), \
             patch.object(_mod, "definicion_workers_ejecutados_total", mock_metric), \
             patch("grafo_2.observabilidad.metricas.definicion_rondas_total", mock_rondas):
            result = await _mod.ejecutar_workers_paralelo(_estado_paralelo(ronda=0))
        assert result["ronda_actual"] == 1
        assert len(result["aportes_ronda"]) == 1


class TestHelpers:
    def test_item_pertenece_a_worker_match(self) -> None:
        assert _mod._item_pertenece_a_worker("definir arquitectura de componentes", "SUB_ARQUITECTO")

    def test_item_pertenece_a_worker_no_match(self) -> None:
        assert not _mod._item_pertenece_a_worker("esto no coincide con nada", "SUB_ARQUITECTO")

    def test_workers_para_secciones(self) -> None:
        workers = _mod._workers_para_secciones(["componentesTecnicos", "migraciones"])
        assert "SUB_ARQUITECTO" in workers
        assert "SUB_DATOS" in workers
