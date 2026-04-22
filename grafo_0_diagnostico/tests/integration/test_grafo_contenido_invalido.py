"""T025 — Integration test: contenido inválido loop.

Escenario: PO ingresa 3 reformulaciones consecutivas inválidas
→ grafo termina con GRAFO_TERMINADO_SIN_ARTEFACTOS
→ ningún artefacto SE_DIAG ni SE_COMP escrito en MCP
→ feature queda en DIAGNOSTICANDO (sin señalizar al API backend)

Usa InMemorySaver + mocks de MCP client y ws_manager.broadcast.
"""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------

FEATURE_ID = "feat-contenido-invalido-001"
PROYECTO_ID = "proj-test-001"

# Contexto MCP con título y descripción inválidos ("hola" / "ok")
MOCK_CONTEXTO_INVALIDO = {
    "titulo_idea": "hola",
    "descripcion_idea": "ok",
    "proyecto_id": PROYECTO_ID,
    "lt_responsable_id": "lt-001",
}


async def _mock_call_tool(tool_name: str, arguments: dict | None = None) -> dict:
    """Side-effect para mcp_client.call_tool que devuelve por tool_name."""
    responses: dict = {
        "contexto_leer_feature": MOCK_CONTEXTO_INVALIDO,  # matches mcp_contexto.py tool_name
        "interrupt_hitl_crear": {"interrupt_id": f"int-{tool_name}-mock"},
        "interrupt_hitl_leer_activo": None,
        "interrupt_hitl_marcar_respondido": {"exitoso": True},
    }
    return responses.get(tool_name, {})  # type: ignore[return-value]


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_tres_reformulaciones_invalidas_terminan_sin_artefactos() -> None:
    """3 CORRECCION consecutivas con contenido inválido → GRAFO_TERMINADO_SIN_ARTEFACTOS."""
    with (
        patch(
            "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
            new_callable=AsyncMock,
            side_effect=_mock_call_tool,
        ) as mock_mcp,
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

        config = {"configurable": {"thread_id": FEATURE_ID}}

        # Invocación 1: leer_contexto → valida INVALIDO → contenido_invalido → interrupt
        await graph.ainvoke({"feature_id": FEATURE_ID}, config)

        # Resumen 1: PO envía CORRECCION (sigue inválido: "hola" / "ok")
        await graph.ainvoke(
            Command(resume={"tipo": "CORRECCION", "payload": {"correcciones": "intento 1"}}),
            config,
        )

        # Resumen 2: PO envía otra CORRECCION (sigue inválido)
        await graph.ainvoke(
            Command(resume={"tipo": "CORRECCION", "payload": {"correcciones": "intento 2"}}),
            config,
        )

        # Resumen 3: 3er intento → routing_contenido_invalido detecta intentos == 3 → terminar
        await graph.ainvoke(
            Command(resume={"tipo": "CORRECCION", "payload": {"correcciones": "intento 3"}}),
            config,
        )

        # ── Aserciones ─────────────────────────────────────────────────────────
        broadcast_tipos = [
            c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list
        ]

        # Debe haberse emitido GRAFO_TERMINADO_SIN_ARTEFACTOS
        assert "GRAFO_TERMINADO_SIN_ARTEFACTOS" in broadcast_tipos, (
            f"Esperaba GRAFO_TERMINADO_SIN_ARTEFACTOS en {broadcast_tipos}"
        )

        # No debe haberse emitido DIAGNOSTICO_LISTO (no se generó SE_DIAG)
        assert "DIAGNOSTICO_LISTO" not in broadcast_tipos, (
            "No debería emitir DIAGNOSTICO_LISTO con contenido inválido"
        )

        # No debe haberse llamado sesion_upsert_artefacto (ningún artefacto escrito)
        mcp_tool_names = [
            c.kwargs.get("tool_name", "") or (c.args[0] if c.args else "")
            for c in mock_mcp.call_args_list
        ]
        assert "sesion_upsert_artefacto" not in mcp_tool_names, (
            f"No debería escribir artefactos con contenido inválido. Calls: {mcp_tool_names}"
        )


@pytest.mark.asyncio
async def test_abandono_po_termina_sin_artefactos() -> None:
    """ABANDONO del PO en el primer intento → GRAFO_TERMINADO_SIN_ARTEFACTOS inmediato."""
    with (
        patch(
            "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
            new_callable=AsyncMock,
            side_effect=_mock_call_tool,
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

        feature_id = "feat-abandono-001"
        config = {"configurable": {"thread_id": feature_id}}

        # Invocación 1: contenido inválido → interrupt
        await graph.ainvoke({"feature_id": feature_id}, config)

        # PO abandona en el primer intento
        await graph.ainvoke(
            Command(resume={"tipo": "ABANDONO", "payload": {}}),
            config,
        )

        broadcast_tipos = [
            c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list
        ]

        assert "GRAFO_TERMINADO_SIN_ARTEFACTOS" in broadcast_tipos, (
            f"ABANDONO debe terminar el grafo: {broadcast_tipos}"
        )

        # Solo 2 llamadas al grafo: ninguna debería llegar a analizar_idea
        assert "DIAGNOSTICO_LISTO" not in broadcast_tipos
