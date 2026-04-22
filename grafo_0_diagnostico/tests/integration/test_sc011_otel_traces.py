"""T057 — SC-011: 100% de llamadas LLM, operaciones MCP y mensajes WS capturados en trazas.

Verifica que un full happy-path emite todos los OTel spans requeridos:
  llm.*         — cada nodo LLM genera un span con llm.model, llm.duration_ms
  mcp.*         — cada herramienta MCP genera un span con mcp.tool, mcp.duration_ms
  ws.broadcast  — cada emisión WS genera un span con ws.tipo_evento, ws.num_clients

Estrategia: InMemorySpanExporter + TracerProvider temporal sobreescribe el proveedor
global durante el test, captura todos los spans y los verifica al final.
"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

# ---------------------------------------------------------------------------
# Fixture: InMemorySpanExporter with temp TracerProvider
# ---------------------------------------------------------------------------

FEATURE_ID = "feat-sc011-otel-001"
PROYECTO_ID = "proj-sc011-001"
INTERRUPT_UUID_DIAG = "cccccccc-cccc-cccc-cccc-cccccccccccc"
INTERRUPT_UUID_COMP = "dddddddd-dddd-dddd-dddd-dddddddddddd"

MOCK_CONTEXTO = {
    "titulo_idea": "Sistema de notificaciones push para clientes B2C",
    "descripcion_idea": (
        "Implementar un sistema de notificaciones push que permita enviar "
        "alertas personalizadas a los clientes basadas en eventos de su cuenta."
    ),
    "proyecto_id": PROYECTO_ID,
    "lt_responsable_id": "lt-sc011",
}

_interrupt_call_count = 0


async def _mock_call_tool(tool_name: str, arguments: dict | None = None) -> dict:  # type: ignore[type-arg]
    global _interrupt_call_count
    _INTERRUPTS = [INTERRUPT_UUID_DIAG, INTERRUPT_UUID_COMP]
    if tool_name == "contexto_leer_feature":
        return MOCK_CONTEXTO
    if tool_name == "interrupt_hitl_crear":
        idx = min(_interrupt_call_count, len(_INTERRUPTS) - 1)
        _interrupt_call_count += 1
        return {"interrupt_id": _INTERRUPTS[idx]}
    if tool_name in ("interrupt_hitl_leer_activo", "adr_listar"):
        return {}
    if tool_name == "interrupt_hitl_marcar_respondido":
        return {"exitoso": True}
    if tool_name == "sesion_upsert_artefacto":
        return {"exitoso": True}
    return {}


# ---------------------------------------------------------------------------
# Test: SC-011 — all required OTel spans present in full execution
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_sc011_otel_all_spans_captured() -> None:
    """SC-011: todos los spans requeridos aparecen en una ejecución completa de Grafo 0.

    Flujo: idea → DIAGNOSTICO_LISTO (HITL) → CONFIRMACION → COMPRENSION_LISTA (HITL) → APROBACION → GRAFO_COMPLETADO.

    Verifica:
    - llm.analizar_idea           (analizar_idea.py)
    - llm.elaborar_comprension    (elaborar_comprension.py)
    - mcp.contexto_leer_feature   (mcp_contexto.py)
    - mcp.adr_listar              (mcp_adr.py)
    - mcp.sesion_upsert_se_diag   (mcp_sesion.py)
    - mcp.sesion_upsert_se_comp   (mcp_sesion.py)
    - mcp.interrupt_hitl_crear    (mcp_interrupt.py)
    - ws.broadcast                (ws_manager.py)
    """
    global _interrupt_call_count
    _interrupt_call_count = 0

    # ── OTel setup: InMemorySpanExporter ────────────────────────────────────
    exporter = InMemorySpanExporter()
    provider = TracerProvider(resource=Resource.create({"service.name": "grafo-0-test"}))
    provider.add_span_processor(SimpleSpanProcessor(exporter))

    original_provider = trace.get_tracer_provider()
    trace.set_tracer_provider(provider)

    try:
        # ── LLM mocks ───────────────────────────────────────────────────────
        call_count = 0
        from grafo_0.schemas import EvaluacionAlcance, SeComp, SeDiag

        se_diag = SeDiag(
            feature_id=FEATURE_ID,
            vaciosDetectados=[],
            supuestosImplicitos=[],
            contradiccionesDetectadas=[],
            evaluacionAlcance=EvaluacionAlcance(
                tipo="FEATURE", justificacion="Alcance definido"
            ),
            conflictosADR=[],
        )
        se_comp = SeComp(
            feature_id=FEATURE_ID,
            queSeVaAConstruir="Sistema de notificaciones push para B2C con personalización",
            objetivoNegocio="Aumentar el engagement y reducir churn de clientes",
            valorEntregado="Notificaciones en tiempo real con 99.9% de entrega",
            alcance="Canal push para app móvil iOS y Android",
            fueraDeAlcance="Notificaciones por email y SMS",
            dependenciasConocidas=[],
        )
        respuestas_llm = [se_diag, se_comp]

        async def _ainvoke(messages):  # type: ignore[no-untyped-def]
            nonlocal call_count
            result = respuestas_llm[call_count % len(respuestas_llm)]
            call_count += 1
            return result

        mock_llm = MagicMock()
        mock_llm.with_structured_output.return_value.ainvoke = _ainvoke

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
            ),
            patch(
                "grafo_0.transporte.ws_manager.ws_manager.close_feature_connections",
                new_callable=AsyncMock,
            ),
        ):
            from grafo_0.grafo import compile_graph

            checkpointer = MemorySaver()
            graph = compile_graph(checkpointer)
            config = {"configurable": {"thread_id": FEATURE_ID}}

            # ── Inv 1: initial run → pauses at DIAGNOSTICO_REVISION HITL ────
            await graph.ainvoke({"feature_id": FEATURE_ID}, config)

            # ── Inv 2: PO confirms diagnosis → pauses at COMPRENSION_REVISION HITL
            await graph.ainvoke(
                Command(resume={"tipo": "CONFIRMACION", "payload": {}}),
                config,
            )

            # ── Inv 3: PO approves comprehension → GRAFO_COMPLETADO ─────────
            await graph.ainvoke(
                Command(resume={"tipo": "APROBACION", "payload": {}}),
                config,
            )

    finally:
        # Always restore original OTel provider
        trace.set_tracer_provider(original_provider)

    # ── Verify spans ─────────────────────────────────────────────────────────
    finished = exporter.get_finished_spans()
    span_names = {s.name for s in finished}

    required = {
        "llm.analizar_idea",
        "llm.elaborar_comprension",
        "mcp.contexto_leer_feature",
        "mcp.adr_listar",
        "mcp.sesion_upsert_se_diag",
        "mcp.sesion_upsert_se_comp",
        "mcp.interrupt_hitl_crear",
        "ws.broadcast",
    }

    missing = required - span_names
    assert not missing, (
        f"SC-011 FAIL — los siguientes spans no fueron capturados:\n"
        f"  {sorted(missing)}\n"
        f"Spans capturados: {sorted(span_names)}"
    )

    # Verify LLM span attributes
    llm_spans = [s for s in finished if s.name.startswith("llm.")]
    for span in llm_spans:
        attrs = dict(span.attributes or {})
        assert "llm.model" in attrs, f"Span {span.name} falta atributo llm.model"
        assert "llm.duration_ms" in attrs, f"Span {span.name} falta atributo llm.duration_ms"

    # Verify MCP span attributes
    mcp_spans = [s for s in finished if s.name.startswith("mcp.")]
    for span in mcp_spans:
        attrs = dict(span.attributes or {})
        assert "mcp.tool" in attrs, f"Span {span.name} falta atributo mcp.tool"
        assert "mcp.duration_ms" in attrs, f"Span {span.name} falta atributo mcp.duration_ms"

    # Verify ws.broadcast appears multiple times (one per event emitted)
    ws_spans = [s for s in finished if s.name == "ws.broadcast"]
    assert len(ws_spans) >= 2, (
        f"ws.broadcast debe aparecer al menos 2 veces (DIAGNOSTICO_LISTO + COMPRENSION_LISTA). "
        f"Encontrado: {len(ws_spans)}"
    )
    for span in ws_spans:
        attrs = dict(span.attributes or {})
        assert "ws.tipo_evento" in attrs, "ws.broadcast falta atributo ws.tipo_evento"
        assert "ws.feature_id" in attrs, "ws.broadcast falta atributo ws.feature_id"
        assert "ws.num_clients" in attrs, "ws.broadcast falta atributo ws.num_clients"
