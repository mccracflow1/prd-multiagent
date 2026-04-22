# Data Model — Grafo 0: Diagnóstico y Comprensión con WebSocket

**Feature**: `002-grafo0-diagnostico-ws`  
**Phase**: 1 — Design  
**Date**: 2026-04-22

---

## Capas de persistencia

Este servicio toca tres capas de persistencia distintas con responsabilidades separadas:

| Capa | Quién la gestiona | Qué persiste |
|---|---|---|
| **PostgreSQL — Dominio** | API Backend (SQLAlchemy) | Entidades de dominio: `Feature`, `SesionElicitacion` |
| **PostgreSQL — Checkpointer** | LangGraph AsyncPostgresSaver (automático) | Estado del grafo entre pausas HITL |
| **MCP Server** | MCP gobernado (vía tools) | Artefactos de agente: `SE_DIAG`, `SE_COMP`, `InterruptHITL` |

El servicio `grafo_0_diagnostico` **no tiene ORM propio** — solo llama al MCP Server y al API backend.

---

## 1. LangGraph State (TypedDict)

Estado del grafo entre nodos. Persiste en PostgreSQL via `AsyncPostgresSaver`.

```python
from typing import Annotated, Optional
import operator
from typing_extensions import TypedDict

class Grafo0Estado(TypedDict):
    # --- Identificadores ---
    feature_id: str                          # UUID de la feature (= thread_id)
    proyecto_id: str                          # UUID del proyecto

    # --- Payload de la idea (leído via MCP Tool Contexto) ---
    titulo_idea: str
    descripcion_idea: str
    lt_responsable_id: str

    # --- ADRs cargados al inicio (cached, no re-fetch) ---
    adrs_contexto: list[dict]                # Lista TOON-formatted ADRs GLOBAL+PROYECTO

    # --- Validación de contenido ---
    contenido_valido: bool                   # True si el payload es una idea de software válida
    intentos_contenido_invalido: int         # Contador de reformulaciones inválidas (max=3)

    # --- Artefacto SE_DIAG (Fase 0) ---
    se_diag: Optional[dict]                  # Estructura completa del diagnóstico
    interrupt_id_diag: Optional[str]         # UUID del InterruptHITL activo en Fase 0
    diagnostico_confirmado: bool             # True cuando PO envió CONFIRMACION

    # --- Correcciones PO en Fase 0 ---
    correcciones_diag: Optional[str]         # Texto libre del PO (última corrección)

    # --- Artefacto SE_COMP (Fase 1) ---
    se_comp: Optional[dict]                  # Estructura completa de la comprensión
    interrupt_id_comp: Optional[str]         # UUID del InterruptHITL activo en Fase 1
    comprension_aprobada: bool               # True cuando PO envió APROBACION

    # --- Correcciones PO en Fase 1 ---
    correcciones_comp: Optional[str]         # Texto libre del PO (última corrección)

    # --- Estado de ejecución ---
    fase_actual: str                         # "PRE_VALIDACION" | "FASE_0" | "FASE_1" | "COMPLETADO" | "TERMINADO_SIN_ARTEFACTOS" | "ERROR"
    error_mensaje: Optional[str]             # Mensaje de error si fase_actual="ERROR"
    reintentos_llm: int                      # Contador acumulado de reintentos LLM
```

**Notas**:
- El estado usa `Optional` para campos que se populan progresivamente durante la ejecución.
- No usa `Annotated[list, operator.add]` porque el Grafo 0 no tiene workers paralelos — no hay riesgo de last-writer-wins.
- UUIDs y audit metadata (`created_at`, etc.) no se almacenan en el estado — solo se usan in-flight.

---

## 2. Artefactos MCP (SE_DIAG y SE_COMP)

Persisten en el MCP Server bajo `tipoArtefacto`. El grafo escribe via Tool Sesión, el portal lee via API Backend.

### SE_DIAG — Diagnóstico de idea

```python
# Schema Pydantic v2 para validación antes de escribir en MCP
from pydantic import BaseModel, Field
from typing import Optional, Literal

class VacioDetectado(BaseModel):
    area: str = Field(min_length=1)
    descripcion: str = Field(min_length=5)

class SupuestoImplicito(BaseModel):
    supuesto: str = Field(min_length=5)
    riesgo: str = Field(min_length=5)

class ContraccionDetectada(BaseModel):
    descripcion: str = Field(min_length=5)
    elementos: str = Field(min_length=5)

class EvaluacionAlcance(BaseModel):
    tipo: Literal["FEATURE", "EPICO", "TAREA"]
    justificacion: str = Field(min_length=10)
    recomendacion: Optional[str] = None  # Solo si tipo=EPICO o TAREA

class ConflictoADR(BaseModel):
    adr_referencia: str           # título del ADR
    tipo_conflicto: str           # "CONTRADICE" | "REPITE" | "EXTIENDE"
    descripcion: str

class SeDiag(BaseModel):
    tipo_artefacto: Literal["SE_DIAG"] = "SE_DIAG"
    feature_id: str
    vaciosDetectados: list[VacioDetectado] = Field(default_factory=list)
    supuestosImplicitos: list[SupuestoImplicito] = Field(default_factory=list)
    contradiccionesDetectadas: list[ContraccionDetectada] = Field(default_factory=list)
    evaluacionAlcance: EvaluacionAlcance
    conflictosADR: list[ConflictoADR] = Field(default_factory=list)  # Nuevo vs spec original
    correccionesPO: Optional[str] = None
    version: int = 1                      # Incrementado en cada actualización (upsert)
```

**Invariants**:
- `vaciosDetectados` PUEDE ser vacío (feature completa no tiene vacíos).
- `evaluacionAlcance` NUNCA es None — siempre hay un veredicto.
- `conflictosADR` nuevo campo respecto al spec base — resultado de leer ADRs al inicio.
- Escritura via Tool Sesión MCP siempre usa `upsert` (idempotente por `feature_id`).

---

### SE_COMP — Comprensión completa

```python
class TipoDependencia(str, Enum):
    SISTEMA = "SISTEMA"
    MODULO = "MODULO"
    SERVICIO = "SERVICIO"
    EQUIPO = "EQUIPO"

class DependenciaConocida(BaseModel):
    nombre: str = Field(min_length=1)
    tipo: TipoDependencia
    descripcion: str = Field(min_length=5)

class SeComp(BaseModel):
    tipo_artefacto: Literal["SE_COMP"] = "SE_COMP"
    feature_id: str
    queSeVaAConstruir: str = Field(min_length=20)    # SC-010: no vacío
    objetivoNegocio: str = Field(min_length=20)      # SC-010: no vacío
    valorEntregado: str = Field(min_length=10)       # SC-010: no vacío
    alcance: str = Field(min_length=10)              # SC-010: no vacío
    fueraDeAlcance: Optional[str] = None
    dependenciasConocidas: list[DependenciaConocida] = Field(default_factory=list)  # SC-010: puede ser vacío si no hay dependencias
    correccionesPO: Optional[str] = None
    version: int = 1
```

**Validation rule** (SC-010): Los 4 campos obligatorios de SE_COMP son validados por schema Pydantic antes de escribir en MCP. Si alguno es vacío, el nodo lanza `ValueError` → activando RetryPolicy (no es un error LLM, pero fuerza regeneración).

---

## 3. InterruptHITL

Persiste en MCP Server. El grafo lo crea; el API backend lo marca como `RESPONDIDO` en nombre del portal.

```python
class TipoInterruptGrafo0(str, Enum):
    CONTENIDO_INVALIDO = "CONTENIDO_INVALIDO"
    DIAGNOSTICO_REVISION = "DIAGNOSTICO_REVISION"
    COMPRENSION_REVISION = "COMPRENSION_REVISION"

class EstadoInterrupt(str, Enum):
    ESPERANDO_RESPUESTA = "ESPERANDO_RESPUESTA"
    RESPONDIDO = "RESPONDIDO"
    PROCESADO = "PROCESADO"

class TipoRespuestaHITL(str, Enum):
    CORRECCION = "CORRECCION"
    CONFIRMACION = "CONFIRMACION"
    APROBACION = "APROBACION"
    ABANDONO = "ABANDONO"

class InterruptHITL(BaseModel):
    interrupt_id: str                           # UUID generado por MCP
    feature_id: str
    grafo: Literal["GRAFO_0"] = "GRAFO_0"
    tipo: TipoInterruptGrafo0
    estado: EstadoInterrupt = EstadoInterrupt.ESPERANDO_RESPUESTA
    payload: dict                               # Contenido específico por tipo
    respuesta: Optional[dict] = None            # Populated cuando estado=RESPONDIDO
    tipo_respuesta: Optional[TipoRespuestaHITL] = None
    creado_en: datetime
    respondido_en: Optional[datetime] = None
```

**Payload por tipo**:

```python
# CONTENIDO_INVALIDO
{
    "motivo": str,          # Por qué no puede analizarse
    "ejemplo_esperado": str # Qué tipo de contenido sí es válido
}

# DIAGNOSTICO_REVISION
{
    "se_diag": dict,        # Diagnóstico completo (TOON-formatted)
    "es_actualizacion": bool  # True si ya hubo una revisión anterior
}

# COMPRENSION_REVISION
{
    "se_comp": dict,        # Comprensión completa (TOON-formatted)
    "es_actualizacion": bool
}
```

---

## 4. Eventos WebSocket (EventoWS)

Schema de los mensajes enviados del servidor al cliente WebSocket. No persisten — son efímeros.

```python
class TipoEventoWS(str, Enum):
    GRAFO_INICIADO = "GRAFO_INICIADO"
    ANALIZANDO = "ANALIZANDO"
    DIAGNOSTICO_LISTO = "DIAGNOSTICO_LISTO"
    INTERRUPT_HITL = "INTERRUPT_HITL"
    DIAGNOSTICO_ACTUALIZADO = "DIAGNOSTICO_ACTUALIZADO"
    COMPRENSION_LISTA = "COMPRENSION_LISTA"
    COMPRENSION_ACTUALIZADA = "COMPRENSION_ACTUALIZADA"
    GRAFO_COMPLETADO = "GRAFO_COMPLETADO"
    GRAFO_TERMINADO_SIN_ARTEFACTOS = "GRAFO_TERMINADO_SIN_ARTEFACTOS"
    CONTENIDO_INVALIDO = "CONTENIDO_INVALIDO"
    GRAFO_ERROR = "GRAFO_ERROR"
    RESPUESTA_DUPLICADA_IGNORADA = "RESPUESTA_DUPLICADA_IGNORADA"

class EventoWS(BaseModel):
    tipo_evento: TipoEventoWS
    feature_id: str
    timestamp: datetime
    payload: dict = Field(default_factory=dict)

    def to_json(self) -> str:
        return self.model_dump_json()
```

**Payload mínimo por tipo**:

| tipo_evento | payload fields |
|---|---|
| `GRAFO_INICIADO` | `{ "fase": "PRE_VALIDACION" }` |
| `ANALIZANDO` | `{ "nodo": str, "token": str }` (streaming tokens) |
| `DIAGNOSTICO_LISTO` | `{ "se_diag": dict, "interrupt_id": str }` |
| `INTERRUPT_HITL` | `{ "interrupt_id": str, "tipo": str, "payload": dict }` |
| `DIAGNOSTICO_ACTUALIZADO` | `{ "se_diag": dict, "interrupt_id": str }` |
| `COMPRENSION_LISTA` | `{ "se_comp": dict, "interrupt_id": str }` |
| `COMPRENSION_ACTUALIZADA` | `{ "se_comp": dict, "interrupt_id": str }` |
| `GRAFO_COMPLETADO` | `{ "mensaje": "Grafo 1 puede iniciar" }` |
| `GRAFO_TERMINADO_SIN_ARTEFACTOS` | `{ "motivo": str }` |
| `CONTENIDO_INVALIDO` | `{ "motivo": str, "ejemplo_esperado": str, "intento": int }` |
| `GRAFO_ERROR` | `{ "nodo": str, "error": str, "reintentos": int }` |
| `RESPUESTA_DUPLICADA_IGNORADA` | `{ "interrupt_id": str }` |

---

## 5. Request/Response schemas del servicio (Pydantic v2)

### POST /features/{feature_id}/hitl/responder

```python
class RespuestaHITLRequest(BaseModel):
    interrupt_id: str = Field(min_length=36, max_length=36)  # UUID
    tipo: TipoRespuestaHITL
    payload: dict = Field(default_factory=dict)
    # payload.correcciones: str  para tipo=CORRECCION
    # payload vacío para tipo=CONFIRMACION, APROBACION, ABANDONO

class RespuestaHITLResponse(BaseModel):
    status: Literal["ACEPTADO", "DUPLICADO_IGNORADO"]
    interrupt_id: str
    mensaje: str
```

### Configuración del servicio (pydantic-settings)

```python
class Settings(BaseSettings):
    # LLM
    openai_api_key: str
    openai_model: str = "gpt-4o"

    # MCP
    mcp_server_url: str                    # http://mcp-server:8001

    # API Backend (internal)
    api_backend_url: str                   # http://api-backend:8000
    service_token: str                     # UUID v4, rotado per deploy

    # PostgreSQL (checkpointer)
    database_url: str                      # postgresql+asyncpg://...
    db_pool_size: int = 20
    db_max_overflow: int = 40
    db_pool_recycle: int = 3600

    # Observabilidad
    log_level: str = "INFO"
    otel_exporter_otlp_endpoint: str = ""  # Vacío = disable
    langchain_tracing_v2: bool = False

    # WebSocket
    ws_queue_maxsize: int = 1000

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)
```

---

## 6. Tablas PostgreSQL gestionadas por LangGraph (automáticas)

El `AsyncPostgresSaver` crea y gestiona estas tablas automáticamente. No se deben crear manualmente.

| Tabla | Descripción |
|---|---|
| `langgraph_checkpoints` | Estado serializado del grafo por `thread_id` + `checkpoint_ns` |
| `langgraph_writes` | Log de writes intermedios entre nodos |
| `langgraph_migrations` | Versión del schema del checkpointer |

**Index requerido** (crear manualmente para performance):
```sql
-- Índice mencionado en la constitución
CREATE INDEX CONCURRENTLY IF NOT EXISTS
    idx_langgraph_checkpoints_thread
    ON langgraph_checkpoints(thread_id, checkpoint_ns);
```

---

## 7. Relaciones entre capas

```
Portal (WebSocket client)
    │  WS /ws/features/{feature_id}
    ▼
grafo_0_diagnostico service
    │  asyncio.Task → graph.astream_events()
    ├──► MCP Server [Tool Contexto, Tool ADR, Tool Sesión, Tool InterruptHITL]
    │         │ persiste artefactos en PostgreSQL (canal agente)
    │         ▼
    │    PostgreSQL (artefactos MCP)
    │
    ├──► PostgreSQL (LangGraph checkpointer — automático)
    │
    └──► API Backend [POST /internal/features/{fid}/estado]
              │ UPDATE feature SET estado_flujo_feature = 'ELICITANDO'
              ▼
         PostgreSQL (entidades de dominio — canal aplicación)
```
