"""Schemas Pydantic v2 — Grafo 1 Elicitación Funcional.

Define modelos para:
- Requests/Responses de los endpoints HTTP
- Validación de artefactos GI Borrador
"""
from __future__ import annotations

from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class TipoRespuestaHITL(StrEnum):
    """Tipos de respuesta que el PO puede enviar en el loop de elicitación."""

    RESPUESTA_TANDA = "RESPUESTA_TANDA"  # Respuesta a tanda de preguntas activa
    CONFIRMAR_CIERRE = "CONFIRMAR_CIERRE"  # Confirma cierre de elicitación (pantalla S4)
    SOLICITAR_AJUSTES = "SOLICITAR_AJUSTES"  # Solicita ajustes al GI Borrador (pantalla S4)


# ---------------------------------------------------------------------------
# Request / Response HITL
# ---------------------------------------------------------------------------


class RespuestaHITLRequest(BaseModel):
    """Cuerpo del request POST /features/{feature_id}/hitl/responder."""

    interrupt_id: UUID = Field(description="UUID del interrupt activo")
    tipo: TipoRespuestaHITL = Field(description="Tipo de respuesta del PO")
    payload: dict[str, Any] = Field(
        default_factory=dict,
        description=(
            "Para RESPUESTA_TANDA: {'respuestas': [{'pregunta_id': str, 'respuesta': str}]}\n"
            "Para SOLICITAR_AJUSTES: {'ajustes': str}\n"
            "Para CONFIRMAR_CIERRE: {} (vacío)"
        ),
    )


class RespuestaHITLResponse(BaseModel):
    """Respuesta del endpoint POST /features/{feature_id}/hitl/responder."""

    status: str  # "ACEPTADO" | "DUPLICADO_IGNORADO"
    interrupt_id: UUID
    mensaje: str


# ---------------------------------------------------------------------------
# GI Borrador — estructura completa
# ---------------------------------------------------------------------------


class ReglaNegocio(BaseModel):
    id: str
    descripcion: str
    condicion: str
    tipo: str  # RESTRICCION | DERIVACION | PROCESO | DISPARADOR


class CasoDeUso(BaseModel):
    id: str
    titulo: str
    actor: str
    flujoNormal: str
    flujoAlternativo: str | None = None
    precondiciones: str | None = None
    postcondiciones: str | None = None
    condicionesBorde: list[str] = Field(default_factory=list)


class CriterioAceptacion(BaseModel):
    id: str
    descripcion: str
    origenId: str
    moscow: str  # MUST | SHOULD | COULD | WONT


class StakeholderIREB(BaseModel):
    nombre: str
    categoria: str  # DIRECTO | INDIRECTO | NEGATIVO | META_NIVEL
    requisitoORestriccion: str


class CalidadRequisito(BaseModel):
    requisitoId: str
    dimensionFallida: str
    descripcionProblema: str
    accionRequerida: str


class RequirementSmell(BaseModel):
    tipo: str
    texto: str
    descripcion: str
    sugerencia: str


class FlujoUX(BaseModel):
    pantalla: str
    estadosUI: list[str] = Field(default_factory=list)
    accesibilidad: str | None = None


class EntidadDatos(BaseModel):
    nombre: str
    accion: str  # NUEVA | MODIFICADA
    owner: str
    cicloVida: str
    sensible: bool


class ImpactoExistente(BaseModel):
    modulosAfectados: list[str] = Field(default_factory=list)
    featuresAfectadas: list[str] = Field(default_factory=list)
    superficieRegresion: str = ""


class RequisitoLegal(BaseModel):
    tipo: str
    descripcion: str
    aplicable: bool


class DependenciaExterna(BaseModel):
    sistema: str
    tipo: str  # API | EVENTO | COLA | OTRO
    descripcion: str


class GiBorrador(BaseModel):
    """Estructura completa del GI Borrador producido por el Grafo 1."""

    featureId: str
    version: str = "BORRADOR"
    descripcionFuncional: str = ""
    reglasNegocio: list[ReglaNegocio] = Field(default_factory=list)
    casosDeUso: list[CasoDeUso] = Field(default_factory=list)
    criteriosAceptacionPreliminares: list[CriterioAceptacion] = Field(default_factory=list)
    stakeholdersIREB: list[StakeholderIREB] = Field(default_factory=list)
    calidadRequisitos: list[CalidadRequisito] = Field(default_factory=list)
    requirementsSmells: list[RequirementSmell] = Field(default_factory=list)
    flujosUX: list[FlujoUX] = Field(default_factory=list)
    entidadesDatos: list[EntidadDatos] = Field(default_factory=list)
    impacto: ImpactoExistente = Field(default_factory=ImpactoExistente)
    requisitosLegales: list[RequisitoLegal] = Field(default_factory=list)
    alcanceMVP: str = ""
    dependenciasExternas: list[DependenciaExterna] = Field(default_factory=list)
    itemsAbiertos: list[str] = Field(default_factory=list)
