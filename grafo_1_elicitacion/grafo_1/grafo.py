"""Grafo 1 — Elicitación Funcional con SSE y PostgreSQL checkpointer.

Topología:

START → leer_contexto_inicial → leer_adrs → evaluar_alcance
  → ejecutar_workers_paralelo → persistir_contexto → sub_critico
  → [completitud] → consolidar_gi → revisar_elicitacion (interrupt GI)
      → [confirmar_cierre] → señalizar_completado → END
      → [solicitar_ajustes] → consolidar_gi (loop)
  → [items_abiertos + preguntasPO > 0] → persistir_tanda → revisar_elicitacion (interrupt tanda)
      → [respuesta_tanda] → ejecutar_workers_paralelo (loop)
  → [items_abiertos + preguntasPO == 0] → ejecutar_workers_paralelo (loop sin PO)
      Sub Crítico respondió internamente; continúa sin pausa.

Loop de elicitación:
  ejecutar_workers_paralelo → persistir_contexto → sub_critico → ...
"""
from __future__ import annotations

from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

from grafo_1.estado import Grafo1Estado
from grafo_1.nodos.consolidar_gi import consolidar_gi
from grafo_1.nodos.evaluar_alcance import evaluar_alcance
from grafo_1.nodos.leer_adrs import leer_adrs
from grafo_1.nodos.leer_contexto_inicial import leer_contexto_inicial
from grafo_1.nodos.persistir_contexto import persistir_contexto
from grafo_1.nodos.persistir_tanda import persistir_tanda
from grafo_1.nodos.revisar_elicitacion import (
    revisar_elicitacion,
    routing_revisar_elicitacion,
)
from grafo_1.nodos.sub_critico import routing_sub_critico, sub_critico
from grafo_1.nodos.workers import ejecutar_workers_paralelo

import grafo_1.nodos.señalizar_completado as _mod_señ

_señalizar_completado = _mod_señ.señalizar_completado


# ---------------------------------------------------------------------------
# Arista condicional: ¿el grafo debe continuar o ha tenido error?
# ---------------------------------------------------------------------------


def _routing_inicio(estado: Grafo1Estado) -> str:
    """Enruta según si el contexto inicial cargó correctamente."""
    if estado.get("fase_actual") == "ERROR":
        return END
    return "leer_adrs"


# ---------------------------------------------------------------------------
# compile_graph
# ---------------------------------------------------------------------------


def compile_graph(checkpointer: BaseCheckpointSaver[Any]) -> Any:
    """Compila el StateGraph del Grafo 1.

    Args:
        checkpointer: AsyncPostgresSaver en producción, InMemorySaver en tests.

    Returns:
        Grafo LangGraph compilado y listo para ainvoke / astream_events.
    """
    _retry_3x = RetryPolicy(max_attempts=3)

    builder: StateGraph[Any] = StateGraph(Grafo1Estado)

    # ── Nodos ──────────────────────────────────────────────────────────────
    builder.add_node("leer_contexto_inicial", leer_contexto_inicial)  # type: ignore[call-overload]
    builder.add_node("leer_adrs", leer_adrs)  # type: ignore[call-overload]
    builder.add_node("evaluar_alcance", evaluar_alcance, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("ejecutar_workers_paralelo", ejecutar_workers_paralelo, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("persistir_contexto", persistir_contexto, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("sub_critico", sub_critico, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("persistir_tanda", persistir_tanda)  # type: ignore[call-overload]
    builder.add_node("revisar_elicitacion", revisar_elicitacion)  # type: ignore[call-overload]
    builder.add_node("consolidar_gi", consolidar_gi, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("señalizar_completado", _señalizar_completado)  # type: ignore[call-overload]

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
    builder.add_edge("ejecutar_workers_paralelo", "persistir_contexto")
    builder.add_edge("persistir_contexto", "sub_critico")

    # Sub Crítico → completitud, interrupt PO, o continuar sin PO
    builder.add_conditional_edges(
        "sub_critico",
        routing_sub_critico,
        {
            "consolidar_gi": "consolidar_gi",
            "persistir_tanda": "persistir_tanda",
            "ejecutar_workers_paralelo": "ejecutar_workers_paralelo",
        },
    )

    # ── Rama HITL — tanda de preguntas ────────────────────────────────────
    builder.add_edge("persistir_tanda", "revisar_elicitacion")

    builder.add_conditional_edges(
        "revisar_elicitacion",
        routing_revisar_elicitacion,
        {
            # PO respondió preguntas → re-ejecutar workers con la respuesta como contexto adicional
            "ejecutar_workers_paralelo": "ejecutar_workers_paralelo",
            # PO confirmó cierre del GI Borrador → terminar
            "señalizar_completado": "señalizar_completado",
            # PO pidió ajustes al GI → re-consolidar
            "consolidar_gi": "consolidar_gi",
        },
    )

    # ── Rama GI Borrador → revisión PO ────────────────────────────────────
    # consolidar_gi crea el interrupt de revisión, después revisar_elicitacion procesa la resp.
    builder.add_edge("consolidar_gi", "revisar_elicitacion")

    # ── Fin ────────────────────────────────────────────────────────────────
    builder.add_edge("señalizar_completado", END)

    return builder.compile(checkpointer=checkpointer)
