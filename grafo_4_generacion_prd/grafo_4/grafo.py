"""grafo.py — Grafo 4: Generación de PRD con WebSocket y PostgreSQL checkpointer.

Topología:
  START → leer_contexto
       → ejecutar_generacion_paralela
       → merge_secciones
       → persistir_conflictos
       → sub_critico
           → [no implementable y rondas < max] → ejecutar_generacion_paralela (loop)
           → [implementable o stall guard]    → sub_redactor
                                               → persistir_prd
                                               → revisar_prd (interrupt PRD_REVISION)
                                                   → [APROBADO]         → finalizar_prd → END
                                                   → [REVISION_PUNTUAL] → ejecutar_generacion_paralela (loop)
                                                   → [RECONSTRUIR]      → ejecutar_generacion_paralela (loop)
"""
from __future__ import annotations

from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

from grafo_4.estado import Grafo4Estado
from grafo_4.nodos.ejecutar_generacion_paralela import ejecutar_generacion_paralela
from grafo_4.nodos.finalizar_prd import finalizar_prd
from grafo_4.nodos.leer_contexto import leer_contexto
from grafo_4.nodos.merge_secciones import merge_secciones
from grafo_4.nodos.persistir_conflictos import persistir_conflictos
from grafo_4.nodos.persistir_prd import persistir_prd
from grafo_4.nodos.revisar_prd import revisar_prd
from grafo_4.nodos.sub_critico import sub_critico
from grafo_4.nodos.sub_redactor import sub_redactor


# ─────────────────────────────────────────────────────────────────────────────
# Routing functions
# ─────────────────────────────────────────────────────────────────────────────

def routing_sub_critico(estado: Grafo4Estado) -> str:
    """Decide si volver a generar o pasar a Sub Redactor."""
    if estado.get("implementable", False):
        return "sub_redactor"
    return "ejecutar_generacion_paralela"


def routing_revisar_prd(estado: Grafo4Estado) -> str:
    """Decide hacia dónde ir según la decisión del LT."""
    if estado.get("lt_aprobo_prd", False):
        return "finalizar_prd"
    # REVISION_PUNTUAL o RECONSTRUIR → nueva ronda de generación
    return "ejecutar_generacion_paralela"


# ─────────────────────────────────────────────────────────────────────────────
# compile_graph
# ─────────────────────────────────────────────────────────────────────────────

def compile_graph(checkpointer: BaseCheckpointSaver[Any]) -> Any:
    """Compila el StateGraph del Grafo 4.

    Args:
        checkpointer: AsyncPostgresSaver en producción, InMemorySaver en tests.

    Returns:
        Grafo LangGraph compilado y listo para ainvoke / astream_events.
    """
    _retry_3x = RetryPolicy(max_attempts=3)

    builder: StateGraph[Any] = StateGraph(Grafo4Estado)

    # ── Nodos ──────────────────────────────────────────────────────────────────
    builder.add_node("leer_contexto", leer_contexto)  # type: ignore[call-overload]
    builder.add_node("ejecutar_generacion_paralela", ejecutar_generacion_paralela, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("merge_secciones", merge_secciones)  # type: ignore[call-overload]
    builder.add_node("persistir_conflictos", persistir_conflictos)  # type: ignore[call-overload]
    builder.add_node("sub_critico", sub_critico, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("sub_redactor", sub_redactor, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("persistir_prd", persistir_prd)  # type: ignore[call-overload]
    builder.add_node("revisar_prd", revisar_prd)  # type: ignore[call-overload]
    builder.add_node("finalizar_prd", finalizar_prd)  # type: ignore[call-overload]

    # ── Aristas fijas ──────────────────────────────────────────────────────────
    builder.add_edge(START, "leer_contexto")
    builder.add_edge("leer_contexto", "ejecutar_generacion_paralela")
    builder.add_edge("ejecutar_generacion_paralela", "merge_secciones")
    builder.add_edge("merge_secciones", "persistir_conflictos")
    builder.add_edge("persistir_conflictos", "sub_critico")

    # ── Sub Crítico → loop o redactor ──────────────────────────────────────────
    builder.add_conditional_edges(
        "sub_critico",
        routing_sub_critico,
        {
            "sub_redactor": "sub_redactor",
            "ejecutar_generacion_paralela": "ejecutar_generacion_paralela",
        },
    )

    # ── Rama HITL — revisión PRD por el LT ────────────────────────────────────
    builder.add_edge("sub_redactor", "persistir_prd")
    builder.add_edge("persistir_prd", "revisar_prd")

    builder.add_conditional_edges(
        "revisar_prd",
        routing_revisar_prd,
        {
            "finalizar_prd": "finalizar_prd",
            "ejecutar_generacion_paralela": "ejecutar_generacion_paralela",
        },
    )

    # ── Fin ────────────────────────────────────────────────────────────────────
    builder.add_edge("finalizar_prd", END)

    return builder.compile(checkpointer=checkpointer)
