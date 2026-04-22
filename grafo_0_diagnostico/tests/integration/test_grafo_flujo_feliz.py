"""T033 — Integration test: happy path completo Grafo 0.

Flujo: idea válida → SE_DIAG → CONFIRMACION → SE_COMP → APROBACION → GRAFO_COMPLETADO.

TDD: Este test DEBE FALLAR antes de implementar:
  - T035: nodos/elaborar_comprension.py
  - T037: nodos/persistir_se_comp.py
  - T038: nodos/revisar_comprension.py
  - T040: servicios/cliente_interno.py
  - T041: nodos/señalizar_elicitando.py
  - T042: grafo.py (Fase 1 nodes added)
"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

FEATURE_ID = "feat-flujo-feliz-001"
PROYECTO_ID = "proj-test-001"
INTERRUPT_UUID_DIAG = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
INTERRUPT_UUID_COMP = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"

MOCK_CONTEXTO_VALIDO = {
    "titulo_idea": "Portal de facturación electrónica",
    "descripcion_idea": (
        "Implementar un módulo de facturación electrónica que permita emitir, "
        "almacenar y consultar comprobantes fiscales digitales según la normativa vigente."
    ),
    "proyecto_id": PROYECTO_ID,
    "lt_responsable_id": "lt-001",
}

_INTERRUPTS = [INTERRUPT_UUID_DIAG, INTERRUPT_UUID_COMP]
_interrupt_call_count = 0


async def _mock_call_tool(tool_name: str, arguments: dict | None = None) -> dict:
    global _interrupt_call_count
    if tool_name == "contexto_leer_feature":
        return MOCK_CONTEXTO_VALIDO
    if tool_name == "interrupt_hitl_crear":
        idx = min(_interrupt_call_count, len(_INTERRUPTS) - 1)
        _interrupt_call_count += 1
        return {"interrupt_id": _INTERRUPTS[idx]}
    if tool_name == "interrupt_hitl_leer_activo":
        return None
    if tool_name == "interrupt_hitl_marcar_respondido":
        return {"exitoso": True}
    if tool_name == "sesion_upsert_artefacto":
        return {"exitoso": True}
    return {}


# ---------------------------------------------------------------------------
# Test: happy path completo Grafo 0
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_grafo_flujo_feliz_completo() -> None:
    """Happy path: idea → DIAGNOSTICO_LISTO → CONFIRMACION → COMPRENSION_LISTA → APROBACION → GRAFO_COMPLETADO.

    TDD: Falla hasta que T035, T037, T038, T040, T041, T042 estén implementados.
    """
    global _interrupt_call_count
    _interrupt_call_count = 0

    call_count = 0
    feature_id = FEATURE_ID

    from grafo_0.schemas import EvaluacionAlcance, SeComp, SeDiag

    se_diag = SeDiag(
        feature_id=feature_id,
        vaciosDetectados=[],
        supuestosImplicitos=[],
        contradiccionesDetectadas=[],
        evaluacionAlcance=EvaluacionAlcance(
            tipo="FEATURE", justificacion="Alcance definido y acotado"
        ),
        conflictosADR=[],
    )
    se_comp = SeComp(
        feature_id=feature_id,
        queSeVaAConstruir=(
            "Módulo de facturación electrónica con emisión, "
            "almacenamiento y consulta de CFDI"
        ),
        objetivoNegocio=(
            "Cumplir con la normativa fiscal vigente y automatizar la emisión de comprobantes"
        ),
        valorEntregado="Reducción del 90% en tiempo de emisión de facturas",
        alcance="Módulo de facturación integrado al sistema actual",
        fueraDeAlcance="Módulo de pagos y conciliación bancaria",
        dependenciasConocidas=[],
    )

    respuestas_llm = [se_diag, se_comp]

    async def _ainvoke_secuencial(messages):
        nonlocal call_count
        result = respuestas_llm[call_count % len(respuestas_llm)]
        call_count += 1
        return result

    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value.ainvoke = _ainvoke_secuencial

    with (
        patch(
            "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
            new_callable=AsyncMock,
            side_effect=_mock_call_tool,
        ),
        patch("grafo_0.nodos.analizar_idea.AzureChatOpenAI", return_value=mock_llm),
        # The following patch targets a module that doesn't exist yet (T035)
        # → will fail with ModuleNotFoundError (TDD red phase)
        patch("grafo_0.nodos.elaborar_comprension.AzureChatOpenAI", return_value=mock_llm),
        patch(
            "grafo_0.servicios.cliente_interno.señalizar_estado_elicitando",
            new_callable=AsyncMock,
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

        # ── Invocación 1: lanza grafo → DIAGNOSTICO_LISTO ─────────────────────
        await graph.ainvoke({"feature_id": feature_id}, config)

        tipos_1 = [c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list]
        assert "DIAGNOSTICO_LISTO" in tipos_1, (
            f"Esperado DIAGNOSTICO_LISTO. Eventos: {tipos_1}"
        )
        mock_broadcast.reset_mock()

        # ── Invocación 2: PO confirma → COMPRENSION_LISTA ─────────────────────
        await graph.ainvoke(
            Command(resume={"tipo": "CONFIRMACION", "payload": {}}),
            config,
        )

        tipos_2 = [c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list]
        assert "COMPRENSION_LISTA" in tipos_2, (
            f"CONFIRMACION debe emitir COMPRENSION_LISTA. Eventos: {tipos_2}\n"
            "FALLA ESPERADA hasta T035/T037/T042."
        )
        mock_broadcast.reset_mock()

        # ── Invocación 3: PO aprueba → GRAFO_COMPLETADO ───────────────────────
        await graph.ainvoke(
            Command(resume={"tipo": "APROBACION", "payload": {}}),
            config,
        )

        tipos_3 = [c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list]
        assert "GRAFO_COMPLETADO" in tipos_3, (
            f"APROBACION debe emitir GRAFO_COMPLETADO. Eventos: {tipos_3}\n"
            "FALLA ESPERADA hasta T040/T041/T042."
        )
        assert "DIAGNOSTICO_LISTO" not in tipos_3, "No debe re-emitir DIAGNOSTICO_LISTO."


# ---------------------------------------------------------------------------
# Test: SE_DIAG y SE_COMP written to MCP mock; /internal/ called with token
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_grafo_flujo_feliz_artefactos_escritos() -> None:
    """Verifica que SE_DIAG y SE_COMP se persisten en MCP y /internal/ recibe la señal.

    TDD: Falla hasta que T035, T037, T040, T041, T042 estén implementados.
    """
    global _interrupt_call_count
    _interrupt_call_count = 0

    call_count = 0
    feature_id = "feat-artefactos-001"

    from grafo_0.schemas import EvaluacionAlcance, SeComp, SeDiag

    se_diag = SeDiag(
        feature_id=feature_id,
        vaciosDetectados=[],
        supuestosImplicitos=[],
        contradiccionesDetectadas=[],
        evaluacionAlcance=EvaluacionAlcance(
            tipo="FEATURE", justificacion="Alcance bien definido"
        ),
        conflictosADR=[],
    )
    se_comp = SeComp(
        feature_id=feature_id,
        queSeVaAConstruir="Sistema de gestión de inventario con seguimiento en tiempo real",
        objetivoNegocio="Eliminar quiebres de stock y reducir costos operacionales",
        valorEntregado="Visibilidad completa del inventario en tiempo real",
        alcance="Módulo de inventario del ERP",
        fueraDeAlcance="Compras a proveedores y logística de distribución",
        dependenciasConocidas=[],
    )

    respuestas_llm = [se_diag, se_comp]
    mcp_upserts: list[str] = []
    señalizar_llamado = False

    async def _ainvoke_secuencial(messages):
        nonlocal call_count
        result = respuestas_llm[call_count % len(respuestas_llm)]
        call_count += 1
        return result

    async def _mock_call_tool_track(tool_name: str, arguments: dict | None = None) -> dict:
        global _interrupt_call_count
        if tool_name == "contexto_leer_feature":
            return MOCK_CONTEXTO_VALIDO
        if tool_name == "interrupt_hitl_crear":
            idx = min(_interrupt_call_count, len(_INTERRUPTS) - 1)
            _interrupt_call_count += 1
            return {"interrupt_id": _INTERRUPTS[idx]}
        if tool_name == "interrupt_hitl_leer_activo":
            return None
        if tool_name == "interrupt_hitl_marcar_respondido":
            return {"exitoso": True}
        if tool_name == "sesion_upsert_artefacto":
            tipo = (arguments or {}).get("tipo_artefacto", "?")
            mcp_upserts.append(tipo)
            return {"exitoso": True}
        return {}

    async def _mock_señalizar(fid: str) -> None:
        nonlocal señalizar_llamado
        señalizar_llamado = True

    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value.ainvoke = _ainvoke_secuencial

    with (
        patch(
            "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
            new_callable=AsyncMock,
            side_effect=_mock_call_tool_track,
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
        ),
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.close_feature_connections",
            new_callable=AsyncMock,
        ),
    ):
        from grafo_0.grafo import compile_graph

        checkpointer = MemorySaver()
        graph = compile_graph(checkpointer)
        config = {"configurable": {"thread_id": feature_id}}

        await graph.ainvoke({"feature_id": feature_id}, config)
        await graph.ainvoke(Command(resume={"tipo": "CONFIRMACION", "payload": {}}), config)
        await graph.ainvoke(Command(resume={"tipo": "APROBACION", "payload": {}}), config)

    assert "SE_DIAG" in mcp_upserts, f"SE_DIAG no persistido. Upserts: {mcp_upserts}"
    assert "SE_COMP" in mcp_upserts, (
        f"SE_COMP no persistido. Upserts: {mcp_upserts}\n"
        "FALLA ESPERADA hasta T037/T042."
    )
    assert señalizar_llamado, (
        "señalizar_estado_elicitando no fue llamado.\n"
        "FALLA ESPERADA hasta T041/T042."
    )
