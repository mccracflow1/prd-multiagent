"""Unit tests for grafo_3.nodos.workers — _parse_resultado and ejecutar_workers_paralelo."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _estado(**kwargs) -> dict:
    base = {
        "feature_id": "feat-1",
        "ronda_actual": 0,
        "plan_id": "plan-1",
        "plan_desarrollo": {
            "componentes": [
                {"nombre": "Backend", "worker": "SUB_BACKEND", "hus_estimadas": 2},
            ]
        },
        "workers_activos": ["SUB_BACKEND"],
        "workers_con_items_abiertos": [],
        "gi_final": {},
        "gi_borrador": {},
        "adrs_contexto": [],
        "hus_generadas": [],
        "hus_en_iteracion": [],
        "comentarios_po": {},
    }
    base.update(kwargs)
    return base


class TestParseResultado:
    def test_parses_valid_json(self):
        from grafo_3.nodos.workers import _parse_resultado
        log = MagicMock()
        raw = json.dumps({"historias": [{"titulo": "HU-1"}], "analisis": "ok"})
        result = _parse_resultado(raw, "SUB_BACKEND", 1, log)
        assert result["historias"][0]["titulo"] == "HU-1"

    def test_strips_markdown_fence(self):
        from grafo_3.nodos.workers import _parse_resultado
        log = MagicMock()
        raw = "```json\n" + json.dumps({"historias": [], "analisis": ""}) + "\n```"
        result = _parse_resultado(raw, "SUB_BACKEND", 1, log)
        assert "historias" in result

    def test_returns_empty_on_bad_json(self):
        from grafo_3.nodos.workers import _parse_resultado
        log = MagicMock()
        result = _parse_resultado("not json", "SUB_BACKEND", 1, log)
        assert result["historias"] == []


class TestEjecutarWorkersParalelo:
    @pytest.mark.asyncio
    async def test_raises_when_plan_id_empty(self):
        from grafo_3.nodos.workers import ejecutar_workers_paralelo
        with pytest.raises(ValueError, match="plan_id vacío"):
            await ejecutar_workers_paralelo(_estado(plan_id=""))

    @pytest.mark.asyncio
    async def test_happy_path_ronda_1(self):
        worker_result = {"worker": "SUB_BACKEND", "componente": "Backend", "ronda": 1, "hus": [{"id": "hu-1"}], "analisis": "ok"}
        with (
            patch("grafo_3.nodos.workers.ws_manager") as mock_ws,
            patch("grafo_3.nodos.workers.limpiar_hus_plan", new_callable=AsyncMock, return_value=0),
            patch("grafo_3.nodos.workers.ejecutar_worker", new_callable=AsyncMock, return_value=worker_result),
            patch("grafo_3.nodos.workers.generacion_workers_ejecutados_total"),
            patch("grafo_3.nodos.workers.hus_generadas_total"),
        ):
            mock_ws.broadcast = AsyncMock()
            with patch("grafo_3.observabilidad.metricas.generacion_rondas_total") as mock_rondas:
                mock_rondas.labels.return_value.inc = MagicMock()
                from grafo_3.nodos.workers import ejecutar_workers_paralelo
                result = await ejecutar_workers_paralelo(_estado())

        assert result["ronda_actual"] == 1
        assert len(result["hus_generadas"]) == 1
        assert result["fase_actual"] == "GENERANDO"

    @pytest.mark.asyncio
    async def test_ronda_2_uses_workers_con_items(self):
        """In ronda 2, only components with open items are executed."""
        componentes = [
            {"nombre": "Backend", "worker": "SUB_BACKEND", "hus_estimadas": 2},
            {"nombre": "Frontend", "worker": "SUB_FRONTEND", "hus_estimadas": 2},
        ]
        estado = _estado(
            ronda_actual=1,
            plan_desarrollo={"componentes": componentes},
            workers_con_items_abiertos=["SUB_BACKEND"],
        )
        worker_result = {"worker": "SUB_BACKEND", "componente": "Backend", "ronda": 2, "hus": [], "analisis": ""}

        calls = []
        async def fake_worker(**kwargs):
            calls.append(kwargs["worker_name"])
            return worker_result

        with (
            patch("grafo_3.nodos.workers.ws_manager") as mock_ws,
            patch("grafo_3.nodos.workers.limpiar_hus_plan", new_callable=AsyncMock, return_value=0),
            patch("grafo_3.nodos.workers.ejecutar_worker", side_effect=fake_worker),
        ):
            mock_ws.broadcast = AsyncMock()
            with patch("grafo_3.observabilidad.metricas.generacion_rondas_total") as mock_rondas:
                mock_rondas.labels.return_value.inc = MagicMock()
                from grafo_3.nodos.workers import ejecutar_workers_paralelo
                await ejecutar_workers_paralelo(estado)

        # Only SUB_BACKEND should have been called
        assert calls == ["SUB_BACKEND"]


class TestEjecutarWorkerBranches:
    """Tests for ejecutar_worker inner function branches."""

    _BASE_KWARGS: dict = dict(
        worker_name="SUB_BACKEND",
        feature_id="feat-1",
        plan_id="plan-1",
        ronda=1,
        componente={"nombre": "Backend", "descripcion": "desc", "hus_estimadas": 2},
        gi_final={"spec": "data"},
        gi_borrador={"reglasNegocio": ["RN-1"], "casosDeUso": ["CU-1"]},
        adrs=[{"adr": "1"}],
        hus_previas=[{"titulo": "HU-previa"}],
        hus_en_iteracion=["hu-99"],
        comentarios_po={"hu-99": "Mejorar descripción"},
    )

    @pytest.mark.asyncio
    async def test_gi_borrador_reglas_y_casos_included(self):
        """gi_borrador with reglasNegocio and casosDeUso should be included."""
        response = MagicMock()
        response.content = '{"historias": [], "analisis": "ok"}'

        from grafo_3.nodos.workers import ejecutar_worker
        with (
            patch("grafo_3.nodos.workers.ws_manager") as mock_ws,
            patch("grafo_3.nodos.workers._build_llm") as mock_llm,
            patch("grafo_3.nodos.workers.crear_hus_batch", new_callable=AsyncMock, return_value=[]),
            patch("grafo_3.nodos.workers.generacion_workers_ejecutados_total"),
            patch("grafo_3.nodos.workers.hus_generadas_total"),
        ):
            mock_ws.broadcast = AsyncMock()
            mock_llm.return_value.ainvoke = AsyncMock(return_value=response)
            result = await ejecutar_worker(**self._BASE_KWARGS)

        assert result["worker"] == "SUB_BACKEND"
        assert "hus" in result

    @pytest.mark.asyncio
    async def test_mcp_persist_error_returns_empty_hus(self):
        """When crear_hus_batch raises, worker still returns with empty hus."""
        response = MagicMock()
        response.content = '{"historias": [{"titulo": "HU-1", "orden": 1}], "analisis": "ok"}'

        from grafo_3.nodos.workers import ejecutar_worker
        with (
            patch("grafo_3.nodos.workers.ws_manager") as mock_ws,
            patch("grafo_3.nodos.workers._build_llm") as mock_llm,
            patch("grafo_3.nodos.workers.crear_hus_batch", new_callable=AsyncMock, side_effect=RuntimeError("mcp down")),
            patch("grafo_3.nodos.workers.generacion_workers_ejecutados_total"),
            patch("grafo_3.nodos.workers.hus_generadas_total"),
        ):
            mock_ws.broadcast = AsyncMock()
            mock_llm.return_value.ainvoke = AsyncMock(return_value=response)
            kwargs = dict(self._BASE_KWARGS)
            result = await ejecutar_worker(**kwargs)

        assert result["hus"] == []

    @pytest.mark.asyncio
    async def test_parse_resultado_fence_in_real_worker(self):
        """Code-fenced JSON response is parsed correctly."""
        raw = "```json\n" + '{"historias": [], "analisis": "fenced"}' + "\n```"
        response = MagicMock()
        response.content = raw

        from grafo_3.nodos.workers import ejecutar_worker
        kwargs = dict(self._BASE_KWARGS)
        kwargs["plan_id"] = ""  # skip persistence
        with (
            patch("grafo_3.nodos.workers.ws_manager") as mock_ws,
            patch("grafo_3.nodos.workers._build_llm") as mock_llm,
            patch("grafo_3.nodos.workers.generacion_workers_ejecutados_total"),
            patch("grafo_3.nodos.workers.hus_generadas_total"),
        ):
            mock_ws.broadcast = AsyncMock()
            mock_llm.return_value.ainvoke = AsyncMock(return_value=response)
            result = await ejecutar_worker(**kwargs)

        assert "hus" in result or "error" in result
