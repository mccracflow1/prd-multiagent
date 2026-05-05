"""Grafo 3 — Generación de Historias de Usuario con WebSocket y PostgreSQL checkpointer.

Topología:

START → leer_contexto_inicial → leer_adrs → generar_plan_hu → persistir_plan
  → revisar_plan (interrupt PLAN_REVISION)
      → [APROBAR_PLAN]  → ejecutar_workers_paralelo → sub_critico
          → [completitud] → persistir_hus → revisar_hus (interrupt HU_REVISION)
              → [APROBAR_HUS]         → señalizar_hu_aprobadas → END
              → [SOLICITAR_ITERACION] → ejecutar_workers_paralelo (loop iteración)
          → [sin completitud] → ejecutar_workers_paralelo (loop)
      → [RECHAZAR_PLAN] → generar_plan_hu (re-planificar con feedback)
"""
from __future__ import annotations

from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

from grafo_3.estado import Grafo3Estado
from grafo_3.nodos.generar_plan_hu import generar_plan_hu
from grafo_3.nodos.leer_adrs import leer_adrs
from grafo_3.nodos.leer_contexto_inicial import leer_contexto_inicial
from grafo_3.nodos.persistir_hus import persistir_hus
from grafo_3.nodos.persistir_plan import persistir_plan
from grafo_3.nodos.revisar_hus import revisar_hus, routing_revisar_hus
from grafo_3.nodos.revisar_plan import revisar_plan, routing_revisar_plan
from grafo_3.nodos.sub_critico import routing_sub_critico, sub_critico
from grafo_3.nodos.workers import ejecutar_workers_paralelo

import grafo_3.nodos.señalizar_hu_aprobadas as _mod_señ

_señalizar_hu_aprobadas = _mod_señ.señalizar_hu_aprobadas


# ---------------------------------------------------------------------------
# Arista condicional: ¿el grafo debe continuar o ha tenido error?
# ---------------------------------------------------------------------------


def _routing_inicio(estado: Grafo3Estado) -> str:
    """Enruta según si el contexto inicial cargó correctamente."""
    if estado.get("fase_actual") == "ERROR":
        return END
    return "leer_adrs"


# ---------------------------------------------------------------------------
# compile_graph
# ---------------------------------------------------------------------------


def compile_graph(checkpointer: BaseCheckpointSaver[Any]) -> Any:
    """Compila el StateGraph del Grafo 3.

    Args:
        checkpointer: AsyncPostgresSaver en producción, InMemorySaver en tests.

    Returns:
        Grafo LangGraph compilado y listo para ainvoke / astream_events.
    """
    _retry_3x = RetryPolicy(max_attempts=3)

    builder: StateGraph[Any] = StateGraph(Grafo3Estado)

    # ── Nodos ──────────────────────────────────────────────────────────────
    builder.add_node("leer_contexto_inicial", leer_contexto_inicial)  # type: ignore[call-overload]
    builder.add_node("leer_adrs", leer_adrs)  # type: ignore[call-overload]
    builder.add_node("generar_plan_hu", generar_plan_hu, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("persistir_plan", persistir_plan)  # type: ignore[call-overload]
    builder.add_node("revisar_plan", revisar_plan)  # type: ignore[call-overload]
    builder.add_node("ejecutar_workers_paralelo", ejecutar_workers_paralelo, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("sub_critico", sub_critico, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("persistir_hus", persistir_hus)  # type: ignore[call-overload]
    builder.add_node("revisar_hus", revisar_hus)  # type: ignore[call-overload]
    builder.add_node("señalizar_hu_aprobadas", _señalizar_hu_aprobadas)  # type: ignore[call-overload]

    # ── Aristas fijas ──────────────────────────────────────────────────────
    builder.add_edge(START, "leer_contexto_inicial")

    # Condicional: si error en carga de contexto → END
    builder.add_conditional_edges(
        "leer_contexto_inicial",
        _routing_inicio,
        {"leer_adrs": "leer_adrs", END: END},
    )

    builder.add_edge("leer_adrs", "generar_plan_hu")

    # ── Rama planificación ─────────────────────────────────────────────────
    # generar_plan_hu → persistir_plan → revisar_plan
    builder.add_edge("generar_plan_hu", "persistir_plan")
    builder.add_edge("persistir_plan", "revisar_plan")

    # revisar_plan: APROBAR_PLAN → workers | RECHAZAR_PLAN → re-planificar
    builder.add_conditional_edges(
        "revisar_plan",
        routing_revisar_plan,
        {
            "ejecutar_workers_paralelo": "ejecutar_workers_paralelo",
            "generar_plan_hu": "generar_plan_hu",  # re-planificar con feedback
        },
    )

    # ── Loop principal: workers → sub_critico ─────────────────────────────
    builder.add_edge("ejecutar_workers_paralelo", "sub_critico")

    # Sub Crítico → completitud → persistir_hus | continuar loop
    builder.add_conditional_edges(
        "sub_critico",
        routing_sub_critico,
        {
            "persistir_hus": "persistir_hus",
            "ejecutar_workers_paralelo": "ejecutar_workers_paralelo",
        },
    )

    # ── Rama HITL — revisión HUs por el PO ───────────────────────────────
    builder.add_edge("persistir_hus", "revisar_hus")

    builder.add_conditional_edges(
        "revisar_hus",
        routing_revisar_hus,
        {
            # PO aprobó → señalizar y cerrar
            "señalizar_hu_aprobadas": "señalizar_hu_aprobadas",
            # PO pidió iteración → nueva ronda de workers
            "ejecutar_workers_paralelo": "ejecutar_workers_paralelo",
        },
    )

    # ── Fin ────────────────────────────────────────────────────────────────
    builder.add_edge("señalizar_hu_aprobadas", END)

    return builder.compile(checkpointer=checkpointer)
