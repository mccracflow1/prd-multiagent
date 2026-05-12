"""Estado del grafo 4 (TypedDict compartido entre todos los nodos)."""
from __future__ import annotations
from typing import TypedDict


class Grafo4Estado(TypedDict, total=False):
    # ── Identificadores ───────────────────────────────────────────────────────
    feature_id: str          # UUID del feature
    proyecto_id: str         # UUID del proyecto
    prd_id: str              # UUID del PRD (= thread_id del checkpointer)

    # ── Selección de HUs ─────────────────────────────────────────────────────
    hu_ids_seleccionadas: list[str]   # IDs enviados por el LT al lanzar

    # ── Contexto leído al inicio ──────────────────────────────────────────────
    hus_seleccionadas: list[dict]     # HUs del lote (full objects)
    hus_todas: list[dict]             # Todas las HUs del feature (para Sub Consistencia)
    gi_borrador: dict | None          # GI Borrador del Grafo 1 (contexto de negocio original)
    gi_final: dict | None             # GI Final del Grafo 2 (arquitectura técnica aprobada)
    plan_desarrollo: dict | None      # Plan de Desarrollo del Grafo 3 (componentes + HU breakdown)
    adrs_contexto: list[dict]         # ADRs GLOBAL + PROYECTO + FEATURE
    prds_existentes: list[dict]       # Todos los PRDs del feature (para Sub Consistencia)

    # ── Generación ────────────────────────────────────────────────────────────
    secciones_prd: dict[str, str]     # worker → markdown de la sección
    mapa_conflictos: dict             # {detectados: [...], resueltos: [...]}
    prd_markdown: str | None          # PRD ensamblado completo (después de Sub Redactor)
    ronda_generacion: int             # Empieza en 0, se incrementa por ciclo
    workers_afectados: list[str]      # Workers que deben correr (vacío = todos)

    # ── Campos temporales entre ejecutar_generacion_paralela y merge_secciones ─
    # Deben declararse aquí para que LangGraph los gestione como canales de estado.
    # merge_secciones los consume y los resetea a {} / {} al final de cada ronda.
    _secciones_nuevas: dict[str, str]   # secciones generadas en la ronda actual
    _mapa_conflictos_crudo: dict        # mapa de conflictos sin fusionar

    # ── Sub Crítico ───────────────────────────────────────────────────────────
    implementable: bool
    secciones_problematicas: list[str]    # secciones con ítems abiertos
    conflictos_sin_resolver: list[str]    # IDs de conflictos sin resolver

    # ── HITL ──────────────────────────────────────────────────────────────────
    interrupt_id_prd: str | None
    lt_aprobo_prd: bool
    lt_solicito_revision_puntual: bool
    lt_solicito_reconstruir: bool
    comentarios_lt: dict[str, str]    # seccion → comentario (REVISION_PUNTUAL)
    notas_reconstruir: str | None     # notas del LT (RECONSTRUIR)

    # ── Control de flujo ──────────────────────────────────────────────────────
    fase_actual: str          # "INICIANDO"|"LEYENDO_CONTEXTO"|"GENERANDO"|"REVISION_LT"|"COMPLETADO"|"ERROR"
    error_mensaje: str | None


def estado_inicial(
    prd_id: str,
    feature_id: str,
    hu_ids: list[str],
    proyecto_id: str = "",
) -> Grafo4Estado:
    """Construye el estado inicial para una nueva ejecución del Grafo 4."""
    return Grafo4Estado(
        prd_id=prd_id,
        feature_id=feature_id,
        proyecto_id=proyecto_id,
        hu_ids_seleccionadas=hu_ids,
        fase_actual="INICIANDO",
        hus_seleccionadas=[],
        hus_todas=[],
        gi_borrador=None,
        gi_final=None,
        plan_desarrollo=None,
        adrs_contexto=[],
        prds_existentes=[],
        secciones_prd={},
        mapa_conflictos={"detectados": [], "resueltos": []},
        prd_markdown=None,
        ronda_generacion=0,
        workers_afectados=[],
        _secciones_nuevas={},
        _mapa_conflictos_crudo={},
        implementable=False,
        secciones_problematicas=[],
        conflictos_sin_resolver=[],
        interrupt_id_prd=None,
        lt_aprobo_prd=False,
        lt_solicito_revision_puntual=False,
        lt_solicito_reconstruir=False,
        comentarios_lt={},
        notas_reconstruir=None,
        error_mensaje=None,
    )
