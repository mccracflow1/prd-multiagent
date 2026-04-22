"""T045 — Integration test: PO abandonment during HITL.

Escenarios:
1. ABANDONO durante DIAGNOSTICO_REVISION → GRAFO_TERMINADO_SIN_ARTEFACTOS
2. ABANDONO durante COMPRENSION_REVISION → GRAFO_TERMINADO_SIN_ARTEFACTOS
3. En ambos casos: no artefactos escritos; /internal/ nunca llamado.

Nota: el test de abandono en DIAGNOSTICO_REVISION ya existe en
test_grafo_hitl_correcciones.py; este archivo agrega cobertura explícita
a T045 y especialmente al escenario de Fase 1 + verificación de /internal/.
"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

# ---------------------------------------------------------------------------
# Shared MCP mock
# ---------------------------------------------------------------------------

PROYECTO_ID = "proj-abandono-test"

MOCK_CONTEXTO = {
    "titulo_idea": "Sistema de alertas de inventario crítico",
    "descripcion_idea": (
        "Alertar automáticamente al equipo de compras cuando el stock de algún "
        "producto caiga por debajo del umbral mínimo definido por categoría."
    ),
    "proyecto_id": PROYECTO_ID,
    "lt_responsable_id": "lt-002",
}

_interrupt_call_count = 0
_interrupt_ids = [
    "cccccccc-cccc-cccc-cccc-cccccccccccc",
    "dddddddd-dddd-dddd-dddd-dddddddddddd",
]


async def _mock_call_tool(tool_name: str, arguments: dict | None = None) -> dict:
    global _interrupt_call_count
    if tool_name == "contexto_leer_feature":
        return MOCK_CONTEXTO
    if tool_name == "interrupt_hitl_crear":
        idx = min(_interrupt_call_count, len(_interrupt_ids) - 1)
        _interrupt_call_count += 1
        return {"interrupt_id": _interrupt_ids[idx]}
    if tool_name == "interrupt_hitl_leer_activo":
        return None
    if tool_name == "interrupt_hitl_marcar_respondido":
        return {"exitoso": True}
    if tool_name == "sesion_upsert_artefacto":
        return {"exitoso": True}
    return {}


# ---------------------------------------------------------------------------
# Test 1: ABANDONO en DIAGNOSTICO_REVISION
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_abandono_en_diagnostico_revision() -> None:
    """DIAGNOSTICO_LISTO → ABANDONO → GRAFO_TERMINADO_SIN_ARTEFACTOS.

    Verificaciones:
    - Emite GRAFO_TERMINADO_SIN_ARTEFACTOS (no GRAFO_COMPLETADO)
    - No emite COMPRENSION_LISTA (no avanza a Fase 1)
    - /internal/ nunca es llamado
    """
    global _interrupt_call_count
    _interrupt_call_count = 0

    feature_id = "feat-abandono-diag-045-001"

    from grafo_0.schemas import EvaluacionAlcance, SeDiag

    se_diag = SeDiag(
        feature_id=feature_id,
        vaciosDetectados=[],
        supuestosImplicitos=[],
        contradiccionesDetectadas=[],
        evaluacionAlcance=EvaluacionAlcance(tipo="FEATURE", justificacion="Alcance bien delimitado"),
        conflictosADR=[],
    )

    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value.ainvoke = AsyncMock(return_value=se_diag)

    señalizar_llamado = False

    async def _mock_señalizar(fid: str) -> None:
        nonlocal señalizar_llamado
        señalizar_llamado = True

    with (
        patch(
            "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
            new_callable=AsyncMock,
            side_effect=_mock_call_tool,
        ),
        patch("grafo_0.nodos.analizar_idea.AzureChatOpenAI", return_value=mock_llm),
        patch(
            "grafo_0.servicios.cliente_interno.señalizar_estado_elicitando",
            new_callable=AsyncMock,
            side_effect=_mock_señalizar,
        ),
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.broadcast",
            new_callable=AsyncMock,
        ) as mock_broadcast,
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.close_feature_connections",
            new_callable=AsyncMock,
        ),
    ):
        from grafo_0.grafo import compile_graph

        checkpointer = MemorySaver()
        graph = compile_graph(checkpointer)
        config = {"configurable": {"thread_id": feature_id}}

        # Invocación 1: genera SE_DIAG → pausa en DIAGNOSTICO_REVISION
        await graph.ainvoke({"feature_id": feature_id}, config)

        tipos_1 = [c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list]
        assert "DIAGNOSTICO_LISTO" in tipos_1, f"Esperado DIAGNOSTICO_LISTO. Eventos: {tipos_1}"
        mock_broadcast.reset_mock()

        # PO abandona en Fase 0
        await graph.ainvoke(
            Command(resume={"tipo": "ABANDONO", "payload": {}}),
            config,
        )

        tipos_2 = [c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list]
        assert "GRAFO_TERMINADO_SIN_ARTEFACTOS" in tipos_2, (
            f"ABANDONO debe emitir GRAFO_TERMINADO_SIN_ARTEFACTOS. Eventos: {tipos_2}"
        )
        assert "COMPRENSION_LISTA" not in tipos_2, (
            f"ABANDONO en Fase 0 no debe avanzar a Fase 1. Eventos: {tipos_2}"
        )
        assert "GRAFO_COMPLETADO" not in tipos_2, (
            f"ABANDONO no debe emitir GRAFO_COMPLETADO. Eventos: {tipos_2}"
        )

    # /internal/ nunca debe llamarse al abandonar
    assert not señalizar_llamado, (
        "señalizar_estado_elicitando no debe llamarse si el PO abandona en Fase 0."
    )


# ---------------------------------------------------------------------------
# Test 2: ABANDONO en COMPRENSION_REVISION (Fase 1)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_abandono_en_comprension_revision() -> None:
    """COMPRENSION_LISTA → ABANDONO → GRAFO_TERMINADO_SIN_ARTEFACTOS.

    Verificaciones:
    - No emite GRAFO_COMPLETADO
    - /internal/ nunca es llamado
    """
    global _interrupt_call_count
    _interrupt_call_count = 0

    call_count = 0
    feature_id = "feat-abandono-comp-045-002"

    from grafo_0.schemas import EvaluacionAlcance, SeComp, SeDiag

    se_diag = SeDiag(
        feature_id=feature_id,
        vaciosDetectados=[],
        supuestosImplicitos=[],
        contradiccionesDetectadas=[],
        evaluacionAlcance=EvaluacionAlcance(tipo="FEATURE", justificacion="Scope is clear and bounded"),
        conflictosADR=[],
    )
    se_comp = SeComp(
        feature_id=feature_id,
        queSeVaAConstruir="Sistema de alertas de stock crítico con notificaciones a compras",
        objetivoNegocio="Prevenir quiebres de stock reduciendo la reacción a 1 hora",
        valorEntregado="Reducción del 90% en tiempos de reposición de inventario crítico",
        alcance="Módulo de alertas integrado al sistema ERP de inventario",
        fueraDeAlcance="Módulo de compras automáticas y órdenes de compra",
        dependenciasConocidas=[],
    )

    respuestas_llm = [se_diag, se_comp]

    async def _ainvoke(messages):
        nonlocal call_count
        result = respuestas_llm[call_count % len(respuestas_llm)]
        call_count += 1
        return result

    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value.ainvoke = _ainvoke

    señalizar_llamado = False

    async def _mock_señalizar(fid: str) -> None:
        nonlocal señalizar_llamado
        señalizar_llamado = True

    with (
        patch(
            "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
            new_callable=AsyncMock,
            side_effect=_mock_call_tool,
        ),
        patch("grafo_0.nodos.analizar_idea.AzureChatOpenAI", return_value=mock_llm),
        patch("grafo_0.nodos.elaborar_comprension.AzureChatOpenAI", return_value=mock_llm),
        patch(
            "grafo_0.servicios.cliente_interno.señalizar_estado_elicitando",
            new_callable=AsyncMock,
            side_effect=_mock_señalizar,
        ),
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.broadcast",
            new_callable=AsyncMock,
        ) as mock_broadcast,
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.close_feature_connections",
            new_callable=AsyncMock,
        ),
    ):
        from grafo_0.grafo import compile_graph

        checkpointer = MemorySaver()
        graph = compile_graph(checkpointer)
        config = {"configurable": {"thread_id": feature_id}}

        # Invocación 1: diagnóstico
        await graph.ainvoke({"feature_id": feature_id}, config)
        mock_broadcast.reset_mock()

        # Invocación 2: CONFIRMACION → COMPRENSION_LISTA
        await graph.ainvoke(
            Command(resume={"tipo": "CONFIRMACION", "payload": {}}),
            config,
        )

        tipos_2 = [c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list]
        assert "COMPRENSION_LISTA" in tipos_2, (
            f"CONFIRMACION debe emitir COMPRENSION_LISTA. Eventos: {tipos_2}"
        )
        mock_broadcast.reset_mock()

        # Invocación 3: ABANDONO en Fase 1
        await graph.ainvoke(
            Command(resume={"tipo": "ABANDONO", "payload": {}}),
            config,
        )

        tipos_3 = [c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list]
        assert "GRAFO_TERMINADO_SIN_ARTEFACTOS" in tipos_3, (
            f"ABANDONO en Fase 1 debe emitir GRAFO_TERMINADO_SIN_ARTEFACTOS. Eventos: {tipos_3}"
        )
        assert "GRAFO_COMPLETADO" not in tipos_3, (
            f"ABANDONO no debe emitir GRAFO_COMPLETADO. Eventos: {tipos_3}"
        )

    assert not señalizar_llamado, (
        "señalizar_estado_elicitando no debe llamarse si el PO abandona."
    )
