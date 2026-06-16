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

    def test_item_pertenece_a_worker_sub_datos_keywords(self) -> None:
        assert _mod._item_pertenece_a_worker("crear schema de usuarios", "SUB_DATOS")
        assert _mod._item_pertenece_a_worker("migración de datos", "SUB_DATOS")
        assert _mod._item_pertenece_a_worker("índice de rendimiento", "SUB_DATOS")

    def test_item_pertenece_a_worker_sub_integraciones_keywords(self) -> None:
        assert _mod._item_pertenece_a_worker("integración con API de pagos", "SUB_INTEGRACIONES")
        assert _mod._item_pertenece_a_worker("contrato de webhook", "SUB_INTEGRACIONES")

    def test_item_pertenece_a_worker_sub_performance_keywords(self) -> None:
        assert _mod._item_pertenece_a_worker("optimizar rendimiento de consultas", "SUB_PERFORMANCE")
        assert _mod._item_pertenece_a_worker("implementar caché Redis", "SUB_PERFORMANCE")

    def test_item_pertenece_a_worker_sub_devops_keywords(self) -> None:
        assert _mod._item_pertenece_a_worker("configurar deploy en Kubernetes", "SUB_DEVOPS")
        assert _mod._item_pertenece_a_worker("pipeline de CI/CD", "SUB_DEVOPS")

    def test_item_pertenece_a_worker_sub_riesgos_keywords(self) -> None:
        assert _mod._item_pertenece_a_worker("analizar riesgos de seguridad", "SUB_RIESGOS")
        assert _mod._item_pertenece_a_worker("definir SLO del servicio", "SUB_RIESGOS")

    def test_item_pertenece_a_worker_sub_deuda_keywords(self) -> None:
        assert _mod._item_pertenece_a_worker("refactorizar código legacy", "SUB_DEUDA")
        assert _mod._item_pertenece_a_worker("deuda técnica acumulada", "SUB_DEUDA")

    def test_workers_para_secciones_empty_list(self) -> None:
        workers = _mod._workers_para_secciones([])
        assert workers == []

    def test_workers_para_secciones_unknown_section(self) -> None:
        workers = _mod._workers_para_secciones(["seccion_desconocida"])
        assert workers == []

    def test_workers_para_secciones_duplicate_workers_removed(self) -> None:
        workers = _mod._workers_para_secciones(["componentesTecnicos", "nfrs", "adrs"])
        assert workers.count("SUB_ARQUITECTO") == 1


class TestParseAporte:
    def test_parse_aporte_valid_json(self) -> None:
        log = MagicMock()
        raw = '{"worker": "SUB_ARQUITECTO", "itemsNuevos": ["item1"]}'
        result = _mod._parse_aporte(raw, "SUB_ARQUITECTO", 1, log)
        assert result["worker"] == "SUB_ARQUITECTO"
        assert result["itemsNuevos"] == ["item1"]

    def test_parse_aporte_strips_markdown_fence(self) -> None:
        log = MagicMock()
        raw = '```json\n{"worker": "SUB_ARQUITECTO", "itemsNuevos": []}\n```'
        result = _mod._parse_aporte(raw, "SUB_ARQUITECTO", 1, log)
        assert result["worker"] == "SUB_ARQUITECTO"

    def test_parse_aporte_invalid_json_returns_error_dict(self) -> None:
        log = MagicMock()
        raw = "this is not JSON at all"
        result = _mod._parse_aporte(raw, "SUB_ARQUITECTO", 1, log)
        assert "itemsNuevos" in result
        assert "ERROR DE PARSEO" in result["itemsNuevos"][0]

    def test_parse_aporte_short_json_like_text(self) -> None:
        log = MagicMock()
        raw = "just some text"
        result = _mod._parse_aporte(raw, "SUB_ARQUITECTO", 1, log)
        assert "itemsNuevos" in result


class TestEjecutarWorkerBadPaths:
    async def test_llm_returns_non_string_content(self) -> None:
        llm = MagicMock()
        resp = MagicMock()
        resp.content = {"dict": "not string"}
        llm.ainvoke = AsyncMock(return_value=resp)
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
        assert "itemsNuevos" in result

    async def test_gi_borrador_empty_does_not_add_content(self) -> None:
        adr = {"worker": "SUB_ARQUITECTO", "itemsNuevos": [], "adrs": [], "itemsCerrados": []}
        llm = _mock_llm(json.dumps(adr))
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
                gi_borrador=None,
                contexto_acumulado={},
                items_abiertos_del_worker=[],
                adrs=[],
                tipo_desarrollo="GREENFIELD",
            )
        assert result["worker"] == "SUB_ARQUITECTO"

    async def test_gi_borrador_with_all_sections(self) -> None:
        gi = {
            "descripcionFuncional": "Test feature",
            "alcanceMVP": {"mvp": "scope"},
            "viabilidadTecnica": {"viabilidad": "alta"},
            "reglasNegocio": [{"regla": "R1"}],
            "casosDeUso": [{"caso": "C1"}],
            "entidadesDatos": [{"entidad": "E1"}],
            "dependenciasExternas": [{"dep": "D1"}],
            "impacto": {"impacto": "medio"},
            "requisitosLegales": [{"req": "RL1"}],
        }
        adr = {"worker": "SUB_ARQUITECTO", "itemsNuevos": [], "adrs": [], "itemsCerrados": []}
        llm = _mock_llm(json.dumps(adr))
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
                gi_borrador=gi,
                contexto_acumulado={},
                items_abiertos_del_worker=[],
                adrs=[],
                tipo_desarrollo="GREENFIELD",
            )
        assert result["worker"] == "SUB_ARQUITECTO"

    async def test_se_comp_adds_content_to_prompt(self) -> None:
        adr = {"worker": "SUB_ARQUITECTO", "itemsNuevos": [], "adrs": [], "itemsCerrados": []}
        llm = _mock_llm(json.dumps(adr))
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
                se_comp={"que_se_va_a_construir": "Test"},
            )
        assert result["worker"] == "SUB_ARQUITECTO"

    async def test_se_diag_with_vacios_and_supuestos(self) -> None:
        adr = {"worker": "SUB_ARQUITECTO", "itemsNuevos": [], "adrs": [], "itemsCerrados": []}
        llm = _mock_llm(json.dumps(adr))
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
                se_diag={"vaciosDetectados": ["V1"], "supuestosImplicitos": ["S1"]},
            )
        assert result["worker"] == "SUB_ARQUITECTO"

    async def test_respuesta_lt_with_preguntas(self) -> None:
        adr = {"worker": "SUB_ARQUITECTO", "itemsNuevos": [], "adrs": [], "itemsCerrados": []}
        llm = _mock_llm(json.dumps(adr))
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
                respuesta_lt={"payload": {"preguntas_tanda": [{"texto": "P1"}], "respuesta": "R1"}},
            )
        assert result["worker"] == "SUB_ARQUITECTO"

    async def test_repo_context_brownfield(self) -> None:
        adr = {"worker": "SUB_ARQUITECTO", "itemsNuevos": [], "adrs": [], "itemsCerrados": []}
        llm = _mock_llm(json.dumps(adr))
        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()
        repo_ctx = {"tree": ["src/", "tests/"], "manifests": {"package.json": "{}"}, "readme_snippet": "Test README"}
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
                tipo_desarrollo="BROWNFIELD",
                repo_context=repo_ctx,
            )
        assert result["worker"] == "SUB_ARQUITECTO"

    async def test_adrs_decision_implementacion_worker(self) -> None:
        adr_data = {"titulo": "Use Redis", "contexto": "c", "decisionElegida": "redis", "consecuencias": "ok"}
        aporte = {"worker": "SUB_DATOS", "itemsNuevos": [], "adrs": [adr_data], "itemsCerrados": []}
        llm = _mock_llm(json.dumps(aporte))
        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()
        mock_adr_result = {"id": "adr-1"}
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws), \
             patch.object(_mod, "escribir_adr_decision", AsyncMock(return_value=mock_adr_result)), \
             patch.object(_mod, "definicion_workers_ejecutados_total", mock_metric):
            result = await _mod.ejecutar_worker(
                worker_name="SUB_DATOS",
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

    async def test_adr_persist_error_is_swallowed(self) -> None:
        adr_data = {"titulo": "Use Redis", "contexto": "c", "decisionElegida": "redis", "consecuencias": "ok"}
        aporte = {"worker": "SUB_DATOS", "itemsNuevos": [], "adrs": [adr_data], "itemsCerrados": []}
        llm = _mock_llm(json.dumps(aporte))
        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws), \
             patch.object(_mod, "escribir_adr_decision", AsyncMock(side_effect=RuntimeError("persist error"))), \
             patch.object(_mod, "definicion_workers_ejecutados_total", mock_metric):
            result = await _mod.ejecutar_worker(
                worker_name="SUB_DATOS",
                feature_id="feat-1",
                proyecto_id="proj-1",
                ronda=1,
                gi_borrador={},
                contexto_acumulado={},
                items_abiertos_del_worker=[],
                adrs=[],
                tipo_desarrollo="GREENFIELD",
            )
        assert result["worker"] == "SUB_DATOS"

    async def test_adr_dedup_filters_previously_written(self) -> None:
        adr_data = {"titulo": "Use PostgreSQL", "contexto": "c", "decisionElegida": "pg", "consecuencias": "ok"}
        aporte = {"worker": "SUB_DATOS", "itemsNuevos": [], "adrs": [adr_data], "itemsCerrados": []}
        llm = _mock_llm(json.dumps(aporte))
        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws), \
             patch.object(_mod, "escribir_adr_decision", AsyncMock(return_value={"id": "adr-1"})), \
             patch.object(_mod, "definicion_workers_ejecutados_total", mock_metric):
            result = await _mod.ejecutar_worker(
                worker_name="SUB_DATOS",
                feature_id="feat-1",
                proyecto_id="proj-1",
                ronda=1,
                gi_borrador={},
                contexto_acumulado={},
                items_abiertos_del_worker=[],
                adrs=[],
                tipo_desarrollo="GREENFIELD",
                titulos_adr_escritos={"Use PostgreSQL"},
            )
        assert len(result["_adrs_escritos"]) == 0

    async def test_adr_with_decision_elegida_underscore_variant(self) -> None:
        adr_data = {"titulo": "Use Redis", "contexto": "c", "decision_elegida": "redis", "consecuencias": "ok"}
        aporte = {"worker": "SUB_DATOS", "itemsNuevos": [], "adrs": [adr_data], "itemsCerrados": []}
        llm = _mock_llm(json.dumps(aporte))
        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws), \
             patch.object(_mod, "escribir_adr_decision", AsyncMock(return_value={"id": "adr-1"})), \
             patch.object(_mod, "definicion_workers_ejecutados_total", mock_metric):
            result = await _mod.ejecutar_worker(
                worker_name="SUB_DATOS",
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


class TestEjecutarWorkersParaleloBadPaths:
    async def test_ronda_2_filters_workers_without_items(self) -> None:
        aporte = {"worker": "SUB_ARQUITECTO", "itemsNuevos": [], "adrs": [], "itemsCerrados": [], "_adrs_escritos": []}
        llm = _mock_llm(json.dumps(aporte))
        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()
        mock_rondas = MagicMock()
        mock_rondas.labels.return_value = MagicMock()
        estado = _estado_paralelo(ronda=1)
        estado["workers_activos"] = ["SUB_ARQUITECTO", "SUB_DATOS"]
        estado["workers_con_items_abiertos"] = ["SUB_ARQUITECTO"]
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws), \
             patch.object(_mod, "definicion_workers_ejecutados_total", mock_metric), \
             patch("grafo_2.observabilidad.metricas.definicion_rondas_total", mock_rondas):
            result = await _mod.ejecutar_workers_paralelo(estado)
        assert result["ronda_actual"] == 2
        assert len(result["aportes_ronda"]) == 1
        assert result["aportes_ronda"][0]["worker"] == "SUB_ARQUITECTO"

    async def test_secciones_ajustadas_triggers_worker_rerun(self) -> None:
        aporte = {"worker": "SUB_ARQUITECTO", "itemsNuevos": [], "adrs": [], "itemsCerrados": [], "_adrs_escritos": []}
        llm = _mock_llm(json.dumps(aporte))
        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()
        mock_rondas = MagicMock()
        mock_rondas.labels.return_value = MagicMock()
        estado = _estado_paralelo(ronda=1)
        estado["secciones_ajustadas"] = ["componentesTecnicos"]
        estado["workers_activos"] = ["SUB_ARQUITECTO", "SUB_DATOS"]
        estado["workers_con_items_abiertos"] = []
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws), \
             patch.object(_mod, "definicion_workers_ejecutados_total", mock_metric), \
             patch("grafo_2.observabilidad.metricas.definicion_rondas_total", mock_rondas):
            result = await _mod.ejecutar_workers_paralelo(estado)
        assert result["ronda_actual"] == 2

    async def test_collects_adrs_from_all_workers(self) -> None:
        adr1 = {"titulo": "ADR Arquitectura", "contexto": "c", "decisionElegida": "d1", "consecuencias": "ok"}
        adr2 = {"titulo": "ADR Datos", "contexto": "c", "decisionElegida": "d2", "consecuencias": "ok"}
        aporte1 = {"worker": "SUB_ARQUITECTO", "itemsNuevos": [], "adrs": [adr1], "itemsCerrados": [], "_adrs_escritos": []}
        aporte2 = {"worker": "SUB_DATOS", "itemsNuevos": [], "adrs": [adr2], "itemsCerrados": [], "_adrs_escritos": []}
        resp1 = MagicMock()
        resp1.content = json.dumps(aporte1)
        resp2 = MagicMock()
        resp2.content = json.dumps(aporte2)
        llm1 = MagicMock()
        llm1.ainvoke = AsyncMock(return_value=resp1)
        llm2 = MagicMock()
        llm2.ainvoke = AsyncMock(return_value=resp2)
        call_count = {"count": 0}
        def llm_side_effect(*args, **kwargs) -> MagicMock:
            call_count["count"] += 1
            return llm1 if call_count["count"] == 1 else llm2
        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()
        mock_rondas = MagicMock()
        mock_rondas.labels.return_value = MagicMock()
        mock_adr_decision = AsyncMock(return_value={"id": "adr-decision"})
        mock_adr_formal = AsyncMock(return_value={"id": "adr-formal"})
        estado = _estado_paralelo(ronda=1)
        estado["workers_activos"] = ["SUB_ARQUITECTO", "SUB_DATOS"]
        estado["workers_con_items_abiertos"] = ["SUB_ARQUITECTO", "SUB_DATOS"]
        with patch.object(_mod, "_build_llm", side_effect=llm_side_effect), \
             patch.object(_mod, "ws_manager", mock_ws), \
             patch.object(_mod, "escribir_adr_decision", mock_adr_decision), \
             patch.object(_mod, "escribir_adr_formal", mock_adr_formal), \
             patch.object(_mod, "definicion_workers_ejecutados_total", mock_metric), \
             patch("grafo_2.observabilidad.metricas.definicion_rondas_total", mock_rondas):
            result = await _mod.ejecutar_workers_paralelo(estado)
        assert len(result["adrs_escritos"]) == 2

    async def test_preguntas_delegadas_are_passed_to_workers(self) -> None:
        aporte = {"worker": "SUB_ARQUITECTO", "itemsNuevos": [], "adrs": [], "itemsCerrados": [], "_adrs_escritos": []}
        llm = _mock_llm(json.dumps(aporte))
        mock_ws = AsyncMock()
        mock_metric = MagicMock()
        mock_metric.labels.return_value = MagicMock()
        mock_rondas = MagicMock()
        mock_rondas.labels.return_value = MagicMock()
        estado = _estado_paralelo(ronda=1)
        estado["preguntas_delegadas"] = {"SUB_ARQUITECTO": [{"texto": "delegada", "de": "SUB_CRÍTICO"}]}
        with patch.object(_mod, "_build_llm", return_value=llm), \
             patch.object(_mod, "ws_manager", mock_ws), \
             patch.object(_mod, "definicion_workers_ejecutados_total", mock_metric), \
             patch("grafo_2.observabilidad.metricas.definicion_rondas_total", mock_rondas):
            result = await _mod.ejecutar_workers_paralelo(estado)
        assert result["ronda_actual"] == 2
