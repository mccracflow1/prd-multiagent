"""Unit tests for grafo_1.nodos.evaluar_alcance."""
from __future__ import annotations

import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from grafo_1.estado import estado_inicial


def _mock_llm_response(content: str):
    response = MagicMock()
    response.content = content
    llm = AsyncMock()
    llm.ainvoke = AsyncMock(return_value=response)
    return llm


def _patch_ws():
    return patch("grafo_1.nodos.evaluar_alcance.ws_manager")


PLAN_JSON = json.dumps({
    "featureId": "feat-1",
    "planActivacion": [{"worker": "SUB_FUNCIONAL", "estado": "ACTIVO", "justificacion": "ok"}],
    "workersActivos": ["SUB_FUNCIONAL"],
    "ronda": 0,
})


@pytest.mark.asyncio
async def test_evaluar_alcance_happy_path():
    from grafo_1.nodos.evaluar_alcance import evaluar_alcance

    estado = estado_inicial("feat-1")
    estado["se_diag"] = {"titulo": "X"}  # type: ignore[index]
    estado["se_comp"] = {"comp": "Y"}  # type: ignore[index]

    with patch("grafo_1.nodos.evaluar_alcance._build_llm", return_value=_mock_llm_response(PLAN_JSON)), \
         patch("grafo_1.nodos.evaluar_alcance.upsert_plan_activacion", new_callable=AsyncMock), \
         _patch_ws() as mws:
        mws.broadcast = AsyncMock()
        result = await evaluar_alcance(estado)

    assert result["fase_actual"] == "LOOP"
    assert result["workers_activos"] == ["SUB_FUNCIONAL"]
    assert result["ronda_actual"] == 0


@pytest.mark.asyncio
async def test_evaluar_alcance_skips_when_error_state():
    from grafo_1.nodos.evaluar_alcance import evaluar_alcance

    estado = estado_inicial("feat-1")
    estado["fase_actual"] = "ERROR"  # type: ignore[index]

    result = await evaluar_alcance(estado)
    assert result == {}


@pytest.mark.asyncio
async def test_evaluar_alcance_fallback_on_json_parse_error():
    from grafo_1.nodos.evaluar_alcance import evaluar_alcance

    estado = estado_inicial("feat-1")
    estado["se_diag"] = {}  # type: ignore[index]
    estado["se_comp"] = {}  # type: ignore[index]

    with patch("grafo_1.nodos.evaluar_alcance._build_llm", return_value=_mock_llm_response("NOT JSON")), \
         patch("grafo_1.nodos.evaluar_alcance.upsert_plan_activacion", new_callable=AsyncMock), \
         _patch_ws() as mws:
        mws.broadcast = AsyncMock()
        result = await evaluar_alcance(estado)

    # Fallback activates all 8 workers
    assert len(result["workers_activos"]) == 8


@pytest.mark.asyncio
async def test_evaluar_alcance_error_on_llm_exception():
    from grafo_1.nodos.evaluar_alcance import evaluar_alcance

    estado = estado_inicial("feat-1")
    llm = AsyncMock()
    llm.ainvoke = AsyncMock(side_effect=RuntimeError("LLM down"))

    with patch("grafo_1.nodos.evaluar_alcance._build_llm", return_value=llm), \
         _patch_ws() as mws:
        mws.broadcast = AsyncMock()
        result = await evaluar_alcance(estado)

    assert result["fase_actual"] == "ERROR"
    assert "LLM down" in result["error_mensaje"]


@pytest.mark.asyncio
async def test_parse_plan_strips_markdown_fence():
    from grafo_1.nodos.evaluar_alcance import _parse_plan
    import structlog
    log = structlog.get_logger()
    raw = "```json\n" + PLAN_JSON + "\n```"
    plan = _parse_plan(raw, "feat-1", log)
    assert plan["featureId"] == "feat-1"
