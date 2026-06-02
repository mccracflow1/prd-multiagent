"""Unit tests for grafo_1.nodos.sub_critico."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_1.nodos.sub_critico import _parse_resultado, routing_sub_critico, sub_critico


def _make_estado(**overrides):
    base = {
        "feature_id": "feat-sub",
        "ronda_actual": 1,
        "workers_activos": ["SUB_FUNCIONAL"],
        "plan_activacion": [],
        "contexto_acumulado": {},
        "aportes_ronda": [],
        "rondas_sin_progreso": 0,
        "items_abiertos": [],
        "tanda_id": "",
    }
    base.update(overrides)
    return base


def _llm_response(content: str):
    mock = MagicMock()
    mock.content = content
    return mock


LLM_RESULT = {
    "itemsAbiertos": ["item-A"],
    "itemsCerrados": [],
    "completitudTotal": False,
    "workersConItemsAbiertos": ["SUB_FUNCIONAL"],
    "preguntasPO": [{"id": "q1", "worker": "TODOS", "itemAbierto": "item-A", "texto": "¿Cuál es el bloqueo?"}],
    "respuestasInternas": [],
    "preguntasParaWorkers": {},
    "analisis": "Falta información sobre item-A",
}


# ---------------------------------------------------------------------------
# _parse_resultado
# ---------------------------------------------------------------------------

class TestParseResultado:
    def _log(self):
        m = MagicMock()
        m.warning = MagicMock()
        return m

    def test_valid_json(self):
        raw = json.dumps(LLM_RESULT)
        result = _parse_resultado(raw, self._log())
        assert result["completitudTotal"] is False
        assert result["itemsAbiertos"] == ["item-A"]

    def test_strips_markdown_fence(self):
        raw = f"```json\n{json.dumps(LLM_RESULT)}\n```"
        result = _parse_resultado(raw, self._log())
        assert "itemsAbiertos" in result

    def test_invalid_json_returns_fallback_with_error(self):
        result = _parse_resultado("NOT JSON", self._log())
        assert result["completitudTotal"] is False
        assert len(result["itemsAbiertos"]) > 0


# ---------------------------------------------------------------------------
# sub_critico — happy path
# ---------------------------------------------------------------------------

class TestSubCriticoHappy:
    @pytest.mark.asyncio
    async def test_returns_items_and_preguntas(self):
        estado = _make_estado()

        with (
            patch("grafo_1.nodos.sub_critico._build_llm") as mock_builder,
            patch("grafo_1.nodos.sub_critico.ws_manager") as mock_ws,
            patch("grafo_1.nodos.sub_critico.actualizar_aportes_tanda", new_callable=AsyncMock),
            patch("grafo_1.nodos.sub_critico.get_settings") as mock_cfg,
            patch("grafo_1.nodos.sub_critico.subcritico_items_abiertos") as mock_metric,
        ):
            mock_cfg.return_value.max_rondas_sin_progreso = 3
            llm = AsyncMock()
            llm.ainvoke = AsyncMock(return_value=_llm_response(json.dumps(LLM_RESULT)))
            mock_builder.return_value = llm
            mock_ws.broadcast = AsyncMock()
            mock_metric.labels.return_value.observe = MagicMock()

            result = await sub_critico(estado)

        assert result["items_abiertos"] == ["item-A"]
        assert result["completitud_alcanzada"] is False
        assert isinstance(result["aportes_ronda"], list)

    @pytest.mark.asyncio
    async def test_updates_tanda_when_tanda_id_present(self):
        estado = _make_estado(tanda_id="tanda-5")

        with (
            patch("grafo_1.nodos.sub_critico._build_llm") as mock_builder,
            patch("grafo_1.nodos.sub_critico.ws_manager") as mock_ws,
            patch("grafo_1.nodos.sub_critico.actualizar_aportes_tanda", new_callable=AsyncMock) as mock_update,
            patch("grafo_1.nodos.sub_critico.get_settings") as mock_cfg,
            patch("grafo_1.nodos.sub_critico.subcritico_items_abiertos") as mock_metric,
        ):
            mock_cfg.return_value.max_rondas_sin_progreso = 3
            llm = AsyncMock()
            llm.ainvoke = AsyncMock(return_value=_llm_response(json.dumps(LLM_RESULT)))
            mock_builder.return_value = llm
            mock_ws.broadcast = AsyncMock()
            mock_metric.labels.return_value.observe = MagicMock()

            await sub_critico(estado)

        mock_update.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_detects_no_progress(self):
        # Same items open as previous round → rondas_sin_progreso increments
        estado = _make_estado(items_abiertos=["item-A"], rondas_sin_progreso=1)
        result_data = dict(LLM_RESULT)
        result_data["itemsCerrados"] = []

        with (
            patch("grafo_1.nodos.sub_critico._build_llm") as mock_builder,
            patch("grafo_1.nodos.sub_critico.ws_manager") as mock_ws,
            patch("grafo_1.nodos.sub_critico.actualizar_aportes_tanda", new_callable=AsyncMock),
            patch("grafo_1.nodos.sub_critico.get_settings") as mock_cfg,
            patch("grafo_1.nodos.sub_critico.subcritico_items_abiertos") as mock_metric,
        ):
            mock_cfg.return_value.max_rondas_sin_progreso = 3
            llm = AsyncMock()
            llm.ainvoke = AsyncMock(return_value=_llm_response(json.dumps(result_data)))
            mock_builder.return_value = llm
            mock_ws.broadcast = AsyncMock()
            mock_metric.labels.return_value.observe = MagicMock()

            result = await sub_critico(estado)

        assert result["rondas_sin_progreso"] == 2


# ---------------------------------------------------------------------------
# sub_critico — error fallback
# ---------------------------------------------------------------------------

class TestSubCriticoError:
    @pytest.mark.asyncio
    async def test_llm_exception_returns_empty_items(self):
        estado = _make_estado(rondas_sin_progreso=2)

        with (
            patch("grafo_1.nodos.sub_critico._build_llm") as mock_builder,
            patch("grafo_1.nodos.sub_critico.ws_manager") as mock_ws,
            patch("grafo_1.nodos.sub_critico.get_settings") as mock_cfg,
        ):
            mock_cfg.return_value.max_rondas_sin_progreso = 3
            llm = AsyncMock()
            llm.ainvoke = AsyncMock(side_effect=RuntimeError("LLM timeout"))
            mock_builder.return_value = llm
            mock_ws.broadcast = AsyncMock()

            result = await sub_critico(estado)

        assert result["items_abiertos"] == []
        assert result["completitud_alcanzada"] is False
        assert result["rondas_sin_progreso"] == 3  # incremented


# ---------------------------------------------------------------------------
# routing_sub_critico
# ---------------------------------------------------------------------------

class TestRoutingSubCritico:
    def test_completitud_alcanzada_goes_to_consolidar(self):
        estado = _make_estado(completitud_alcanzada=True)
        assert routing_sub_critico(estado) == "consolidar_gi"

    def test_preguntas_po_goes_to_persistir_tanda(self):
        estado = _make_estado(
            completitud_alcanzada=False,
            aportes_ronda=[{"sub_critico_preguntas": [{"id": "q1"}], "respuestas_internas": []}],
        )
        assert routing_sub_critico(estado) == "persistir_tanda"

    def test_no_preguntas_po_goes_to_workers(self):
        estado = _make_estado(
            completitud_alcanzada=False,
            aportes_ronda=[{"sub_critico_preguntas": [], "respuestas_internas": []}],
        )
        assert routing_sub_critico(estado) == "ejecutar_workers_paralelo"

    def test_empty_aportes_goes_to_workers(self):
        estado = _make_estado(completitud_alcanzada=False, aportes_ronda=[])
        assert routing_sub_critico(estado) == "ejecutar_workers_paralelo"
