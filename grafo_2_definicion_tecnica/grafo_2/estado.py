"""Estado del Grafo 2 — TypedDict para LangGraph AsyncPostgresSaver.

El Grafo 2 ejecuta un loop de definición técnica con hasta 8 workers especializados.
El estado persiste entre rondas via PostgreSQL checkpointer.
Actor HITL: LT (Líder Técnico). Dos interrupts: TANDA_PREGUNTAS y GI_REVISION.
"""
from __future__ import annotations

from typing import Any

from typing_extensions import TypedDict


class Grafo2Estado(TypedDict):
    """Estado completo del Grafo 2 entre nodos.

    Persiste en PostgreSQL via AsyncPostgresSaver.
    Los campos se populan progresivamente durante la ejecución del loop.
    """

    # --- Identificadores ---
    feature_id: str  # UUID de la feature (= thread_id del checkpointer)
    proyecto_id: str  # UUID del proyecto

    # --- Contexto inicial (leído desde MCP) ---
    gi_borrador: dict[str, Any] | None  # GI Borrador del Grafo 1 (GI_BORRADOR)
    se_diag: dict[str, Any] | None     # SE_DIAG del Grafo 0 (referencia funcional)
    se_comp: dict[str, Any] | None     # SE_COMP del Grafo 0 (referencia funcional)
    repo_url: str | None               # URL del repositorio existente (BROWNFIELD)
    repo_context: dict[str, Any] | None  # Estructura del repo clonado (tree, manifests, README)

    # --- Clasificación del desarrollo ---
    tipo_desarrollo: str  # "GREENFIELD" | "BROWNFIELD" | "BROWNFIELD_PROBABLE"

    # --- ADRs cargados al inicio (Grafo 2 puede escribir ADRs) ---
    adrs_contexto: list[dict[str, Any]]  # ADRs GLOBAL + PROYECTO + FEATURE

    # --- Plan de activación de workers ---
    plan_activacion: list[dict[str, Any]]  # Lista de {worker, estado, justificacion}
    workers_activos: list[str]             # Nombres de workers con estado ACTIVO

    # --- Loop de rondas ---
    ronda_actual: int                     # Número de ronda actual (empieza en 1)
    contexto_acumulado: dict[str, Any]    # Contexto acumulado de todas las rondas
    aportes_ronda: list[dict[str, Any]]   # Aportes de la ronda actual (resetea por ronda)
    items_abiertos: list[str]             # Items abiertos identificados por Sub Crítico
    items_cerrados: list[str]             # Items cerrados confirmados por Sub Crítico
    workers_con_items_abiertos: list[str] # Workers propietarios de ítems abiertos en esta ronda
    rondas_sin_progreso: int              # Contador de rondas sin progreso
    preguntas_delegadas: dict[str, list[dict[str, Any]]]  # worker → preguntas delegadas

    # --- Sesión de definición técnica (MCP) ---
    sesion_id: str | None  # UUID de la SesionElicitacion registrada en MCP para el Grafo 2

    # --- HITL — tanda de preguntas técnicas ---
    interrupt_id_tanda: str | None  # UUID del InterruptHITL activo (TANDA_PREGUNTAS)
    tanda_id: str | None            # UUID de la TandaPreguntas persistida en MCP (distinto de interrupt_id)
    respuesta_lt: dict[str, Any] | None  # Respuesta del LT al reanudar
    items_confirmados_lt: list[str]      # Ítems cerrados explícitamente por el LT (acumulativo)

    # --- GI Final ---
    gi_final: dict[str, Any] | None        # GI Final consolidado
    gi_final_artefacto_id: str | None      # UUID del ArtefactoMemoriaAgente GI_FINAL en MCP

    # --- ADRs escritos por el Grafo 2 ---
    adrs_escritos: list[dict[str, Any]]    # ADRs FORMALES y DECISION_IMPLEMENTACION

    # --- HITL — revisión GI Final ---
    interrupt_id_revision: str | None  # UUID del InterruptHITL activo (GI_REVISION)
    lt_conforme: bool                   # True cuando LT aprobó el GI Final
    lt_solicito_ajustes: bool           # True cuando LT pidió ajustes al GI Final
    ajustes_lt: str | None             # Texto de ajustes del LT al GI Final
    secciones_ajustadas: list[str]     # Secciones que el LT indicó para re-ejecutar workers

    # --- Control de flujo ---
    completitud_alcanzada: bool   # True cuando Sub Crítico declara completitud total
    gi_final_pendiente: bool      # True cuando se señalizó GI_FINAL_PENDIENTE al API

    # --- Estado de ejecución ---
    fase_actual: str        # "INICIANDO"|"LOOP"|"REVISION_GI"|"COMPLETADO"|"ERROR"
    error_mensaje: str | None
    reintentos_llm: int


def estado_inicial(
    feature_id: str,
    proyecto_id: str = "",
    repo_url: str | None = None,
) -> Grafo2Estado:
    """Retorna el estado inicial para lanzar el Grafo 2.

    El Grafo 2 lee el GI Borrador desde MCP (lo dejó el Grafo 1).
    Solo necesita feature_id para el thread_id del checkpointer.
    """
    return Grafo2Estado(
        feature_id=feature_id,
        proyecto_id=proyecto_id,
        gi_borrador=None,
        se_diag=None,
        se_comp=None,
        repo_url=repo_url,
        repo_context=None,
        tipo_desarrollo="GREENFIELD",
        adrs_contexto=[],
        plan_activacion=[],
        workers_activos=[],
        ronda_actual=0,
        contexto_acumulado={},
        aportes_ronda=[],
        items_abiertos=[],
        items_cerrados=[],
        workers_con_items_abiertos=[],
        rondas_sin_progreso=0,
        preguntas_delegadas={},
        sesion_id=None,
        interrupt_id_tanda=None,
        tanda_id=None,
        respuesta_lt=None,
        items_confirmados_lt=[],
        gi_final=None,
        gi_final_artefacto_id=None,
        adrs_escritos=[],
        interrupt_id_revision=None,
        lt_conforme=False,
        lt_solicito_ajustes=False,
        ajustes_lt=None,
        secciones_ajustadas=[],
        completitud_alcanzada=False,
        gi_final_pendiente=False,
        fase_actual="INICIANDO",
        error_mensaje=None,
        reintentos_llm=0,
    )
