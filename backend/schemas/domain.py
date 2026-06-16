"""
Esquemas Pydantic v2 — botsquad-studio
Un esquema por entidad: *Create, *Update, *Read
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field

# Re-exportamos los enums del modelo para que el resto del código los use desde aquí
from ..models.domain import (
    AlcanceADR,
    CapaADR,
    EscenarioGherkin,
    EstadoADR,
    EstadoFeedback,
    EstadoFlujoFeature,
    EstadoHU,
    EstadoInterruptHITL,
    EstadoNFR,
    EstadoPlan,
    EstadoPRD,
    EstadoSesion,
    EstadoTanda,
    RolUsuario,
    TipoADR,
    TipoArtefacto,
    TipoInterruptHITL,
    TipoNFR,
)


class _Base(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


# ─────────────────────────────────────────────────────────────────────────────
# USUARIO
# ─────────────────────────────────────────────────────────────────────────────


class UsuarioCreate(BaseModel):
    nombre: str
    email: EmailStr
    rol: RolUsuario
    bss_roles: list[str] = []
    password: str | None = None


class UsuarioUpdate(BaseModel):
    nombre: str | None = None
    email: EmailStr | None = None
    rol: RolUsuario | None = None
    bss_roles: list[str] | None = None


class UsuarioRead(_Base):
    id: uuid.UUID
    nombre: str
    email: str
    rol: RolUsuario
    bss_roles: list[str] = []


# ─────────────────────────────────────────────────────────────────────────────
# PROYECTO
# ─────────────────────────────────────────────────────────────────────────────


class ProyectoCreate(BaseModel):
    nombre: str
    descripcion: str | None = None
    propietario_id: uuid.UUID


class ProyectoUpdate(BaseModel):
    nombre: str | None = None
    descripcion: str | None = None


class ProyectoRead(_Base):
    id: uuid.UUID
    nombre: str
    descripcion: str | None
    propietario_id: uuid.UUID
    creado_en: datetime
    actualizado_en: datetime


# ─────────────────────────────────────────────────────────────────────────────
# FEATURE
# ─────────────────────────────────────────────────────────────────────────────


class FeatureCreate(BaseModel):
    proyecto_id: uuid.UUID
    lt_responsable_id: uuid.UUID | None = None
    titulo_idea: str
    descripcion_idea: str
    repo_url: str | None = None
    feature_padre_id: uuid.UUID | None = None


class FeatureUpdate(BaseModel):
    lt_responsable_id: uuid.UUID | None = None
    titulo_idea: str | None = None
    descripcion_idea: str | None = None
    gi_artefacto_id: uuid.UUID | None = None
    repo_url: str | None = None


class FeatureEstadoUpdate(BaseModel):
    """Cuerpo para PATCH /features/{fid}/estado (transiciones manuales)."""
    estado_flujo_feature: EstadoFlujoFeature
    gi_artefacto_id: uuid.UUID | None = None


class FeatureEstadoInternoUpdate(BaseModel):
    """Cuerpo para POST/PATCH /internal/features/{fid}/estado (señal de grafos)."""
    estado_flujo_feature: EstadoFlujoFeature
    gi_artefacto_id: uuid.UUID | None = None


class FeatureIdeaUpdate(BaseModel):
    """Cuerpo para PATCH /internal/features/{fid}/idea (Grafo 0 — FR-020).

    Permite que el Grafo 0 enriquezca el título e idea de la feature
    tras la fase de Diagnóstico, antes de señalizar ELICITANDO.
    """
    titulo_idea: str
    descripcion_idea: str


class DSRChecklist(BaseModel):
    gi_final_con_nfrs_numericos: bool = False
    adrs_con_tradeoffs: bool = False
    componentes_con_responsabilidades: bool = False
    sin_tbds_sin_responsable: bool = False
    sesion_elicitacion_cerrada: bool = False
    sub_critico_grafo2_aprobo: bool = False


class FeatureAprobacionGI(BaseModel):
    """Body para transición GI_FINAL_PENDIENTE → REQ_TECNICOS_APROBADOS."""
    estado_flujo_feature: EstadoFlujoFeature
    dsr_checklist: DSRChecklist


class FeatureRead(_Base):
    id: uuid.UUID
    proyecto_id: uuid.UUID
    lt_responsable_id: uuid.UUID | None
    titulo_idea: str
    descripcion_idea: str
    estado_flujo_feature: EstadoFlujoFeature
    gi_artefacto_id: uuid.UUID | None
    repo_url: str | None
    feature_padre_id: uuid.UUID | None
    creado_en: datetime
    actualizado_en: datetime


# ─────────────────────────────────────────────────────────────────────────────
# INTERRUPT HITL
# ─────────────────────────────────────────────────────────────────────────────


class InterruptHITLCreate(BaseModel):
    feature_id: uuid.UUID
    grafo_id: str
    thread_id: str
    tipo: TipoInterruptHITL
    payload: dict | None = None


class InterruptHITLUpdate(BaseModel):
    estado: EstadoInterruptHITL | None = None
    respuesta: dict | None = None


class InterruptResponder(BaseModel):
    """Body para POST /features/{fid}/hitl/responder."""
    interrupt_id: uuid.UUID
    respuesta: str
    rol: RolUsuario


class InterruptHITLRead(_Base):
    id: uuid.UUID
    feature_id: uuid.UUID
    grafo_id: str
    thread_id: str
    tipo: TipoInterruptHITL
    estado: EstadoInterruptHITL
    payload: dict | None
    respuesta: dict | None
    creado_en: datetime
    respondido_en: datetime | None


# ─────────────────────────────────────────────────────────────────────────────
# SESIÓN DE ELICITACIÓN
# ─────────────────────────────────────────────────────────────────────────────


class SesionElicitacionCreate(BaseModel):
    feature_id: uuid.UUID
    numero_rondas: int = 0
    grafo_id: str = "GRAFO_1"


class SesionElicitacionUpdate(BaseModel):
    estado: EstadoSesion | None = None
    numero_rondas: int | None = None
    cerrada_en: datetime | None = None
    resumen_cierre: dict | None = None


class SesionElicitacionRead(_Base):
    id: uuid.UUID
    feature_id: uuid.UUID
    estado: EstadoSesion
    numero_rondas: int
    iniciada_en: datetime
    cerrada_en: datetime | None
    resumen_cierre: dict | None = None
    grafo_id: str = "GRAFO_1"


# ─────────────────────────────────────────────────────────────────────────────
# TANDA DE PREGUNTAS
# ─────────────────────────────────────────────────────────────────────────────


class TandaPreguntasCreate(BaseModel):
    sesion_id: uuid.UUID
    numero_ronda: int
    preguntas_por_worker: dict = Field(default_factory=dict)


class TandaPreguntasUpdate(BaseModel):
    preguntas_por_worker: dict | None = None
    aportes_workers: dict | None = None
    estado: EstadoTanda | None = None


class TandaPreguntasRead(_Base):
    id: uuid.UUID
    sesion_id: uuid.UUID
    numero_ronda: int
    preguntas_por_worker: dict
    aportes_workers: dict | None = None
    estado: EstadoTanda
    creada_en: datetime


# ─────────────────────────────────────────────────────────────────────────────
# RESPUESTA HUMANO
# ─────────────────────────────────────────────────────────────────────────────


class RespuestaHumanoCreate(BaseModel):
    tanda_id: uuid.UUID
    actor_id: uuid.UUID
    respuestas: dict = Field(default_factory=dict)


class RespuestaHumanoRead(_Base):
    id: uuid.UUID
    tanda_id: uuid.UUID
    actor_id: uuid.UUID
    respuestas: dict
    respondida_en: datetime


# ─────────────────────────────────────────────────────────────────────────────
# COMPONENTE TÉCNICO
# ─────────────────────────────────────────────────────────────────────────────


class ComponenteTecnicoCreate(BaseModel):
    feature_id: uuid.UUID
    nombre: str
    responsabilidad: str


class ComponenteTecnicoUpdate(BaseModel):
    nombre: str | None = None
    responsabilidad: str | None = None


class ComponenteTecnicoRead(_Base):
    id: uuid.UUID
    feature_id: uuid.UUID
    nombre: str
    responsabilidad: str
    creado_en: datetime


# ─────────────────────────────────────────────────────────────────────────────
# TECNOLOGÍA
# ─────────────────────────────────────────────────────────────────────────────


class TecnologiaCreate(BaseModel):
    componente_tecnico_id: uuid.UUID
    nombre: str
    version: str | None = None
    justificacion: str | None = None


class TecnologiaUpdate(BaseModel):
    nombre: str | None = None
    version: str | None = None
    justificacion: str | None = None


class TecnologiaRead(_Base):
    id: uuid.UUID
    componente_tecnico_id: uuid.UUID
    nombre: str
    version: str | None
    justificacion: str | None
    creado_en: datetime


# ─────────────────────────────────────────────────────────────────────────────
# ADR
# ─────────────────────────────────────────────────────────────────────────────


class AlternativaADR(BaseModel):
    titulo: str
    pros: list[str] = Field(default_factory=list)
    contras: list[str] = Field(default_factory=list)


class ADRCreate(BaseModel):
    feature_id: uuid.UUID | None = None
    proyecto_id: uuid.UUID | None = None
    titulo: str
    contexto: str
    alternativas: list[AlternativaADR] | None = None
    decision_elegida: str
    consecuencias: str
    tipo_adr: TipoADR
    alcance: AlcanceADR
    capa: CapaADR
    grafo_origen: str | None = None
    subagente: str | None = None
    estado: EstadoADR = EstadoADR.BORRADOR


class ADRUpdate(BaseModel):
    titulo: str | None = None
    contexto: str | None = None
    alternativas: list[AlternativaADR] | None = None
    decision_elegida: str | None = None
    consecuencias: str | None = None
    alcance: AlcanceADR | None = None
    estado: EstadoADR | None = None


class ADRRead(_Base):
    id: uuid.UUID
    feature_id: uuid.UUID | None
    proyecto_id: uuid.UUID | None
    titulo: str
    contexto: str
    alternativas: list | None
    decision_elegida: str
    consecuencias: str
    tipo_adr: TipoADR
    alcance: AlcanceADR
    capa: CapaADR
    grafo_origen: str | None
    subagente: str | None
    estado: EstadoADR
    creado_en: datetime


# ─────────────────────────────────────────────────────────────────────────────
# NFR
# ─────────────────────────────────────────────────────────────────────────────


class NFRCreate(BaseModel):
    feature_id: uuid.UUID
    metrica: str
    valor: float
    unidad: str
    tipo: TipoNFR
    estado: EstadoNFR = EstadoNFR.BORRADOR


class NFRUpdate(BaseModel):
    metrica: str | None = None
    valor: float | None = None
    unidad: str | None = None
    tipo: TipoNFR | None = None
    estado: EstadoNFR | None = None


class NFRRead(_Base):
    id: uuid.UUID
    feature_id: uuid.UUID
    metrica: str
    valor: float
    unidad: str
    tipo: TipoNFR
    estado: EstadoNFR
    creado_en: datetime


# ─────────────────────────────────────────────────────────────────────────────
# ARTEFACTO MEMORIA AGENTE
# ─────────────────────────────────────────────────────────────────────────────


class ArtefactoMemoriaCreate(BaseModel):
    feature_id: uuid.UUID
    grafo_id: str
    tipo_artefacto: TipoArtefacto
    contenido: dict = Field(default_factory=dict)
    version: int = 1


class ArtefactoMemoriaUpdate(BaseModel):
    contenido: dict | None = None
    version: int | None = None


class ArtefactoMemoriaRead(_Base):
    id: uuid.UUID
    feature_id: uuid.UUID
    grafo_id: str
    tipo_artefacto: TipoArtefacto
    contenido: dict
    version: int
    creado_en: datetime


# ─────────────────────────────────────────────────────────────────────────────
# PLAN DE DESARROLLO
# ─────────────────────────────────────────────────────────────────────────────


class PlanDesarrolloCreate(BaseModel):
    feature_id: uuid.UUID
    componentes_desarrollo: dict = Field(default_factory=dict)
    total_hus_estimadas: int = 0
    version: int = 1


class PlanDesarrolloUpdate(BaseModel):
    componentes_desarrollo: dict | None = None
    total_hus_estimadas: int | None = None
    estado: EstadoPlan | None = None
    aprobado_por: uuid.UUID | None = None
    aprobado_en: datetime | None = None
    version: int | None = None


class PlanDesarrolloRead(_Base):
    id: uuid.UUID
    feature_id: uuid.UUID
    componentes_desarrollo: dict
    total_hus_estimadas: int
    estado: EstadoPlan
    aprobado_por: uuid.UUID | None
    aprobado_en: datetime | None
    version: int


# ─────────────────────────────────────────────────────────────────────────────
# HISTORIA DE USUARIO
# ─────────────────────────────────────────────────────────────────────────────


class HistoriaUsuarioCreate(BaseModel):
    plan_desarrollo_id: uuid.UUID
    titulo: str
    descripcion: str
    worker_responsable: str | None = None
    componente_desarrollo: str | None = None
    estado: EstadoHU = EstadoHU.BORRADOR
    # ── Campos enriquecidos ────────────────────────────────────────────────────
    pasos_flujo: list[str] | None = None
    notas_tecnicas: list[str] | None = None
    story_points: int | None = None
    dependencias: list[str] | None = None
    modulos_impactados: list[str] | None = None
    orden: int | None = None


class HistoriaUsuarioUpdate(BaseModel):
    titulo: str | None = None
    descripcion: str | None = None
    worker_responsable: str | None = None
    componente_desarrollo: str | None = None
    estado: EstadoHU | None = None
    comentario_po: str | None = None
    pasos_flujo: list[str] | None = None
    notas_tecnicas: list[str] | None = None
    story_points: int | None = None
    dependencias: list[str] | None = None
    modulos_impactados: list[str] | None = None
    orden: int | None = None


class HistoriaUsuarioRead(_Base):
    id: uuid.UUID
    plan_desarrollo_id: uuid.UUID
    titulo: str
    descripcion: str
    worker_responsable: str | None
    componente_desarrollo: str | None
    estado: EstadoHU
    comentario_po: str | None
    creada_en: datetime
    # ── Campos enriquecidos ────────────────────────────────────────────────────
    pasos_flujo: list[str] | None = None
    notas_tecnicas: list[str] | None = None
    story_points: int | None = None
    dependencias: list[str] | None = None
    modulos_impactados: list[str] | None = None
    orden: int | None = None
    criterios: list["CriterioGherkinRead"] = []


# ─────────────────────────────────────────────────────────────────────────────
# CRITERIO GHERKIN
# ─────────────────────────────────────────────────────────────────────────────


class CriterioGherkinCreate(BaseModel):
    hu_id: uuid.UUID
    escenario: EscenarioGherkin
    dado: str
    cuando: str
    entonces: str


class CriterioGherkinUpdate(BaseModel):
    escenario: EscenarioGherkin | None = None
    dado: str | None = None
    cuando: str | None = None
    entonces: str | None = None


class CriterioGherkinRead(_Base):
    id: uuid.UUID
    hu_id: uuid.UUID
    escenario: EscenarioGherkin
    dado: str
    cuando: str
    entonces: str


# ─────────────────────────────────────────────────────────────────────────────
# PRD
# ─────────────────────────────────────────────────────────────────────────────


class PRDCreate(BaseModel):
    feature_id: uuid.UUID
    contenido_markdown: str = ""
    hu_ids: list[uuid.UUID] = Field(default_factory=list)
    version: int = 1


class PRDUpdate(BaseModel):
    contenido_markdown: str | None = None
    conflictos_detectados: dict | None = None
    feedback_revision: dict | None = None
    estado: EstadoPRD | None = None
    estado_feedback: EstadoFeedback | None = None
    version: int | None = None
    aprobado_por: uuid.UUID | None = None
    aprobado_en: datetime | None = None


class PRDFeedback(BaseModel):
    """Body para POST /prds/{prid}/feedback."""
    tipo: EstadoFeedback
    comentarios: str


class PRDRead(_Base):
    id: uuid.UUID
    feature_id: uuid.UUID
    contenido_markdown: str
    conflictos_detectados: dict | None
    feedback_revision: dict | None
    estado: EstadoPRD
    estado_feedback: EstadoFeedback | None
    version: int
    aprobado_por: uuid.UUID | None
    aprobado_en: datetime | None
    creado_en: datetime


# ─────────────────────────────────────────────────────────────────────────────
# VISOR AGREGADO
# ─────────────────────────────────────────────────────────────────────────────


class FeatureResumen(BaseModel):
    """Respuesta agregada para GET /features/{fid}/resumen."""
    feature: FeatureRead
    gi_final: ArtefactoMemoriaRead | None = None
    componentes_tecnicos: list[ComponenteTecnicoRead] = Field(default_factory=list)
    adrs: list[ADRRead] = Field(default_factory=list)
    nfrs: list[NFRRead] = Field(default_factory=list)
    plan_desarrollo: PlanDesarrolloRead | None = None


class IniciarGeneracionPRDRequest(BaseModel):
    """Body para POST /features/{fid}/iniciar-generacion-prd."""
    hu_ids: list[uuid.UUID]


class PrdAprobadoPayload(BaseModel):
    """Body para PATCH /internal/features/{fid}/prd-aprobado."""
    prd_id: str
