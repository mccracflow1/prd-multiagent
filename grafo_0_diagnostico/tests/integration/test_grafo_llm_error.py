"""T026 — Integration test: LLM error handling.

Escenario: el LLM del nodo analizar_idea falla 3 veces consecutivas
(RetryPolicy exhausta) → GRAFO_ERROR emitido via WebSocket
→ feature queda en DIAGNOSTICANDO (no se señaliza ELICITANDO)

Usa InMemorySaver + mock LLM que siempre lanza excepción + mock ws_manager.
"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langgraph.checkpoint.memory import MemorySaver

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

FEATURE_ID_LLM = "feat-llm-error-001"

MOCK_CONTEXTO_VALIDO = {
    "titulo_idea": "Migrar sistema de facturación a microservicios",
    "descripcion_idea": (
        "Dividir el monolito de facturación actual en tres microservicios: "
        "emisión, cobro y reportes. Cada uno con su propia base de datos."
    ),
    "proyecto_id": "proj-test-001",
    "lt_responsable_id": "lt-001",
}


async def _mock_call_tool_valido(tool_name: str, arguments: dict | None = None) -> dict:
    responses: dict = {
        "contexto_leer_feature": MOCK_CONTEXTO_VALIDO,  # matches mcp_contexto.py tool_name
        "interrupt_hitl_crear": {"interrupt_id": f"int-{tool_name}-mock"},
        "interrupt_hitl_leer_activo": None,
        "interrupt_hitl_marcar_respondido": {"exitoso": True},
    }
    return responses.get(tool_name, {})  # type: ignore[return-value]


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_llm_falla_3_veces_emite_grafo_error() -> None:
    """Cuando analizar_idea falla con RetryPolicy exhausta → GRAFO_ERROR via WS."""
    with (
        patch(
            "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
            new_callable=AsyncMock,
            side_effect=_mock_call_tool_valido,
        ),
        # Mock del LLM: always raises so RetryPolicy exhausts after 3 attempts
        patch("grafo_0.nodos.analizar_idea.AzureChatOpenAI") as MockAzureChatOpenAI,
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.broadcast",
            new_callable=AsyncMock,
        ) as mock_broadcast,
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.close_feature_connections",
            new_callable=AsyncMock,
        ),
    ):
        # Configure LLM mock to always raise
        mock_llm_instance = MagicMock()
        mock_llm_instance.with_structured_output.return_value.ainvoke = AsyncMock(
            side_effect=Exception("LLM service unavailable — test injection")
        )
        MockAzureChatOpenAI.return_value = mock_llm_instance

        from grafo_0.grafo import compile_graph
        from grafo_0.servicios.lanzador import _ejecutar_grafo, set_graph

        checkpointer = MemorySaver()
        graph = compile_graph(checkpointer)
        set_graph(graph)

        # Run via lanzador so GRAFO_ERROR broadcast is triggered
        await _ejecutar_grafo(FEATURE_ID_LLM)

        # ── Aserciones ─────────────────────────────────────────────────────────
        broadcast_tipos = [
            c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list
        ]

        assert "GRAFO_ERROR" in broadcast_tipos, (
            f"Esperaba GRAFO_ERROR en eventos broadcast: {broadcast_tipos}"
        )

        # DIAGNOSTICO_LISTO nunca debería emitirse si el LLM falló
        assert "DIAGNOSTICO_LISTO" not in broadcast_tipos, (
            "No debe emitir DIAGNOSTICO_LISTO cuando el LLM falla"
        )

        # El primer evento debe ser GRAFO_INICIADO
        assert broadcast_tipos[0] == "GRAFO_INICIADO", (
            f"El primer evento debe ser GRAFO_INICIADO, fue {broadcast_tipos[0]}"
        )


@pytest.mark.asyncio
async def test_llm_falla_grafo_error_payload_correcto() -> None:
    """GRAFO_ERROR incluye nodo y mensaje de error en el payload."""
    with (
        patch(
            "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
            new_callable=AsyncMock,
            side_effect=_mock_call_tool_valido,
        ),
        patch("grafo_0.nodos.analizar_idea.AzureChatOpenAI") as MockAzureChatOpenAI,
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.broadcast",
            new_callable=AsyncMock,
        ) as mock_broadcast,
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.close_feature_connections",
            new_callable=AsyncMock,
        ),
    ):
        error_msg = "Connection timeout to OpenAI API"
        mock_llm_instance = MagicMock()
        mock_llm_instance.with_structured_output.return_value.ainvoke = AsyncMock(
            side_effect=Exception(error_msg)
        )
        MockAzureChatOpenAI.return_value = mock_llm_instance

        from grafo_0.grafo import compile_graph
        from grafo_0.servicios.lanzador import _ejecutar_grafo, set_graph

        checkpointer = MemorySaver()
        graph = compile_graph(checkpointer)
        set_graph(graph)

        feature_id = "feat-llm-error-payload-001"
        await _ejecutar_grafo(feature_id)

        # Find the GRAFO_ERROR broadcast call
        grafo_error_evento = next(
            (
                c.args[1]
                for c in mock_broadcast.call_args_list
                if c.args[1].tipo_evento.value == "GRAFO_ERROR"
            ),
            None,
        )

        assert grafo_error_evento is not None, "GRAFO_ERROR debe haber sido emitido"
        assert "error" in grafo_error_evento.payload, "Payload debe incluir campo 'error'"
        assert grafo_error_evento.feature_id == feature_id
