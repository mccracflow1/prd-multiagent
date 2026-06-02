"""Estado del Grafo 0 — TypedDict para LangGraph AsyncPostgresSaver.

Zero LangGraph imports en este archivo: el TypedDict es puro Python typing.
"""
from __future__ import annotations

from typing import Any

from typing_extensions import TypedDict


class Grafo0Estado(TypedDict):
    """Estado completo del Grafo 0 entre nodos.

    Persiste en PostgreSQL via AsyncPostgresSaver.
    Todos los campos se populan progresivamente durante la ejecución.
    """

    # --- Identificadores ---
    feature_id: str  # UUID de la feature (= thread_id del checkpointer)
    proyecto_id: str  # UUID del proyecto

    # --- Payload de la idea (leído via MCP Tool Contexto) ---
    titulo_idea: str
    descripcion_idea: str
    lt_responsable_id: str

    # --- ADRs cargados al inicio (cached, no re-fetch) ---
    adrs_contexto: list[dict[str, Any]]  # Lista TOON-formatted ADRs GLOBAL+PROYECTO

    # --- Contexto del proyecto (cargado al inicio, cached) ---
    features_existentes: list[dict[str, Any]]  # Otras features del proyecto (backlog)
    se_diag_previo: dict[str, Any] | None       # SE_DIAG previo si es re-diagnóstico
    se_comp_previo: dict[str, Any] | None       # SE_COMP previo si es re-diagnóstico
    gi_previo: dict[str, Any] | None            # GI_BORRADOR o GI_FINAL previo
    componentes_proyecto: list[dict[str, Any]]  # Componentes técnicos del proyecto

    # --- Validación de contenido ---
    contenido_valido: bool  # True si el payload es una idea de software válida
    intentos_contenido_invalido: int  # Contador de reformulaciones inválidas (max=3)

    # --- Artefacto SE_DIAG (Fase 0) ---
    se_diag: dict[str, Any] | None  # Estructura completa del diagnóstico
    interrupt_id_diag: str | None  # UUID del InterruptHITL activo en Fase 0
    diagnostico_confirmado: bool  # True cuando PO envió CONFIRMACION

    # --- Correcciones PO en Fase 0 ---
    correcciones_diag: str | None  # Texto libre del PO (última corrección)

    # --- Campos para actualización de idea (FR-020) ---
    titulo_idea_actualizado: str | None  # Nuevo título si PO lo corrigió
    descripcion_idea_actualizada: str | None  # Nueva descripción si PO la corrigió

    # --- Artefacto SE_COMP (Fase 1) ---
    se_comp: dict[str, Any] | None  # Estructura completa de la comprensión
    interrupt_id_comp: str | None  # UUID del InterruptHITL activo en Fase 1
    comprension_aprobada: bool  # True cuando PO envió APROBACION

    # --- Correcciones PO en Fase 1 ---
    correcciones_comp: str | None  # Texto libre del PO (última corrección)

    # --- Campos internos de routing (no en data model público) ---
    # Almacenan la última respuesta PO a un interrupt para que la arista
    # condicional pueda leer el tipo (CORRECCION / CONFIRMACION / ABANDONO).
    _respuesta_contenido_invalido: dict[str, Any] | None  # Respuesta PO a CONTENIDO_INVALIDO interrupt

    # --- Estado de ejecución ---
    fase_actual: str  # "PRE_VALIDACION" | "FASE_0" | "FASE_1" | "COMPLETADO" | ...
    error_mensaje: str | None  # Mensaje de error si fase_actual="ERROR"
    reintentos_llm: int  # Contador acumulado de reintentos LLM


def estado_inicial(
    feature_id: str,
    titulo_idea: str = "",
    descripcion_idea: str = "",
    proyecto_id: str = "",
    lt_responsable_id: str = "",
) -> Grafo0Estado:
    """Retorna el estado inicial para lanzar el grafo.

    Los datos de la feature (titulo_idea, descripcion_idea, proyecto_id,
    lt_responsable_id) son inyectados por el lanzador desde el cuerpo del
    request POST /features/{id}/lanzar.  El nodo leer_contexto NO realiza
    una llamada MCP para obtenerlos; simplemente los confirma desde el estado.
    """
    return Grafo0Estado(
        feature_id=feature_id,
        proyecto_id=proyecto_id,
        titulo_idea=titulo_idea,
        descripcion_idea=descripcion_idea,
        lt_responsable_id=lt_responsable_id,
        adrs_contexto=[],
        features_existentes=[],
        se_diag_previo=None,
        se_comp_previo=None,
        gi_previo=None,
        componentes_proyecto=[],
        contenido_valido=False,
        intentos_contenido_invalido=0,
        se_diag=None,
        interrupt_id_diag=None,
        diagnostico_confirmado=False,
        correcciones_diag=None,
        titulo_idea_actualizado=None,
        descripcion_idea_actualizada=None,
        se_comp=None,
        interrupt_id_comp=None,
        comprension_aprobada=False,
        correcciones_comp=None,
        _respuesta_contenido_invalido=None,
        fase_actual="PRE_VALIDACION",
        error_mensaje=None,
        reintentos_llm=0,
    )
