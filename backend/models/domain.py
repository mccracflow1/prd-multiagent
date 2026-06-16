"""
Modelos de dominio SQLAlchemy — botsquad-studio
Fuente de verdad: docs/dominio/modelo-dominio.mmd

Canal Aplicación (escrito por API Backend):
  Proyecto, Feature, Usuario, InterruptHITL

Canal Agente (escrito por MCP Server):
  SesionElicitacion, TandaPreguntas, RespuestaHumano,
  ComponenteTecnico, Tecnologia, ADR, NFR,
  ArtefactoMemoriaAgente, PlanDesarrollo, HistoriaUsuario,
  CriterioGherkin, PRD
"""
import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base

# ─────────────────────────────────────────────────────────────────────────────
# ENUMERACIONES PYTHON  (str-enum → se mapean como VARCHAR en la BD)
# ─────────────────────────────────────────────────────────────────────────────


class EstadoFlujoFeature(str, enum.Enum):
    BORRADOR = "BORRADOR"
    DIAGNOSTICANDO = "DIAGNOSTICANDO"
    ELICITANDO = "ELICITANDO"
    ELICITACION_COMPLETADA = "ELICITACION_COMPLETADA"
    GI_BORRADOR = "GI_BORRADOR"
    DEFINIENDO_REQ_TECNICOS = "DEFINIENDO_REQ_TECNICOS"
    GI_FINAL_PENDIENTE = "GI_FINAL_PENDIENTE"
    REQ_TECNICOS_APROBADOS = "REQ_TECNICOS_APROBADOS"
    GENERANDO_HU = "GENERANDO_HU"
    HU_APROBADAS = "HU_APROBADAS"
    GENERANDO_PRD = "GENERANDO_PRD"
    LISTA_PARA_DESARROLLO = "LISTA_PARA_DESARROLLO"


class RolUsuario(str, enum.Enum):
    PO = "PO"
    LT = "LT"
    ADMIN = "ADMIN"


class TipoInterruptHITL(str, enum.Enum):
    DIAGNOSTICO_REVISION = "DIAGNOSTICO_REVISION"
    COMPRENSION_REVISION = "COMPRENSION_REVISION"
    TANDA_PREGUNTAS = "TANDA_PREGUNTAS"
    GI_REVISION = "GI_REVISION"
    PLAN_REVISION = "PLAN_REVISION"
    HU_REVISION = "HU_REVISION"
    PRD_REVISION = "PRD_REVISION"


class EstadoInterruptHITL(str, enum.Enum):
    ESPERANDO_RESPUESTA = "ESPERANDO_RESPUESTA"
    RESPONDIDO = "RESPONDIDO"
    PROCESADO = "PROCESADO"


class EstadoSesion(str, enum.Enum):
    ACTIVA = "ACTIVA"
    CERRADA = "CERRADA"


class EstadoTanda(str, enum.Enum):
    PENDIENTE = "PENDIENTE"
    RESPONDIDA = "RESPONDIDA"


class TipoADR(str, enum.Enum):
    FORMAL = "FORMAL"
    DECISION_IMPLEMENTACION = "DECISION_IMPLEMENTACION"


class AlcanceADR(str, enum.Enum):
    GLOBAL = "GLOBAL"
    PROYECTO = "PROYECTO"
    FEATURE = "FEATURE"


class CapaADR(str, enum.Enum):
    FRONTEND = "FRONTEND"
    BACKEND = "BACKEND"
    BFF = "BFF"
    MCP = "MCP"
    INFRA = "INFRA"
    BASE_DE_DATOS = "BASE_DE_DATOS"
    INTEGRACIONES = "INTEGRACIONES"
    TRANSVERSAL = "TRANSVERSAL"


class EstadoADR(str, enum.Enum):
    BORRADOR = "BORRADOR"
    APROBADO = "APROBADO"
    VIGENTE = "VIGENTE"
    OBSOLETO = "OBSOLETO"


class TipoNFR(str, enum.Enum):
    LATENCIA = "LATENCIA"
    DISPONIBILIDAD = "DISPONIBILIDAD"
    THROUGHPUT = "THROUGHPUT"
    SEGURIDAD = "SEGURIDAD"


class EstadoNFR(str, enum.Enum):
    BORRADOR = "BORRADOR"
    EN_REVISION = "EN_REVISION"
    CONFIRMADO = "CONFIRMADO"


class TipoArtefacto(str, enum.Enum):
    SE_DIAG = "SE_DIAG"
    SE_COMP = "SE_COMP"
    GI_BORRADOR = "GI_BORRADOR"
    GI_FINAL = "GI_FINAL"
    SESION_ELICITACION = "SESION_ELICITACION"
    PLAN_DESARROLLO = "PLAN_DESARROLLO"
    HISTORIA_USUARIO = "HISTORIA_USUARIO"
    PRD = "PRD"
    CONTEXTO_SESION = "CONTEXTO_SESION"


class EstadoPlan(str, enum.Enum):
    BORRADOR = "BORRADOR"
    APROBADO = "APROBADO"


class EstadoHU(str, enum.Enum):
    BORRADOR = "BORRADOR"
    PENDIENTE_REVISION = "PENDIENTE_REVISION"
    APROBADA = "APROBADA"
    EN_ITERACION = "EN_ITERACION"
    CON_PRD = "CON_PRD"


class EscenarioGherkin(str, enum.Enum):
    EXITOSO = "EXITOSO"
    ERROR = "ERROR"
    REGLA_NEGOCIO = "REGLA_NEGOCIO"
    PERFORMANCE = "PERFORMANCE"
    SEGURIDAD = "SEGURIDAD"
    CONCURRENCIA = "CONCURRENCIA"


class EstadoPRD(str, enum.Enum):
    EN_CONSTRUCCION = "EN_CONSTRUCCION"
    EN_REVISION_LT = "EN_REVISION_LT"
    APROBADO = "APROBADO"


class EstadoFeedback(str, enum.Enum):
    REVISION_PUNTUAL = "REVISION_PUNTUAL"
    RECONSTRUIR = "RECONSTRUIR"


# ─────────────────────────────────────────────────────────────────────────────
# TABLA DE ASOCIACIÓN  prd ↔ historia_usuario (M:N)
# ─────────────────────────────────────────────────────────────────────────────

from sqlalchemy import Table, Column  # noqa: E402

prd_historia = Table(
    "prd_historia",
    Base.metadata,
    Column("prd_id", UUID(as_uuid=True), ForeignKey("prds.id", ondelete="CASCADE"), primary_key=True),
    Column("historia_usuario_id", UUID(as_uuid=True), ForeignKey("historias_usuario.id", ondelete="CASCADE"), primary_key=True),
)


# ─────────────────────────────────────────────────────────────────────────────
# CANAL APLICACIÓN
# ─────────────────────────────────────────────────────────────────────────────


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nombre: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    hashed_password: Mapped[str | None] = mapped_column(String(255), nullable=True)
    rol: Mapped[RolUsuario] = mapped_column(Enum(RolUsuario, name="rol_usuario"), nullable=False)
    bss_roles: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, server_default="{}")

    features_lt: Mapped[list["Feature"]] = relationship("Feature", back_populates="lt_responsable", foreign_keys="Feature.lt_responsable_id")
    respuestas: Mapped[list["RespuestaHumano"]] = relationship("RespuestaHumano", back_populates="actor")


class Proyecto(Base):
    __tablename__ = "proyectos"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nombre: Mapped[str] = mapped_column(String(255), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text, nullable=True)
    propietario_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    features: Mapped[list["Feature"]] = relationship("Feature", back_populates="proyecto", cascade="all, delete-orphan")
    adrs: Mapped[list["ADR"]] = relationship("ADR", back_populates="proyecto", foreign_keys="ADR.proyecto_id")
    propietario: Mapped["Usuario"] = relationship("Usuario", foreign_keys=[propietario_id])


class Feature(Base):
    __tablename__ = "features"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    proyecto_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("proyectos.id", ondelete="CASCADE"), nullable=False)
    lt_responsable_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=True)
    titulo_idea: Mapped[str] = mapped_column(String(500), nullable=False)
    descripcion_idea: Mapped[str] = mapped_column(Text, nullable=False)
    estado_flujo_feature: Mapped[EstadoFlujoFeature] = mapped_column(
        Enum(EstadoFlujoFeature, name="estado_flujo_feature"),
        default=EstadoFlujoFeature.BORRADOR,
        nullable=False,
    )
    gi_artefacto_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    repo_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    feature_padre_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("features.id", ondelete="SET NULL"), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    proyecto: Mapped["Proyecto"] = relationship("Proyecto", back_populates="features")
    lt_responsable: Mapped["Usuario | None"] = relationship("Usuario", back_populates="features_lt", foreign_keys=[lt_responsable_id])
    feature_padre: Mapped["Feature | None"] = relationship("Feature", remote_side="Feature.id", foreign_keys="Feature.feature_padre_id")
    interrupts: Mapped[list["InterruptHITL"]] = relationship("InterruptHITL", back_populates="feature", cascade="all, delete-orphan")
    sesiones_elicitacion: Mapped[list["SesionElicitacion"]] = relationship("SesionElicitacion", back_populates="feature", cascade="all, delete-orphan")
    componentes_tecnicos: Mapped[list["ComponenteTecnico"]] = relationship("ComponenteTecnico", back_populates="feature", cascade="all, delete-orphan")
    adrs: Mapped[list["ADR"]] = relationship("ADR", back_populates="feature", foreign_keys="ADR.feature_id")
    nfrs: Mapped[list["NFR"]] = relationship("NFR", back_populates="feature", cascade="all, delete-orphan")
    artefactos_memoria: Mapped[list["ArtefactoMemoriaAgente"]] = relationship("ArtefactoMemoriaAgente", back_populates="feature", cascade="all, delete-orphan")
    plan_desarrollo: Mapped["PlanDesarrollo | None"] = relationship("PlanDesarrollo", back_populates="feature", uselist=False, cascade="all, delete-orphan")
    prds: Mapped[list["PRD"]] = relationship("PRD", back_populates="feature", cascade="all, delete-orphan")


class InterruptHITL(Base):
    __tablename__ = "interrupts_hitl"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    feature_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("features.id", ondelete="CASCADE"), nullable=False)
    grafo_id: Mapped[str] = mapped_column(String(50), nullable=False)
    thread_id: Mapped[str] = mapped_column(String(255), nullable=False)
    tipo: Mapped[TipoInterruptHITL] = mapped_column(Enum(TipoInterruptHITL, name="tipo_interrupt_hitl"), nullable=False)
    estado: Mapped[EstadoInterruptHITL] = mapped_column(
        Enum(EstadoInterruptHITL, name="estado_interrupt_hitl"),
        default=EstadoInterruptHITL.ESPERANDO_RESPUESTA,
        nullable=False,
    )
    payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    respuesta: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    respondido_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    feature: Mapped["Feature"] = relationship("Feature", back_populates="interrupts")


# ─────────────────────────────────────────────────────────────────────────────
# CANAL AGENTE
# ─────────────────────────────────────────────────────────────────────────────


class SesionElicitacion(Base):
    __tablename__ = "sesiones_elicitacion"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    feature_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("features.id", ondelete="CASCADE"), nullable=False)
    estado: Mapped[EstadoSesion] = mapped_column(Enum(EstadoSesion, name="estado_sesion"), default=EstadoSesion.ACTIVA, nullable=False)
    numero_rondas: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    iniciada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    cerrada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    resumen_cierre: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    grafo_id: Mapped[str] = mapped_column(String(50), nullable=False, server_default="GRAFO_1")

    feature: Mapped["Feature"] = relationship("Feature", back_populates="sesiones_elicitacion")
    tandas: Mapped[list["TandaPreguntas"]] = relationship("TandaPreguntas", back_populates="sesion", cascade="all, delete-orphan")


class TandaPreguntas(Base):
    __tablename__ = "tandas_preguntas"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sesion_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("sesiones_elicitacion.id", ondelete="CASCADE"), nullable=False)
    numero_ronda: Mapped[int] = mapped_column(Integer, nullable=False)
    preguntas_por_worker: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    aportes_workers: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    estado: Mapped[EstadoTanda] = mapped_column(Enum(EstadoTanda, name="estado_tanda"), default=EstadoTanda.PENDIENTE, nullable=False)
    creada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    sesion: Mapped["SesionElicitacion"] = relationship("SesionElicitacion", back_populates="tandas")
    respuesta: Mapped["RespuestaHumano | None"] = relationship("RespuestaHumano", back_populates="tanda", uselist=False, cascade="all, delete-orphan")


class RespuestaHumano(Base):
    __tablename__ = "respuestas_humano"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tanda_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tandas_preguntas.id", ondelete="CASCADE"), nullable=False)
    actor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=False)
    respuestas: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    respondida_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    tanda: Mapped["TandaPreguntas"] = relationship("TandaPreguntas", back_populates="respuesta")
    actor: Mapped["Usuario"] = relationship("Usuario", back_populates="respuestas")


class ComponenteTecnico(Base):
    __tablename__ = "componentes_tecnicos"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    feature_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("features.id", ondelete="CASCADE"), nullable=False)
    nombre: Mapped[str] = mapped_column(String(255), nullable=False)
    responsabilidad: Mapped[str] = mapped_column(Text, nullable=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    feature: Mapped["Feature"] = relationship("Feature", back_populates="componentes_tecnicos")
    tecnologias: Mapped[list["Tecnologia"]] = relationship("Tecnologia", back_populates="componente", cascade="all, delete-orphan")


class Tecnologia(Base):
    __tablename__ = "tecnologias"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    componente_tecnico_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("componentes_tecnicos.id", ondelete="CASCADE"), nullable=False)
    nombre: Mapped[str] = mapped_column(String(255), nullable=False)
    version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    justificacion: Mapped[str | None] = mapped_column(Text, nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    componente: Mapped["ComponenteTecnico"] = relationship("ComponenteTecnico", back_populates="tecnologias")


class ADR(Base):
    __tablename__ = "adrs"
    __table_args__ = (
        UniqueConstraint("feature_id", "titulo", name="uq_adr_feature_titulo"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # feature_id y proyecto_id son nullable según el alcance
    feature_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("features.id", ondelete="SET NULL"), nullable=True)
    proyecto_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("proyectos.id", ondelete="SET NULL"), nullable=True)
    titulo: Mapped[str] = mapped_column(String(500), nullable=False)
    contexto: Mapped[str] = mapped_column(Text, nullable=False)
    # alternativas: lista de {titulo, pros[], contras[]} — requerido si tipoADR=FORMAL
    alternativas: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    decision_elegida: Mapped[str] = mapped_column(Text, nullable=False)
    consecuencias: Mapped[str] = mapped_column(Text, nullable=False)
    tipo_adr: Mapped[TipoADR] = mapped_column(Enum(TipoADR, name="tipo_adr"), nullable=False)
    alcance: Mapped[AlcanceADR] = mapped_column(Enum(AlcanceADR, name="alcance_adr"), nullable=False)
    capa: Mapped[CapaADR] = mapped_column(Enum(CapaADR, name="capa_adr"), nullable=False)
    grafo_origen: Mapped[str | None] = mapped_column(String(50), nullable=True)
    subagente: Mapped[str | None] = mapped_column(String(100), nullable=True)
    estado: Mapped[EstadoADR] = mapped_column(Enum(EstadoADR, name="estado_adr"), default=EstadoADR.BORRADOR, nullable=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    feature: Mapped["Feature | None"] = relationship("Feature", back_populates="adrs", foreign_keys=[feature_id])
    proyecto: Mapped["Proyecto | None"] = relationship("Proyecto", back_populates="adrs", foreign_keys=[proyecto_id])


class NFR(Base):
    __tablename__ = "nfrs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    feature_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("features.id", ondelete="CASCADE"), nullable=False)
    metrica: Mapped[str] = mapped_column(String(255), nullable=False)
    valor: Mapped[float] = mapped_column(Float, nullable=False)
    unidad: Mapped[str] = mapped_column(String(100), nullable=False)
    tipo: Mapped[TipoNFR] = mapped_column(Enum(TipoNFR, name="tipo_nfr"), nullable=False)
    estado: Mapped[EstadoNFR] = mapped_column(Enum(EstadoNFR, name="estado_nfr"), default=EstadoNFR.BORRADOR, nullable=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    feature: Mapped["Feature"] = relationship("Feature", back_populates="nfrs")


class ArtefactoMemoriaAgente(Base):
    __tablename__ = "artefactos_memoria_agente"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    feature_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("features.id", ondelete="CASCADE"), nullable=False)
    grafo_id: Mapped[str] = mapped_column(String(50), nullable=False)
    tipo_artefacto: Mapped[TipoArtefacto] = mapped_column(Enum(TipoArtefacto, name="tipo_artefacto"), nullable=False)
    contenido: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    feature: Mapped["Feature"] = relationship("Feature", back_populates="artefactos_memoria")


class PlanDesarrollo(Base):
    __tablename__ = "planes_desarrollo"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    feature_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("features.id", ondelete="CASCADE"), unique=True, nullable=False)
    componentes_desarrollo: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    total_hus_estimadas: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estado: Mapped[EstadoPlan] = mapped_column(Enum(EstadoPlan, name="estado_plan"), default=EstadoPlan.BORRADOR, nullable=False)
    aprobado_por: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=True)
    aprobado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    feature: Mapped["Feature"] = relationship("Feature", back_populates="plan_desarrollo")
    historias: Mapped[list["HistoriaUsuario"]] = relationship("HistoriaUsuario", back_populates="plan_desarrollo", cascade="all, delete-orphan")
    aprobador: Mapped["Usuario | None"] = relationship("Usuario", foreign_keys=[aprobado_por])


class HistoriaUsuario(Base):
    __tablename__ = "historias_usuario"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plan_desarrollo_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("planes_desarrollo.id", ondelete="CASCADE"), nullable=False)
    titulo: Mapped[str] = mapped_column(String(500), nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, nullable=False)
    worker_responsable: Mapped[str | None] = mapped_column(String(100), nullable=True)
    componente_desarrollo: Mapped[str | None] = mapped_column(String(255), nullable=True)
    estado: Mapped[EstadoHU] = mapped_column(Enum(EstadoHU, name="estado_hu"), default=EstadoHU.BORRADOR, nullable=False)
    comentario_po: Mapped[str | None] = mapped_column(Text, nullable=True)
    creada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # ── Campos enriquecidos ────────────────────────────────────────────────────
    pasos_flujo: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    notas_tecnicas: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    story_points: Mapped[int | None] = mapped_column(Integer, nullable=True)
    dependencias: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    modulos_impactados: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    orden: Mapped[int | None] = mapped_column(Integer, nullable=True)

    plan_desarrollo: Mapped["PlanDesarrollo"] = relationship("PlanDesarrollo", back_populates="historias")
    criterios: Mapped[list["CriterioGherkin"]] = relationship("CriterioGherkin", back_populates="historia_usuario", cascade="all, delete-orphan")
    prds: Mapped[list["PRD"]] = relationship("PRD", secondary=prd_historia, back_populates="historias")


class CriterioGherkin(Base):
    __tablename__ = "criterios_gherkin"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    hu_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("historias_usuario.id", ondelete="CASCADE"), nullable=False)
    escenario: Mapped[EscenarioGherkin] = mapped_column(Enum(EscenarioGherkin, name="escenario_gherkin"), nullable=False)
    dado: Mapped[str] = mapped_column(Text, nullable=False)
    cuando: Mapped[str] = mapped_column(Text, nullable=False)
    entonces: Mapped[str] = mapped_column(Text, nullable=False)

    historia_usuario: Mapped["HistoriaUsuario"] = relationship("HistoriaUsuario", back_populates="criterios")


class PRD(Base):
    __tablename__ = "prds"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    feature_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("features.id", ondelete="CASCADE"), nullable=False)
    contenido_markdown: Mapped[str] = mapped_column(Text, nullable=False, default="")
    conflictos_detectados: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    feedback_revision: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    estado: Mapped[EstadoPRD] = mapped_column(Enum(EstadoPRD, name="estado_prd"), default=EstadoPRD.EN_CONSTRUCCION, nullable=False)
    estado_feedback: Mapped[EstadoFeedback | None] = mapped_column(Enum(EstadoFeedback, name="estado_feedback"), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    aprobado_por: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=True)
    aprobado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    feature: Mapped["Feature"] = relationship("Feature", back_populates="prds")
    historias: Mapped[list["HistoriaUsuario"]] = relationship("HistoriaUsuario", secondary=prd_historia, back_populates="prds")
    aprobador: Mapped["Usuario | None"] = relationship("Usuario", foreign_keys=[aprobado_por])
