"""Unit tests for grafo_1.nodos.workers."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_1.nodos.workers import _parse_aporte, ejecutar_worker, ejecutar_workers_paralelo


# ---------------------------------------------------------------------------
# _parse_aporte
# ---------------------------------------------------------------------------

class TestParseAporte:
    def _log(self):
        m = MagicMock()
        m.warning = MagicMock()
        return m

    def test_valid_json(self):
        data = {"worker": "SUB_FUNCIONAL", "aportes": {}, "itemsNuevos": []}
        result = _parse_aporte(json.dumps(data), "SUB_FUNCIONAL", 1, self._log())
        assert result["worker"] == "SUB_FUNCIONAL"

    def test_strips_markdown_fence(self):
        data = {"aportes": {}}
        raw = f"```json\n{json.dumps(data)}\n```"
        result = _parse_aporte(raw, "SUB_UX", 1, self._log())
        assert result == {"aportes": {}}

    def test_invalid_json_returns_error_dict(self):
        result = _parse_aporte("NOT JSON", "SUB_DATOS", 1, self._log())
        assert result["worker"] == "SUB_DATOS"
        assert len(result["itemsNuevos"]) > 0


# ---------------------------------------------------------------------------
# ejecutar_worker
# ---------------------------------------------------------------------------

WORKER_OUTPUT = {
    "worker": "SUB_FUNCIONAL",
    "ronda": 1,
    "aportes": {"reglasNegocio": []},
    "itemsNuevos": [],
    "itemsCerrados": [],
    "analisis": "Sin observaciones",
}


class TestEjecutarWorker:
    @pytest.mark.asyncio
    async def test_happy_path_returns_aporte(self):
        with (
            patch("grafo_1.nodos.workers._build_llm") as mock_builder,
            patch("grafo_1.nodos.workers.ws_manager") as mock_ws,
        ):
            llm = AsyncMock()
            llm.ainvoke = AsyncMock(return_value=MagicMock(content=json.dumps(WORKER_OUTPUT)))
            mock_builder.return_value = llm
            mock_ws.broadcast = AsyncMock()

            result = await ejecutar_worker(
                worker_name="SUB_FUNCIONAL",
                feature_id="feat-w",
                ronda=1,
                contexto_acumulado={},
                items_abiertos_del_worker=[],
                adrs=[],
            )

        assert result["worker"] == "SUB_FUNCIONAL"
        mock_ws.broadcast.assert_awaited()

    @pytest.mark.asyncio
    async def test_unknown_worker_returns_error(self):
        result = await ejecutar_worker(
            worker_name="SUB_INEXISTENTE",
            feature_id="feat-w",
            ronda=1,
            contexto_acumulado={},
            items_abiertos_del_worker=[],
            adrs=[],
        )
        assert "error" in result

    @pytest.mark.asyncio
    async def test_llm_exception_returns_error_dict(self):
        with (
            patch("grafo_1.nodos.workers._build_llm") as mock_builder,
            patch("grafo_1.nodos.workers.ws_manager") as mock_ws,
        ):
            llm = AsyncMock()
            llm.ainvoke = AsyncMock(side_effect=RuntimeError("LLM fail"))
            mock_builder.return_value = llm
            mock_ws.broadcast = AsyncMock()

            result = await ejecutar_worker(
                worker_name="SUB_UX",
                feature_id="feat-w",
                ronda=2,
                contexto_acumulado={},
                items_abiertos_del_worker=[],
                adrs=[],
            )

        assert result["worker"] == "SUB_UX"
        assert "error" in result

    @pytest.mark.asyncio
    async def test_includes_respuesta_po_in_content(self):
        """When respuesta_po is provided, it must appear in the LLM input (HumanMessage)."""
        from langchain_core.messages import HumanMessage as HM

        respuesta_po = {
            "tipo": "RESPUESTA_TANDA",
            "payload": {
                "respuesta": "3 intentos",
                "preguntas_tanda": [{"id": "q1", "texto": "¿Cuántos intentos?"}],
            },
        }
        captured_messages = []

        async def _fake_ainvoke(messages):
            captured_messages.extend(messages)
            return MagicMock(content=json.dumps(WORKER_OUTPUT))

        with (
            patch("grafo_1.nodos.workers._build_llm") as mock_builder,
            patch("grafo_1.nodos.workers.ws_manager") as mock_ws,
        ):
            llm = AsyncMock()
            llm.ainvoke = _fake_ainvoke
            mock_builder.return_value = llm
            mock_ws.broadcast = AsyncMock()

            await ejecutar_worker(
                worker_name="SUB_FUNCIONAL",
                feature_id="feat-w",
                ronda=2,
                contexto_acumulado={},
                items_abiertos_del_worker=[],
                adrs=[],
                respuesta_po=respuesta_po,
            )

        # Find the HumanMessage (second message in the list)
        human_msg = next(m for m in captured_messages if isinstance(m, HM))
        assert "3 intentos" in human_msg.content


# ---------------------------------------------------------------------------
# ejecutar_workers_paralelo
# ---------------------------------------------------------------------------

class TestEjecutarWorkersParalelo:
    def _make_estado(self, **overrides):
        base = {
            "feature_id": "feat-par",
            "ronda_actual": 0,
            "workers_activos": ["SUB_FUNCIONAL", "SUB_UX"],
            "workers_con_items_abiertos": [],
            "items_abiertos": [],
            "contexto_acumulado": {},
            "adrs_contexto": [],
            "se_diag": None,
            "se_comp": None,
            "respuesta_po": None,
            "preguntas_delegadas": {},
        }
        base.update(overrides)
        return base

    @pytest.mark.asyncio
    async def test_ronda_1_executes_all_workers(self):
        estado = self._make_estado()
        aporte = {"worker": "SUB_FUNCIONAL", "aportes": {}, "itemsNuevos": [], "itemsCerrados": []}

        with (
            patch("grafo_1.nodos.workers.ejecutar_worker", new_callable=AsyncMock, return_value=aporte) as mock_ew,
            patch("grafo_1.observabilidad.metricas.elicitacion_rondas_total") as mock_rondas,
            patch("grafo_1.observabilidad.metricas.elicitacion_workers_ejecutados_total") as mock_workers_metric,
        ):
            mock_rondas.labels.return_value.inc = MagicMock()
            mock_workers_metric.labels.return_value.inc = MagicMock()

            result = await ejecutar_workers_paralelo(estado)

        assert result["ronda_actual"] == 1
        assert len(result["aportes_ronda"]) == 2
        assert result["preguntas_delegadas"] == {}
        assert mock_ew.await_count == 2

    @pytest.mark.asyncio
    async def test_ronda_2_executes_only_workers_with_items(self):
        estado = self._make_estado(
            ronda_actual=1,
            workers_con_items_abiertos=["SUB_UX"],
        )
        aporte = {"worker": "SUB_UX", "aportes": {}, "itemsNuevos": [], "itemsCerrados": []}

        with (
            patch("grafo_1.nodos.workers.ejecutar_worker", new_callable=AsyncMock, return_value=aporte) as mock_ew,
            patch("grafo_1.observabilidad.metricas.elicitacion_rondas_total") as mock_rondas,
            patch("grafo_1.observabilidad.metricas.elicitacion_workers_ejecutados_total") as mock_workers_metric,
        ):
            mock_rondas.labels.return_value.inc = MagicMock()
            mock_workers_metric.labels.return_value.inc = MagicMock()

            result = await ejecutar_workers_paralelo(estado)

        assert result["ronda_actual"] == 2
        assert mock_ew.await_count == 1

    @pytest.mark.asyncio
    async def test_increments_metrics(self):
        estado = self._make_estado()
        aporte = {"aportes": {}, "itemsNuevos": [], "itemsCerrados": []}

        with (
            patch("grafo_1.nodos.workers.ejecutar_worker", new_callable=AsyncMock, return_value=aporte),
            patch("grafo_1.observabilidad.metricas.elicitacion_rondas_total") as mock_rondas,
            patch("grafo_1.observabilidad.metricas.elicitacion_workers_ejecutados_total") as mock_workers_metric,
        ):
            inc_rondas = MagicMock()
            mock_rondas.labels.return_value.inc = inc_rondas
            mock_workers_metric.labels.return_value.inc = MagicMock()

            await ejecutar_workers_paralelo(estado)

        inc_rondas.assert_called_once()
