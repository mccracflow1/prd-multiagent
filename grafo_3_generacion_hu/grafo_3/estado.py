"""Estado del Grafo 3 — TypedDict para LangGraph AsyncPostgresSaver.

El Grafo 3 ejecuta la generación de Historias de Usuario (HU) con criterios Gherkin.
Topología:
  leer_contexto_inicial → leer_adrs → generar_plan_hu → persistir_plan
  → revisar_plan (HITL PLAN_REVISION)
  → ejecutar_workers_paralelo → sub_critico → persistir_hus
  → revisar_hus (HITL HU_REVISION)
  → señalizar_hu_aprobadas → END

Actor HITL: PO (Product Owner).
Dos interrupts: PLAN_REVISION (aprueba el plan de HUs) y HU_REVISION (aprueba las HUs generadas).
"""
from __future__ import annotations

from typing import Any

from typing_extensions import TypedDict


class Grafo3Estado(TypedDict):
    """Estado completo del Grafo 3 entre nodos.

    Persiste en PostgreSQL via AsyncPostgresSaver.
    Los campos se populan progresivamente durante la ejecución.
    """

    # --- Identificadores ---
    feature_id: str   # UUID de la feature (= thread_id del checkpointer)
    proyecto_id: str  # UUID del proyecto

    # --- Contexto inicial (leído desde MCP) ---
    gi_final: dict[str, Any] | None       # GI Final del Grafo 2 (GI_FINAL) — base de las HUs
    gi_borrador: dict[str, Any] | None    # GI Borrador del Grafo 1 — referencia funcional

    # --- ADRs cargados al inicio (Grafo 3 solo lee ADRs) ---
    adrs_contexto: list[dict[str, Any]]   # ADRs GLOBAL + PROYECTO + FEATURE

    # --- Plan de Desarrollo (Sub Planificador) ---
    plan_id: str | None                   # UUID del PlanDesarrollo persistido en MCP
    plan_desarrollo: dict[str, Any] | None  # Contenido del plan {objetivos, componentes}
    total_hus_estimadas: int              # Estimación total de HUs

    # --- Workers activos (derivados del plan) ---
    workers_activos: list[str]            # Nombres de workers con componente asignado

    # --- HITL — revisión del plan (PLAN_REVISION) ---
    interrupt_id_plan: str | None         # UUID del InterruptHITL activo (PLAN_REVISION)
    po_aprobo_plan: bool                  # True cuando el PO aprobó el plan
    po_rechazo_plan: bool                 # True cuando el PO rechazó el plan (re-planificar)
    ajustes_plan_po: str | None           # Feedback del PO al rechazar el plan

    # --- HUs generadas ---
    hus_generadas: list[dict[str, Any]]   # Lista de HUs creadas (HistoriaUsuarioRead)
    ronda_actual: int                     # Ronda de generación/iteración (empieza en 1)
    aportes_ronda: list[dict[str, Any]]   # Aportes de los workers en la ronda actual

    # --- Sub Crítico ---
    items_abiertos: list[str]             # HUs con cobertura insuficiente
    items_cerrados: list[str]             # HUs validadas por el Sub Crítico
    workers_con_items_abiertos: list[str]  # Workers con HUs aún por mejorar
    rondas_sin_progreso: int              # Contador de rondas sin progreso
    completitud_alcanzada: bool           # True cuando Sub Crítico declara cobertura completa

    # --- HITL — revisión de HUs (HU_REVISION) ---
    interrupt_id_hus: str | None          # UUID del InterruptHITL activo (HU_REVISION)
    po_aprobo_hus: bool                   # True cuando el PO aprobó las HUs
    po_solicito_iteracion: bool           # True cuando el PO pidió iteración
    hus_en_iteracion: list[str]           # IDs de HUs marcadas EN_ITERACION por el PO
    comentarios_po: dict[str, str]        # hu_id → comentario del PO

    # --- Control de flujo ---
    hu_aprobadas_pendiente: bool          # True cuando se señalizó HU_APROBADAS al API
    fase_actual: str                      # "INICIANDO"|"PLANIFICANDO"|"GENERANDO"|"REVISION_HU"|"COMPLETADO"|"ERROR"
    error_mensaje: str | None
    reintentos_llm: int


def estado_inicial(
    feature_id: str,
    proyecto_id: str = "",
) -> Grafo3Estado:
    """Retorna el estado inicial para lanzar el Grafo 3.

    El Grafo 3 lee el GI Final desde MCP (lo dejó el Grafo 2).
    Solo necesita feature_id para el thread_id del checkpointer.
    """
    return Grafo3Estado(
        feature_id=feature_id,
        proyecto_id=proyecto_id,
        gi_final=None,
        gi_borrador=None,
        adrs_contexto=[],
        plan_id=None,
        plan_desarrollo=None,
        total_hus_estimadas=0,
        workers_activos=[],
        interrupt_id_plan=None,
        po_aprobo_plan=False,
        po_rechazo_plan=False,
        ajustes_plan_po=None,
        hus_generadas=[],
        ronda_actual=0,
        aportes_ronda=[],
        items_abiertos=[],
        items_cerrados=[],
        workers_con_items_abiertos=[],
        rondas_sin_progreso=0,
        completitud_alcanzada=False,
        interrupt_id_hus=None,
        po_aprobo_hus=False,
        po_solicito_iteracion=False,
        hus_en_iteracion=[],
        comentarios_po={},
        hu_aprobadas_pendiente=False,
        fase_actual="INICIANDO",
        error_mensaje=None,
        reintentos_llm=0,
    )
