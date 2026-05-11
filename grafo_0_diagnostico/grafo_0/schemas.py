"""Schemas Pydantic v2 para los artefactos del Grafo 0.

Definidos en data-model.md:
- SeDiag    — Diagnóstico de idea (4 secciones + conflictosADR)
- SeComp    — Comprensión completa (5 dimensiones obligatorias, SC-010)
- RespuestaHITLRequest / RespuestaHITLResponse — schemas HTTP
"""
from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# SE_DIAG — sub-modelos
# ---------------------------------------------------------------------------


class VacioDetectado(BaseModel):
    """Información faltante que bloquea el desarrollo."""

    area: str = Field(min_length=1)
    descripcion: str = Field(min_length=5)


class SupuestoImplicito(BaseModel):
    """Asunción no declarada y su riesgo."""

    supuesto: str = Field(min_length=5)
    riesgo: str = Field(min_length=5)


class ContraccionDetectada(BaseModel):
    """Elementos en contradicción dentro de la idea."""

    descripcion: str = Field(min_length=5)
    elementos: str = Field(min_length=5)


class EvaluacionAlcance(BaseModel):
    """Veredicto de alcance: FEATURE, EPICO o TAREA."""

    tipo: Literal["FEATURE", "EPICO", "TAREA"]
    justificacion: str = Field(min_length=10)
    recomendacion: str | None = None  # Solo si tipo=EPICO o TAREA


class ConflictoADR(BaseModel):
    """ADR vigente en conflicto con la idea."""

    adr_referencia: str  # Título del ADR
    tipo_conflicto: str  # "CONTRADICE" | "REPITE" | "EXTIENDE"
    descripcion: str


# ---------------------------------------------------------------------------
# SE_DIAG — schema principal
# ---------------------------------------------------------------------------


class SubfeatureSugerida(BaseModel):
    """Feature atómica sugerida cuando la idea es clasificada como ÉPICO.

    Cada ítem representa una unidad de trabajo independiente y desplegable.
    Solo se incluye cuando evaluacionAlcance.tipo == "EPICO".
    """

    titulo: str = Field(
        min_length=5,
        description="Título imperativo que describe QUÉ se construye. Ej: 'Implementar conversión de divisas en tiempo real'. Sin mencionar el nombre del épico padre.",
    )
    descripcion: str = Field(
        min_length=20,
        description="Descripción orientada a la construcción: qué debe hacer exactamente esta feature, criterios de aceptación mínimos, y qué tecnología o integración involucra. Redactada en términos del equipo de desarrollo.",
    )


class SeDiag(BaseModel):
    """Artefacto de diagnóstico de idea — escrito por Grafo 0 Fase 0."""

    tipo_artefacto: Literal["SE_DIAG"] = "SE_DIAG"
    feature_id: str
    vaciosDetectados: list[VacioDetectado] = Field(default_factory=list)
    supuestosImplicitos: list[SupuestoImplicito] = Field(default_factory=list)
    contradiccionesDetectadas: list[ContraccionDetectada] = Field(default_factory=list)
    evaluacionAlcance: EvaluacionAlcance
    conflictosADR: list[ConflictoADR] = Field(default_factory=list)
    subfeaturesSugeridas: list[SubfeatureSugerida] = Field(
        default_factory=list,
        description="Lista de features atómicas sugeridas. Obligatorio y amplio cuando evaluacionAlcance.tipo == 'EPICO'. Vacío en cualquier otro caso.",
    )
    correccionesPO: str | None = None
    version: int = 1


# ---------------------------------------------------------------------------
# SE_COMP — sub-modelos
# ---------------------------------------------------------------------------


class TipoDependencia(StrEnum):
    SISTEMA = "SISTEMA"
    MODULO = "MODULO"
    SERVICIO = "SERVICIO"
    EQUIPO = "EQUIPO"


class DependenciaConocida(BaseModel):
    nombre: str = Field(min_length=1)
    tipo: TipoDependencia
    descripcion: str = Field(min_length=5)


# ---------------------------------------------------------------------------
# SE_COMP — schema principal (SC-010: 4 campos obligatorios no vacíos)
# ---------------------------------------------------------------------------


class SeComp(BaseModel):
    """Artefacto de comprensión completa — escrito por Grafo 0 Fase 1.

    SC-010: queSeVaAConstruir, objetivoNegocio, valorEntregado y alcance
    NUNCA pueden ser cadenas vacías. Validados por min_length antes de
    persistir en MCP.
    """

    tipo_artefacto: Literal["SE_COMP"] = "SE_COMP"
    feature_id: str
    queSeVaAConstruir: str = Field(min_length=20)
    objetivoNegocio: str = Field(min_length=20)
    valorEntregado: str = Field(min_length=10)
    alcance: str = Field(min_length=10)
    fueraDeAlcance: str | None = None
    dependenciasConocidas: list[DependenciaConocida] = Field(default_factory=list)
    correccionesPO: str | None = None
    version: int = 1


# ---------------------------------------------------------------------------
# HTTP request / response schemas (data-model.md §5)
# ---------------------------------------------------------------------------


class TipoRespuestaHITL(StrEnum):
    CORRECCION = "CORRECCION"
    CONFIRMACION = "CONFIRMACION"
    APROBACION = "APROBACION"
    ABANDONO = "ABANDONO"


class RespuestaHITLRequest(BaseModel):
    interrupt_id: str = Field(min_length=36, max_length=36)  # UUID
    tipo: TipoRespuestaHITL
    payload: dict[str, Any] = Field(default_factory=dict)
    # payload.correcciones: str  para tipo=CORRECCION
    # payload vacío para CONFIRMACION, APROBACION, ABANDONO


class RespuestaHITLResponse(BaseModel):
    status: Literal["ACEPTADO", "DUPLICADO_IGNORADO"]
    interrupt_id: str
    mensaje: str
