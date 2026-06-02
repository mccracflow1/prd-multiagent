"""Unit tests for grafo_1.herramientas.mcp_sesion."""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


def _make_tracer():
    tracer = MagicMock()
    span = MagicMock()
    tracer.start_as_current_span.return_value.__enter__ = MagicMock(return_value=span)
    tracer.start_as_current_span.return_value.__exit__ = MagicMock(return_value=False)
    return tracer


@pytest.mark.asyncio
async def test_crear_sesion_elicitacion_returns_id():
    from grafo_1.herramientas.mcp_sesion import crear_sesion_elicitacion

    with patch("grafo_1.herramientas.mcp_sesion.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_sesion.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value={"id": "ses-123"})
        result = await crear_sesion_elicitacion("feat-1")

    assert result == "ses-123"


@pytest.mark.asyncio
async def test_crear_sesion_elicitacion_raises_on_error():
    from grafo_1.herramientas.mcp_sesion import crear_sesion_elicitacion

    with patch("grafo_1.herramientas.mcp_sesion.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_sesion.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(side_effect=RuntimeError("mcp fail"))
        with pytest.raises(RuntimeError):
            await crear_sesion_elicitacion("feat-1")


@pytest.mark.asyncio
async def test_escribir_tanda_preguntas_groups_by_worker():
    from grafo_1.herramientas.mcp_sesion import escribir_tanda_preguntas

    preguntas = [
        {"id": "p1", "worker": "SUB_FUNCIONAL", "texto": "¿Qué?"},
        {"id": "p2", "worker": "SUB_UX", "texto": "¿Cómo?"},
        {"id": "p3", "worker": "SUB_FUNCIONAL", "texto": "¿Cuándo?"},
    ]
    with patch("grafo_1.herramientas.mcp_sesion.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_sesion.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value={"id": "tanda-1"})
        result = await escribir_tanda_preguntas("feat-1", "ses-1", 1, preguntas)

    assert result == "tanda-1"
    call_args = mc.call_tool.call_args[1]
    ppw = call_args["arguments"]["preguntas_por_worker"]
    assert len(ppw["SUB_FUNCIONAL"]) == 2
    assert len(ppw["SUB_UX"]) == 1


@pytest.mark.asyncio
async def test_registrar_respuesta_po_maps_all_questions():
    from grafo_1.herramientas.mcp_sesion import registrar_respuesta_po

    preguntas = [{"id": "q1"}, {"id": "q2"}]
    with patch("grafo_1.herramientas.mcp_sesion.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_sesion.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value={"id": "resp-1"})
        result = await registrar_respuesta_po("tanda-1", "actor-1", "respuesta libre", preguntas)

    assert result == "resp-1"
    call_args = mc.call_tool.call_args[1]
    respuestas = call_args["arguments"]["respuestas"]
    assert "q1" in respuestas and "q2" in respuestas
    assert respuestas["q1"] == "respuesta libre"


@pytest.mark.asyncio
async def test_registrar_respuesta_po_returns_none_on_error():
    from grafo_1.herramientas.mcp_sesion import registrar_respuesta_po

    with patch("grafo_1.herramientas.mcp_sesion.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_sesion.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(side_effect=RuntimeError("mcp fail"))
        result = await registrar_respuesta_po("t-1", "a-1", "resp", [])

    assert result is None


@pytest.mark.asyncio
async def test_upsert_plan_activacion_calls_contexto_upsert():
    from grafo_1.herramientas.mcp_sesion import upsert_plan_activacion

    plan = [{"worker": "SUB_FUNCIONAL", "estado": "ACTIVO"}]
    with patch("grafo_1.herramientas.mcp_sesion.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_sesion.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value={})
        await upsert_plan_activacion("feat-1", plan)

    call_args = mc.call_tool.call_args[1]
    assert call_args["tool_name"] == "contexto_upsert"
    assert "plan_activacion" in call_args["arguments"]["contenido"]


@pytest.mark.asyncio
async def test_actualizar_aportes_tanda_silent_on_error():
    from grafo_1.herramientas.mcp_sesion import actualizar_aportes_tanda

    with patch("grafo_1.herramientas.mcp_sesion.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_sesion.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(side_effect=RuntimeError("mcp fail"))
        # Should NOT raise
        await actualizar_aportes_tanda("tanda-1", {"workers": []})


@pytest.mark.asyncio
async def test_leer_sesion_activa_returns_none_on_error():
    from grafo_1.herramientas.mcp_sesion import leer_sesion_activa

    with patch("grafo_1.herramientas.mcp_sesion.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_sesion.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(side_effect=RuntimeError("mcp fail"))
        result = await leer_sesion_activa("feat-1")

    assert result is None


@pytest.mark.asyncio
async def test_leer_tandas_returns_list():
    from grafo_1.herramientas.mcp_sesion import leer_tandas

    with patch("grafo_1.herramientas.mcp_sesion.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_sesion.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(return_value=[{"id": "t1"}])
        result = await leer_tandas("ses-1")

    assert result == [{"id": "t1"}]


@pytest.mark.asyncio
async def test_leer_tandas_returns_empty_on_error():
    from grafo_1.herramientas.mcp_sesion import leer_tandas

    with patch("grafo_1.herramientas.mcp_sesion.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_sesion.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(side_effect=RuntimeError("mcp fail"))
        result = await leer_tandas("ses-1")

    assert result == []


@pytest.mark.asyncio
async def test_registrar_cierre_sesion_silent_on_error():
    from grafo_1.herramientas.mcp_sesion import registrar_cierre_sesion

    with patch("grafo_1.herramientas.mcp_sesion.mcp_client") as mc, \
         patch("grafo_1.herramientas.mcp_sesion.get_tracer", return_value=_make_tracer()):
        mc.call_tool = AsyncMock(side_effect=RuntimeError("mcp fail"))
        # Should NOT raise
        await registrar_cierre_sesion("ses-1", {"summary": "done"})
