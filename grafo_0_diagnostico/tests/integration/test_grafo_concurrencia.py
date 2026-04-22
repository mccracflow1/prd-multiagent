"""T063 — Integration test: 10 concurrent feature executions.

SC-005: no state bleed between concurrent features.

Lanza 10 `ainvoke` simultáneos con distinct feature_ids usando InMemorySaver.
Verifica que cada feature's se_diag contiene únicamente su propio feature_id.

Design note: all concurrent coroutines run under a SINGLE set of outer patches
to avoid concurrent patch context managers interfering with each other.
The dispatchers route calls by feature_id from arguments.
"""
from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langgraph.checkpoint.memory import MemorySaver

NUM_FEATURES = 10


# ---------------------------------------------------------------------------
# Shared state for concurrency test
# ---------------------------------------------------------------------------

# Populated by each feature invocation
_upserts_por_feature: dict[str, list[dict]] = {}
_interrupt_counters: dict[str, int] = {}


def _reset_concurrency_state(feature_ids: list[str]) -> None:
    _upserts_por_feature.clear()
    _interrupt_counters.clear()
    for fid in feature_ids:
        _upserts_por_feature[fid] = []
        _interrupt_counters[fid] = 0


def _make_contexto(feature_id: str) -> dict:
    return {
        "titulo_idea": f"Sistema de gestión para feature {feature_id}",
        "descripcion_idea": (
            f"Implementar un módulo de gestión específico para la feature {feature_id} "
            "con soporte de notificaciones, trazabilidad y reportes automatizados."
        ),
        "proyecto_id": "proj-concurrencia-test",
        "lt_responsable_id": "lt-001",
    }


# ---------------------------------------------------------------------------
# T063: 10 ejecuciones concurrentes sin state bleed
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_10_features_concurrentes_sin_state_bleed() -> None:
    """10 ainvoke simultáneos con distintos feature_ids no deben mezclar estado.

    Para cada feature:
    - se_diag.feature_id debe coincidir con el feature_id de la invocación (gracias a
      el model_copy(update={"feature_id": feature_id}) en analizar_idea.py)
    - Al menos un SE_DIAG debe persistirse por feature
    """
    feature_ids = [f"feat-concurrencia-{i:03d}" for i in range(NUM_FEATURES)]
    _reset_concurrency_state(feature_ids)

    # ── Single shared mock for MCP call_tool ──────────────────────────────────
    # Dispatches by feature_id from arguments; routes interrupt counters per-feature.

    async def _shared_call_tool(tool_name: str, arguments: dict | None = None) -> dict:
        args = arguments or {}
        fid = args.get("feature_id", "unknown")

        if tool_name == "contexto_leer_feature":
            return _make_contexto(fid)

        if tool_name == "interrupt_hitl_crear":
            _interrupt_counters[fid] = _interrupt_counters.get(fid, 0) + 1
            return {"interrupt_id": f"{fid}-interrupt-{_interrupt_counters[fid]}"}

        if tool_name in ("interrupt_hitl_leer_activo", "interrupt_hitl_marcar_respondido"):
            return {}

        if tool_name == "sesion_upsert_artefacto":
            tipo = args.get("tipo_artefacto", "?")
            payload = args.get("payload", {})
            if fid in _upserts_por_feature:
                _upserts_por_feature[fid].append({"tipo": tipo, "payload": payload})
            return {"exitoso": True}

        return {}

    # ── Single shared LLM mock ─────────────────────────────────────────────────
    # analizar_idea.py always calls model_copy(update={"feature_id": feature_id})
    # so even a template SeDiag returns the correct feature_id in state.
    from grafo_0.schemas import EvaluacionAlcance, SeDiag

    se_diag_template = SeDiag(
        feature_id="placeholder",  # Will be overridden by model_copy in the node
        vaciosDetectados=[],
        supuestosImplicitos=[],
        contradiccionesDetectadas=[],
        evaluacionAlcance=EvaluacionAlcance(
            tipo="FEATURE",
            justificacion="Alcance definido para prueba de concurrencia del sistema",
        ),
        conflictosADR=[],
    )

    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value.ainvoke = AsyncMock(
        return_value=se_diag_template
    )

    from grafo_0.grafo import compile_graph

    checkpointer = MemorySaver()
    graph = compile_graph(checkpointer)

    # ── Single outer patch context (avoids concurrent patch interference) ──────
    with (
        patch(
            "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
            new_callable=AsyncMock,
            side_effect=_shared_call_tool,
        ),
        patch("grafo_0.nodos.analizar_idea.AzureChatOpenAI", return_value=mock_llm),
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.broadcast",
            new_callable=AsyncMock,
        ),
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.close_feature_connections",
            new_callable=AsyncMock,
        ),
    ):
        await asyncio.gather(
            *[
                graph.ainvoke(
                    {"feature_id": fid},
                    {"configurable": {"thread_id": fid}},
                )
                for fid in feature_ids
            ]
        )

    # ── Verificaciones de no state bleed ──────────────────────────────────────
    for fid in feature_ids:
        feature_upserts = _upserts_por_feature[fid]
        se_diag_upserts = [u for u in feature_upserts if u["tipo"] == "SE_DIAG"]

        assert len(se_diag_upserts) >= 1, (
            f"Feature {fid} debe haber persistido al menos un SE_DIAG. "
            f"Upserts: {feature_upserts}"
        )

        # analizar_idea.py corrects feature_id via model_copy; verify no bleed
        for upsert in se_diag_upserts:
            payload = upsert["payload"]
            if isinstance(payload, dict) and "feature_id" in payload:
                assert payload["feature_id"] == fid, (
                    f"STATE BLEED detectado: feature {fid} persistió SE_DIAG "
                    f"con feature_id={payload['feature_id']}"
                )
