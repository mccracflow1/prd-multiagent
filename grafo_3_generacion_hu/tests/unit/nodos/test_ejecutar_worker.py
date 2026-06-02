"""Unit tests for grafo_3.nodos.workers — ejecutar_worker."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _make_llm_response(content: str):
    resp = MagicMock()
    resp.content = content
    return resp


VALID_HISTORIAS = json.dumps({
    "historias": [
        {"titulo": "HU-1", "descripcion": "desc", "criterios": []},
    ],
    "analisis": "todo bien",
})


class TestEjecutarWorker:
    @pytest.mark.asyncio
    async def test_happy_path_creates_batch(self):
        hus_creadas = [{"id": "hu-1", "titulo": "HU-1"}]
        with (
            patch("grafo_3.nodos.workers.ws_manager") as mock_ws,
            patch("grafo_3.nodos.workers._build_llm") as mock_build,
            patch("grafo_3.nodos.workers.crear_hus_batch", new_callable=AsyncMock, return_value=hus_creadas),
            patch("grafo_3.nodos.workers.generacion_workers_ejecutados_total") as mock_w_metric,
            patch("grafo_3.nodos.workers.hus_generadas_total") as mock_hu_metric,
        ):
            mock_ws.broadcast = AsyncMock()
            mock_w_metric.labels.return_value.inc = MagicMock()
            mock_hu_metric.labels.return_value.inc = MagicMock()

            llm = MagicMock()
            llm.ainvoke = AsyncMock(return_value=_make_llm_response(VALID_HISTORIAS))
            mock_build.return_value = llm

            from grafo_3.nodos.workers import ejecutar_worker
            result = await ejecutar_worker(
                worker_name="SUB_BACKEND",
                feature_id="feat-1",
                plan_id="plan-1",
                ronda=1,
                componente={"nombre": "Backend", "descripcion": "API", "hus_estimadas": 1},
                gi_final={"key": "val"},
                gi_borrador={},
                adrs=[],
                hus_previas=[],
                hus_en_iteracion=[],
                comentarios_po={},
            )

        assert result["worker"] == "SUB_BACKEND"
        assert len(result["hus"]) == 1

    @pytest.mark.asyncio
    async def test_returns_error_dict_when_worker_prompt_missing(self):
        with patch("grafo_3.nodos.workers.ws_manager") as mock_ws:
            mock_ws.broadcast = AsyncMock()
            from grafo_3.nodos.workers import ejecutar_worker
            result = await ejecutar_worker(
                worker_name="SUB_DESCONOCIDO",
                feature_id="feat-1",
                plan_id="plan-1",
                ronda=1,
                componente={"nombre": "X", "descripcion": "", "hus_estimadas": 1},
                gi_final={},
                gi_borrador={},
                adrs=[],
                hus_previas=[],
                hus_en_iteracion=[],
                comentarios_po={},
            )

        assert "error" in result
        assert result["historias"] == []

    @pytest.mark.asyncio
    async def test_returns_error_dict_on_llm_exception(self):
        with (
            patch("grafo_3.nodos.workers.ws_manager") as mock_ws,
            patch("grafo_3.nodos.workers._build_llm") as mock_build,
        ):
            mock_ws.broadcast = AsyncMock()
            llm = MagicMock()
            llm.ainvoke = AsyncMock(side_effect=RuntimeError("LLM down"))
            mock_build.return_value = llm

            from grafo_3.nodos.workers import ejecutar_worker
            result = await ejecutar_worker(
                worker_name="SUB_BACKEND",
                feature_id="feat-1",
                plan_id="plan-1",
                ronda=1,
                componente={"nombre": "Backend", "descripcion": "", "hus_estimadas": 1},
                gi_final={},
                gi_borrador={},
                adrs=[],
                hus_previas=[],
                hus_en_iteracion=[],
                comentarios_po={},
            )

        assert "error" in result
        assert result["hus"] == []

    @pytest.mark.asyncio
    async def test_skips_mcp_when_no_plan_id(self):
        with (
            patch("grafo_3.nodos.workers.ws_manager") as mock_ws,
            patch("grafo_3.nodos.workers._build_llm") as mock_build,
            patch("grafo_3.nodos.workers.crear_hus_batch", new_callable=AsyncMock) as mock_batch,
            patch("grafo_3.nodos.workers.generacion_workers_ejecutados_total") as mock_w_metric,
            patch("grafo_3.nodos.workers.hus_generadas_total") as mock_hu_metric,
        ):
            mock_ws.broadcast = AsyncMock()
            mock_w_metric.labels.return_value.inc = MagicMock()
            mock_hu_metric.labels.return_value.inc = MagicMock()
            llm = MagicMock()
            llm.ainvoke = AsyncMock(return_value=_make_llm_response(VALID_HISTORIAS))
            mock_build.return_value = llm

            from grafo_3.nodos.workers import ejecutar_worker
            result = await ejecutar_worker(
                worker_name="SUB_BACKEND",
                feature_id="feat-1",
                plan_id="",  # no plan_id
                ronda=1,
                componente={"nombre": "Backend", "descripcion": "", "hus_estimadas": 1},
                gi_final={},
                gi_borrador={},
                adrs=[],
                hus_previas=[],
                hus_en_iteracion=[],
                comentarios_po={},
            )

        mock_batch.assert_not_called()
        assert result["hus"] == []
