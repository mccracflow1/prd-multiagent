"""Grafo 2 — Definición Técnica con WebSocket y PostgreSQL checkpointer.

Topología (idéntica al Grafo 1, solo cambian agentes y prompts):

START → leer_contexto_inicial → leer_adrs → evaluar_alcance
  → ejecutar_workers_paralelo → persistir_contexto_tecnico → sub_critico
  → [completitud] → consolidar_gi_final → revisar_gi_final (interrupt GI)
      → [CONFIRMAR_CIERRE] → señalizar_gi_final_pendiente → END
      → [SOLICITAR_AJUSTES] → consolidar_gi_final (loop)
  → [items_abiertos + preguntasLT > 0] → persistir_tanda → revisar_gi_final (interrupt tanda)
      → [RESPUESTA_TANDA] → ejecutar_workers_paralelo (loop)
  → [sin preguntas] → ejecutar_workers_paralelo (loop directo)
"""
from __future__ import annotations

from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

from grafo_2.estado import Grafo2Estado
from grafo_2.nodos.consolidar_gi_final import consolidar_gi_final
from grafo_2.nodos.evaluar_alcance import evaluar_alcance
from grafo_2.nodos.leer_adrs import leer_adrs
from grafo_2.nodos.leer_contexto_inicial import leer_contexto_inicial
from grafo_2.nodos.persistir_contexto_tecnico import persistir_contexto_tecnico
from grafo_2.nodos.persistir_tanda import persistir_tanda
from grafo_2.nodos.revisar_gi_final import revisar_gi_final, routing_revisar_gi_final
from grafo_2.nodos.sub_critico import routing_sub_critico, sub_critico
from grafo_2.nodos.workers import ejecutar_workers_paralelo

import grafo_2.nodos.señalizar_gi_final_pendiente as _mod_señ

_señalizar_gi_final_pendiente = _mod_señ.señalizar_gi_final_pendiente


# ---------------------------------------------------------------------------
# Arista condicional: ¿el grafo debe continuar o ha tenido error?
# ---------------------------------------------------------------------------


def _routing_inicio(estado: Grafo2Estado) -> str:
    """Enruta según si el contexto inicial cargó correctamente."""
    if estado.get("fase_actual") == "ERROR":
        return END
    return "leer_adrs"


# ---------------------------------------------------------------------------
# compile_graph
# ---------------------------------------------------------------------------


def compile_graph(checkpointer: BaseCheckpointSaver[Any]) -> Any:
    """Compila el StateGraph del Grafo 2.

    Args:
        checkpointer: AsyncPostgresSaver en producción, InMemorySaver en tests.

    Returns:
        Grafo LangGraph compilado y listo para ainvoke / astream_events.
    """
    _retry_3x = RetryPolicy(max_attempts=3)

    builder: StateGraph[Any] = StateGraph(Grafo2Estado)

    # ── Nodos ──────────────────────────────────────────────────────────────
    builder.add_node("leer_contexto_inicial", leer_contexto_inicial)  # type: ignore[call-overload]
    builder.add_node("leer_adrs", leer_adrs)  # type: ignore[call-overload]
    builder.add_node("evaluar_alcance", evaluar_alcance, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("ejecutar_workers_paralelo", ejecutar_workers_paralelo, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("persistir_contexto_tecnico", persistir_contexto_tecnico, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("sub_critico", sub_critico, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("persistir_tanda", persistir_tanda)  # type: ignore[call-overload]
    builder.add_node("revisar_gi_final", revisar_gi_final)  # type: ignore[call-overload]
    builder.add_node("consolidar_gi_final", consolidar_gi_final, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("señalizar_gi_final_pendiente", _señalizar_gi_final_pendiente)  # type: ignore[call-overload]

    # ── Aristas fijas ──────────────────────────────────────────────────────
    builder.add_edge(START, "leer_contexto_inicial")

    # Condicional: si error en carga de contexto → END
    builder.add_conditional_edges(
        "leer_contexto_inicial",
        _routing_inicio,
        {"leer_adrs": "leer_adrs", END: END},
    )

    builder.add_edge("leer_adrs", "evaluar_alcance")
    builder.add_edge("evaluar_alcance", "ejecutar_workers_paralelo")

    # Loop principal: workers → persistir → sub_critico
    builder.add_edge("ejecutar_workers_paralelo", "persistir_contexto_tecnico")
    builder.add_edge("persistir_contexto_tecnico", "sub_critico")

    # Sub Crítico → completitud, interrupt LT, o continuar sin LT
    builder.add_conditional_edges(
        "sub_critico",
        routing_sub_critico,
        {
            "consolidar_gi_final": "consolidar_gi_final",
            "persistir_tanda": "persistir_tanda",
            "ejecutar_workers_paralelo": "ejecutar_workers_paralelo",
        },
    )

    # ── Rama HITL — tanda de preguntas técnicas al LT ─────────────────────
    builder.add_edge("persistir_tanda", "revisar_gi_final")

    builder.add_conditional_edges(
        "revisar_gi_final",
        routing_revisar_gi_final,
        {
            # LT respondió preguntas técnicas → re-ejecutar workers con la respuesta como contexto
            "ejecutar_workers_paralelo": "ejecutar_workers_paralelo",
            # LT confirmó GI Final → señalizar GI_FINAL_PENDIENTE
            "señalizar_gi_final_pendiente": "señalizar_gi_final_pendiente",
            # LT pidió ajustes al GI Final → re-consolidar
            "consolidar_gi_final": "consolidar_gi_final",
        },
    )

    # ── Rama GI Final → revisión LT ───────────────────────────────────────
    # consolidar_gi_final crea el interrupt de revisión, después revisar_gi_final procesa la resp.
    builder.add_edge("consolidar_gi_final", "revisar_gi_final")

    # ── Fin ────────────────────────────────────────────────────────────────
    builder.add_edge("señalizar_gi_final_pendiente", END)

    return builder.compile(checkpointer=checkpointer)
