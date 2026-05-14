"""Unit tests for grafo_3.nodos.generar_plan_hu."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _estado(**kwargs) -> dict:
    base = {
        "feature_id": "feat-1",
        "gi_final": {"titulo": "GI"},
        "gi_borrador": {},
        "adrs_contexto": [],
        "ajustes_plan_po": None,
    }
    base.update(kwargs)
    return base


def _make_llm_response(content: str):
    resp = MagicMock()
    resp.content = content
    return resp


VALID_PLAN_JSON = json.dumps({
    "objetivos": ["obj1"],
    "componentes": [
        {"nombre": "Backend", "worker": "SUB_BACKEND", "hus_estimadas": 3, "areas_funcionales": []},
    ],
    "total_hus_estimadas": 3,
})


class TestGenerarPlanHu:
    @pytest.mark.asyncio
    async def test_happy_path_returns_plan(self):
        with (
            patch("grafo_3.nodos.generar_plan_hu.ws_manager") as mock_ws,
            patch("grafo_3.nodos.generar_plan_hu._build_llm") as mock_build,
        ):
            mock_ws.broadcast = AsyncMock()
            llm = MagicMock()
            llm.ainvoke = AsyncMock(return_value=_make_llm_response(VALID_PLAN_JSON))
            mock_build.return_value = llm

            from grafo_3.nodos.generar_plan_hu import generar_plan_hu
            result = await generar_plan_hu(_estado())

        assert result["fase_actual"] == "PLANIFICANDO"
        assert "plan_desarrollo" in result
        assert result["total_hus_estimadas"] == 3
        assert "SUB_BACKEND" in result["workers_activos"]

    @pytest.mark.asyncio
    async def test_appends_feedback_when_ajustes_po(self):
        with (
            patch("grafo_3.nodos.generar_plan_hu.ws_manager") as mock_ws,
            patch("grafo_3.nodos.generar_plan_hu._build_llm") as mock_build,
        ):
            mock_ws.broadcast = AsyncMock()
            llm = MagicMock()
            llm.ainvoke = AsyncMock(return_value=_make_llm_response(VALID_PLAN_JSON))
            mock_build.return_value = llm

            from grafo_3.nodos.generar_plan_hu import generar_plan_hu
            result = await generar_plan_hu(_estado(ajustes_plan_po="Agregar componente de seguridad"))

        # ajustes consumed
        assert result["ajustes_plan_po"] is None

    @pytest.mark.asyncio
    async def test_fallback_plan_on_llm_error(self):
        with (
            patch("grafo_3.nodos.generar_plan_hu.ws_manager") as mock_ws,
            patch("grafo_3.nodos.generar_plan_hu._build_llm") as mock_build,
        ):
            mock_ws.broadcast = AsyncMock()
            llm = MagicMock()
            llm.ainvoke = AsyncMock(side_effect=RuntimeError("LLM down"))
            mock_build.return_value = llm

            from grafo_3.nodos.generar_plan_hu import generar_plan_hu
            result = await generar_plan_hu(_estado())

        assert result["fase_actual"] == "PLANIFICANDO"
        assert result["total_hus_estimadas"] == 7

    @pytest.mark.asyncio
    async def test_parse_plan_strips_markdown_fence(self):
        fenced = f"```json\n{VALID_PLAN_JSON}\n```"
        with (
            patch("grafo_3.nodos.generar_plan_hu.ws_manager") as mock_ws,
            patch("grafo_3.nodos.generar_plan_hu._build_llm") as mock_build,
        ):
            mock_ws.broadcast = AsyncMock()
            llm = MagicMock()
            llm.ainvoke = AsyncMock(return_value=_make_llm_response(fenced))
            mock_build.return_value = llm

            from grafo_3.nodos.generar_plan_hu import generar_plan_hu
            result = await generar_plan_hu(_estado())

        assert result["total_hus_estimadas"] == 3

    @pytest.mark.asyncio
    async def test_parse_plan_returns_empty_on_bad_json(self):
        from grafo_3.nodos.generar_plan_hu import _parse_plan
        log = MagicMock()
        result = _parse_plan("not json at all", "feat-1", log)
        assert result["componentes"] == []
        assert result["total_hus_estimadas"] == 0
