"""Grafo 0 — Diagnóstico y Comprensión con WebSocket.

Implementación incremental (updates por fase):

T024 (US1):
  START → leer_contexto → validar_contenido →
    [inválido] → contenido_invalido → (routing) →
      ABANDONO/límite → terminar_sin_artefactos → END
      CORRECCION      → validar_contenido (loop)
    [válido]   → analizar_idea → persistir_se_diag → revisar_diagnostico

T032 (US2):
  CONFIRMACION → elaborar_comprension
  CORRECCION   → aplicar_corr_diag → persistir_se_diag
  ABANDONO     → terminar_sin_artefactos

T042 (US3):
  elaborar_comprension → persistir_se_comp → revisar_comprension →
    APROBACION → señalizar_elicitando → END
    CORRECCION → aplicar_corr_comp → persistir_se_comp
    ABANDONO   → terminar_sin_artefactos

T051 (US5):
  Inserta leer_adrs entre leer_contexto y validar_contenido.
  START → leer_contexto → leer_adrs → validar_contenido → ...

T060 (contexto proyecto):
  Inserta leer_contexto_proyecto entre leer_adrs y validar_contenido.
  START → leer_contexto → leer_adrs → leer_contexto_proyecto → validar_contenido → ...
"""
from __future__ import annotations

from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

from grafo_0.estado import Grafo0Estado

# Non-ASCII filename — import with alias for clarity
from grafo_0.nodos import señalizar_elicitando as _mod_señ
from grafo_0.nodos.analizar_idea import analizar_idea
from grafo_0.nodos.aplicar_corr_comp import aplicar_corr_comp
from grafo_0.nodos.aplicar_corr_diag import aplicar_corr_diag
from grafo_0.nodos.contenido_invalido import contenido_invalido, routing_contenido_invalido
from grafo_0.nodos.elaborar_comprension import elaborar_comprension
from grafo_0.nodos.leer_adrs import leer_adrs
from grafo_0.nodos.leer_contexto import leer_contexto
from grafo_0.nodos.leer_contexto_proyecto import leer_contexto_proyecto  # T060
from grafo_0.nodos.persistir_se_comp import persistir_se_comp
from grafo_0.nodos.persistir_se_diag import persistir_se_diag
from grafo_0.nodos.revisar_comprension import revisar_comprension, routing_revisar_comprension
from grafo_0.nodos.revisar_diagnostico import revisar_diagnostico, routing_revisar_diagnostico
from grafo_0.nodos.terminar_sin_artefactos import terminar_sin_artefactos
from grafo_0.nodos.validar_contenido import validar_contenido

_señalizar_elicitando = _mod_señ.señalizar_elicitando

# ---------------------------------------------------------------------------
# Arista condicional: contenido válido vs inválido
# ---------------------------------------------------------------------------


def _routing_validar_contenido(estado: Grafo0Estado) -> str:
    """Enruta según contenido_valido: True → analizar_idea, False → contenido_invalido."""
    if estado.get("contenido_valido", False):
        return "analizar_idea"
    return "contenido_invalido"


# ---------------------------------------------------------------------------
# compile_graph
# ---------------------------------------------------------------------------


def compile_graph(checkpointer: BaseCheckpointSaver[Any]) -> Any:
    """Compila el StateGraph del Grafo 0.

    Args:
        checkpointer: AsyncPostgresSaver en producción, InMemorySaver en tests.

    Returns:
        Grafo LangGraph compilado y listo para ainvoke / astream_events.
    """
    _retry_3x = RetryPolicy(max_attempts=3)

    builder: StateGraph[Any] = StateGraph(Grafo0Estado)

    # ── Nodos ─────────────────────────────────────────────────────────────────
    builder.add_node("leer_contexto", leer_contexto)  # type: ignore[call-overload]
    builder.add_node("leer_adrs", leer_adrs)          # type: ignore[call-overload]
    builder.add_node("leer_contexto_proyecto", leer_contexto_proyecto)  # type: ignore[call-overload]  # T060
    builder.add_node("validar_contenido", validar_contenido)  # type: ignore[call-overload]
    builder.add_node("contenido_invalido", contenido_invalido)  # type: ignore[call-overload]
    builder.add_node("terminar_sin_artefactos", terminar_sin_artefactos)  # type: ignore[call-overload]
    builder.add_node("analizar_idea", analizar_idea, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("persistir_se_diag", persistir_se_diag)  # type: ignore[call-overload]
    builder.add_node("revisar_diagnostico", revisar_diagnostico)  # type: ignore[call-overload]
    builder.add_node("aplicar_corr_diag", aplicar_corr_diag, retry_policy=_retry_3x)  # type: ignore[call-overload]
    # Fase 1 nodes (US3)
    builder.add_node("elaborar_comprension", elaborar_comprension, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("persistir_se_comp", persistir_se_comp)  # type: ignore[call-overload]
    builder.add_node("revisar_comprension", revisar_comprension)  # type: ignore[call-overload]
    builder.add_node("aplicar_corr_comp", aplicar_corr_comp, retry_policy=_retry_3x)  # type: ignore[call-overload]
    builder.add_node("señalizar_elicitando", _señalizar_elicitando)  # type: ignore[call-overload]

    # ── Aristas fijas ─────────────────────────────────────────────────────────
    builder.add_edge(START, "leer_contexto")
    builder.add_edge("leer_contexto", "leer_adrs")
    builder.add_edge("leer_adrs", "leer_contexto_proyecto")   # T060: inserted here
    builder.add_edge("leer_contexto_proyecto", "validar_contenido")

    # Contenido válido vs inválido
    builder.add_conditional_edges(
        "validar_contenido",
        _routing_validar_contenido,
        {
            "analizar_idea": "analizar_idea",
            "contenido_invalido": "contenido_invalido",
        },
    )

    # Loop de reformulación inválida (máx 3 intentos)
    builder.add_conditional_edges(
        "contenido_invalido",
        routing_contenido_invalido,
        {
            "validar_contenido": "validar_contenido",
            "terminar_sin_artefactos": "terminar_sin_artefactos",
        },
    )
    builder.add_edge("terminar_sin_artefactos", END)

    # ── Fase 0 ────────────────────────────────────────────────────────────────
    builder.add_edge("analizar_idea", "persistir_se_diag")
    builder.add_edge("persistir_se_diag", "revisar_diagnostico")

    builder.add_conditional_edges(
        "revisar_diagnostico",
        routing_revisar_diagnostico,
        {
            "elaborar_comprension": "elaborar_comprension",
            "terminar_sin_artefactos": "terminar_sin_artefactos",
            "aplicar_corr_diag": "aplicar_corr_diag",
        },
    )

    # Corrección diagnóstico → vuelve a persistir para re-emitir DIAGNOSTICO_ACTUALIZADO
    builder.add_edge("aplicar_corr_diag", "persistir_se_diag")

    # ── Fase 1 ────────────────────────────────────────────────────────────────
    builder.add_edge("elaborar_comprension", "persistir_se_comp")
    builder.add_edge("persistir_se_comp", "revisar_comprension")

    builder.add_conditional_edges(
        "revisar_comprension",
        routing_revisar_comprension,
        {
            "señalizar_elicitando": "señalizar_elicitando",
            "terminar_sin_artefactos": "terminar_sin_artefactos",
            "aplicar_corr_comp": "aplicar_corr_comp",
        },
    )

    # Corrección comprensión → vuelve a persistir para re-emitir COMPRENSION_ACTUALIZADA
    builder.add_edge("aplicar_corr_comp", "persistir_se_comp")

    # Aprobación → señaliza ELICITANDO y termina
    builder.add_edge("señalizar_elicitando", END)

    return builder.compile(checkpointer=checkpointer)

