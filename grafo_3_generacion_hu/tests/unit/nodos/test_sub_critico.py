"""Unit tests for grafo_3.nodos.sub_critico."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _estado(**kwargs) -> dict:
    base = {
        "feature_id": "feat-1",
        "ronda_actual": 1,
        "plan_desarrollo": {"componentes": []},
        "hus_generadas": [],
        "gi_final": {},
        "gi_borrador": {},
        "aportes_ronda": [],
        "rondas_sin_progreso": 0,
        "items_abiertos": [],
    }
    base.update(kwargs)
    return base


VALID_RESULT = json.dumps({
    "itemsAbiertos": [],
    "itemsCerrados": ["item-1"],
    "completitudTotal": True,
    "workersConItemsAbiertos": [],
    "analisis": "Todo cubierto",
})


def _make_llm_response(content: str):
    resp = MagicMock()
    resp.content = content
    return resp


class TestSubCritico:
    @pytest.mark.asyncio
    async def test_completitud_alcanzada(self):
        with (
            patch("grafo_3.nodos.sub_critico.ws_manager") as mock_ws,
            patch("grafo_3.nodos.sub_critico._build_llm") as mock_build,
            patch("grafo_3.nodos.sub_critico.get_settings") as mock_settings,
            patch("grafo_3.nodos.sub_critico.subcritico_items_abiertos") as mock_metric,
        ):
            mock_ws.broadcast = AsyncMock()
            settings = MagicMock()
            settings.max_rondas_total = 5
            settings.min_rondas_antes_cierre = 1
            mock_settings.return_value = settings
            mock_metric.labels.return_value.observe = MagicMock()

            llm = MagicMock()
            llm.ainvoke = AsyncMock(return_value=_make_llm_response(VALID_RESULT))
            mock_build.return_value = llm

            from grafo_3.nodos.sub_critico import sub_critico
            result = await sub_critico(_estado())

        assert result["completitud_alcanzada"] is True
        assert result["items_abiertos"] == []

    @pytest.mark.asyncio
    async def test_items_abiertos_returned(self):
        payload = json.dumps({
            "itemsAbiertos": ["item-A"],
            "itemsCerrados": [],
            "completitudTotal": False,
            "workersConItemsAbiertos": ["SUB_BACKEND"],
            "analisis": "Falta cobertura",
        })
        with (
            patch("grafo_3.nodos.sub_critico.ws_manager") as mock_ws,
            patch("grafo_3.nodos.sub_critico._build_llm") as mock_build,
            patch("grafo_3.nodos.sub_critico.get_settings") as mock_settings,
            patch("grafo_3.nodos.sub_critico.subcritico_items_abiertos") as mock_metric,
        ):
            mock_ws.broadcast = AsyncMock()
            settings = MagicMock()
            settings.max_rondas_total = 5
            settings.min_rondas_antes_cierre = 1
            mock_settings.return_value = settings
            mock_metric.labels.return_value.observe = MagicMock()

            llm = MagicMock()
            llm.ainvoke = AsyncMock(return_value=_make_llm_response(payload))
            mock_build.return_value = llm

            from grafo_3.nodos.sub_critico import sub_critico
            result = await sub_critico(_estado())

        assert result["completitud_alcanzada"] is False
        assert "SUB_BACKEND" in result["workers_con_items_abiertos"]

    @pytest.mark.asyncio
    async def test_fallback_on_llm_error(self):
        with (
            patch("grafo_3.nodos.sub_critico.ws_manager") as mock_ws,
            patch("grafo_3.nodos.sub_critico._build_llm") as mock_build,
            patch("grafo_3.nodos.sub_critico.get_settings") as mock_settings,
        ):
            mock_ws.broadcast = AsyncMock()
            settings = MagicMock()
            settings.max_rondas_total = 5
            settings.min_rondas_antes_cierre = 1
            mock_settings.return_value = settings

            llm = MagicMock()
            llm.ainvoke = AsyncMock(side_effect=RuntimeError("LLM down"))
            mock_build.return_value = llm

            from grafo_3.nodos.sub_critico import sub_critico
            result = await sub_critico(_estado())

        assert result["completitud_alcanzada"] is False
        assert result["rondas_sin_progreso"] == 1

    def test_parse_resultado_bad_json(self):
        from grafo_3.nodos.sub_critico import _parse_resultado
        log = MagicMock()
        result = _parse_resultado("not json", log)
        assert result["completitudTotal"] is False
        assert "itemsAbiertos" in result


class TestRoutingSubCritico:
    def test_routes_to_persistir_hus_when_complete(self):
        with patch("grafo_3.nodos.sub_critico.get_settings") as mock_settings:
            settings = MagicMock()
            settings.min_rondas_antes_cierre = 1
            settings.max_rondas_total = 5
            mock_settings.return_value = settings

            from grafo_3.nodos.sub_critico import routing_sub_critico
            estado = {"completitud_alcanzada": True, "ronda_actual": 2}
            assert routing_sub_critico(estado) == "persistir_hus"

    def test_routes_to_persistir_hus_when_limit_reached(self):
        with patch("grafo_3.nodos.sub_critico.get_settings") as mock_settings:
            settings = MagicMock()
            settings.min_rondas_antes_cierre = 1
            settings.max_rondas_total = 3
            mock_settings.return_value = settings

            from grafo_3.nodos.sub_critico import routing_sub_critico
            estado = {"completitud_alcanzada": False, "ronda_actual": 3}
            assert routing_sub_critico(estado) == "persistir_hus"

    def test_routes_to_workers_when_incomplete(self):
        with patch("grafo_3.nodos.sub_critico.get_settings") as mock_settings:
            settings = MagicMock()
            settings.min_rondas_antes_cierre = 2
            settings.max_rondas_total = 5
            mock_settings.return_value = settings

            from grafo_3.nodos.sub_critico import routing_sub_critico
            estado = {"completitud_alcanzada": False, "ronda_actual": 1}
            assert routing_sub_critico(estado) == "ejecutar_workers_paralelo"
