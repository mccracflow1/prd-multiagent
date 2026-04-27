"""Estado del Grafo 1 — TypedDict para LangGraph AsyncPostgresSaver.

El Grafo 1 ejecuta un loop de elicitación con 8 workers especializados.
El estado persiste entre rondas via PostgreSQL checkpointer.
"""
from __future__ import annotations

from typing import Any

from typing_extensions import TypedDict


class Grafo1Estado(TypedDict):
    """Estado completo del Grafo 1 entre nodos.

    Persiste en PostgreSQL via AsyncPostgresSaver.
    Los campos se populan progresivamente durante la ejecución del loop.
    """

    # --- Identificadores ---
    feature_id: str  # UUID de la feature (= thread_id del checkpointer)
    proyecto_id: str  # UUID del proyecto

    # --- Contexto inicial (leído desde MCP via Tool Contexto) ---
    se_diag: dict[str, Any] | None  # Artefacto SE_DIAG del Grafo 0
    se_comp: dict[str, Any] | None  # Artefacto SE_COMP del Grafo 0

    # --- ADRs cargados al inicio (solo lectura, Grafo 1 no escribe ADRs) ---
    adrs_contexto: list[dict[str, Any]]  # Lista de ADRs GLOBAL+PROYECTO+FEATURE

    # --- Plan de activación de workers ---
    plan_activacion: list[dict[str, Any]]  # Lista de {worker, estado, justificacion}
    workers_activos: list[str]  # Nombres de workers con estado ACTIVO

    # --- Sesión de elicitación ---
    sesion_id: str | None  # UUID de la sesión de elicitación registrada en MCP

    # --- Loop de rondas ---
    ronda_actual: int  # Número de ronda actual (empieza en 1)
    contexto_acumulado: dict[str, Any]  # Contexto acumulado de todas las rondas
    aportes_ronda: list[dict[str, Any]]  # Aportes de la ronda actual (resetea por ronda)
    items_abiertos: list[str]  # Items abiertos identificados por Sub Crítico
    items_cerrados: list[str]  # Items cerrados confirmados por Sub Crítico
    workers_con_items_abiertos: list[str]  # Workers propietarios de ítems abiertos en esta ronda
    rondas_sin_progreso: int  # Contador de rondas sin progreso (para escalar)
    preguntas_delegadas: dict[str, list[dict[str, Any]]]  # worker → preguntas que Sub Crítico delegó

    # --- HITL — tanda de preguntas ---
    interrupt_id_tanda: str | None  # UUID del InterruptHITL activo (TANDA_PREGUNTAS)
    tanda_id: str | None  # UUID de la TandaPreguntas persistida en MCP
    respuesta_po: dict[str, Any] | None  # Respuesta del PO al reanudar

    # --- GI Borrador ---
    gi_borrador: dict[str, Any] | None  # GI Borrador consolidado
    gi_artefacto_id: str | None  # UUID del ArtefactoMemoriaAgente GI_BORRADOR en MCP

    # --- Control de flujo ---
    completitud_alcanzada: bool  # True cuando Sub Crítico declara completitud total
    po_confirmo_cierre: bool  # True cuando PO confirmó cierre en pantalla S4
    po_solicito_ajustes: bool  # True cuando PO pidió ajustes al GI Borrador
    ajustes_po: str | None  # Texto de ajustes del PO al GI Borrador

    # --- Estado de ejecución ---
    fase_actual: str  # "INICIANDO" | "LOOP" | "REVISION_GI" | "COMPLETADO" | "ERROR"
    error_mensaje: str | None  # Mensaje de error si fase_actual="ERROR"
    reintentos_llm: int  # Contador acumulado de reintentos LLM


def estado_inicial(
    feature_id: str,
    proyecto_id: str = "",
) -> Grafo1Estado:
    """Retorna el estado inicial para lanzar el Grafo 1.

    El Grafo 1 no recibe datos de la feature directamente — los lee desde MCP
    (SE_DIAG y SE_COMP que el Grafo 0 dejó disponibles). Solo necesita el
    feature_id para identificar la sesión y el thread_id del checkpointer.
    """
    return Grafo1Estado(
        feature_id=feature_id,
        proyecto_id=proyecto_id,
        se_diag=None,
        se_comp=None,
        adrs_contexto=[],
        plan_activacion=[],
        workers_activos=[],
        sesion_id=None,
        ronda_actual=0,
        contexto_acumulado={},
        aportes_ronda=[],
        items_abiertos=[],
        items_cerrados=[],
        workers_con_items_abiertos=[],
        rondas_sin_progreso=0,
        preguntas_delegadas={},
        interrupt_id_tanda=None,
        tanda_id=None,
        respuesta_po=None,
        gi_borrador=None,
        gi_artefacto_id=None,
        completitud_alcanzada=False,
        po_confirmo_cierre=False,
        po_solicito_ajustes=False,
        ajustes_po=None,
        fase_actual="INICIANDO",
        error_mensaje=None,
        reintentos_llm=0,
    )
