# MVP-00: Foundation Infrastructure

**Estado Entrada**: —
**Estado Salida**: `BORRADOR`
**Estimación**: 80-105h
**Nivel Riesgo**: 🔴 MEDIO

---

## Objetivos

Establecer la infraestructura base atómica del sistema. Comprende:

1. **Base de datos PostgreSQL** con el esquema de dominio completo y migraciones Alembic.
2. **Main API (FastAPI Gateway)** — único punto de entrada del canal Aplicación. Expone CRUD + endpoints HITL + relay SSE al frontend.
3. **MCP Server (Python)** — único canal de escritura de artefactos de agente. Respuestas en **formato TOON** para economizar tokens. Emite SSE al API en cada interrupt HITL.
4. **Angular Portal (v20+)** — esqueleto standalone con routing, servicios base, pantallas S0 (Dashboard) y S1 (Borrador).

### Regla de canal (inviolable — aplica a todos los MVPs)

| Canal | Quién lo usa | Qué pasa por él |
|---|---|---|
| **Aplicación** | Frontend ↔ API Backend | CRUD de dominio, transiciones de estado, respuestas HITL |
| **Agente** | LangGraph / Sub-agentes ↔ MCP Server | Artefactos de agente, GI drafts, ADRs, NFRs, HUs, PRDs |

- Los **agentes nunca llaman al API ni a SQL directamente**. Solo usan MCP Tools.
- El **frontend nunca llama al MCP**. Solo consume la API Backend.
- Las transiciones de estado automáticas internas (e.g., `ELICITANDO`, `GI_FINAL_PENDIENTE`) son señalizadas por los grafos vía `POST /internal/features/{fid}/estado` con header `X-Service-Token`.
- El mecanismo HITL usa **SSE relay**: MCP emite SSE → API hace relay → Portal vía `/features/{fid}/hitl/stream`.

---

## Arquitectura de Servicios

```
docker-compose
├── postgres:15          → base de datos centralizada
├── pgadmin              → administración BD
├── main-api             → FastAPI puerto 8000 (canal Aplicación)
├── mcp-server           → Python MCP puerto 8010 (canal Agente)
└── portal-frontend      → Angular dev-server puerto 4200
```

Cada grafo LangGraph (Grafos 0–4) será un servicio separado, añadido en MVPs 01–05. En este MVP solo se levanta la infraestructura base.

---

## Tareas Atómicas a Implementar

### 1. Infraestructura y Base de Datos (PostgreSQL + shared-core)

- [ ] Crear `docker-compose.yml` con servicios: `postgres:15`, `pgadmin`, `main-api`, `mcp-server`, `portal-frontend`.
- [ ] Inicializar base de datos `botsquad_studio`.
- [ ] Crear proyecto Python compartido: `uv init shared-core`.
- [ ] Instalar dependencias: `uv add sqlalchemy alembic psycopg2-binary pydantic pydantic-settings`.
- [ ] Implementar **Utilidad TOON**: conversor bidireccional `Python dict/Pydantic ↔ TOON string` para uso del MCP.

#### Modelos SQLAlchemy — Dominio completo

Todos los modelos en español, siguiendo el lenguaje del dominio.

**Canal Aplicación (API gestiona):**

- [ ] `Proyecto` — `id`, `nombre`, `descripcion`, `creadoEn`, `actualizadoEn`
- [ ] `Feature` — `id`, `proyectoId FK`, `tituloIdea`, `descripcionIdea`, `estadoFlujo Enum(EstadoFlujoFeature)`, `ltResponsableId`, `creadoEn`, `actualizadoEn`
- [ ] `EstadoFlujoFeature` (Enum) — `BORRADOR | DIAGNOSTICANDO | ELICITANDO | ELICITACION_COMPLETADA | GI_BORRADOR | DEFINIENDO_REQ_TECNICOS | GI_FINAL_PENDIENTE | REQ_TECNICOS_APROBADOS | GENERANDO_HU | HU_APROBADAS | LISTA_PARA_DESARROLLO`
- [ ] `SesionElicitacion` — `id`, `featureId FK`, `tipo Enum(ELICITACION|DEFINICION_TECNICA)`, `estadoSesion Enum(ACTIVA|CERRADA)`, `rondaActual INT`, `creadoEn`, `cerradaEn nullable`
- [ ] `TandaPreguntas` — `id`, `sesionId FK`, `orden INT`, `preguntasJson JSONB`, `creadoEn`
- [ ] `RespuestaHumano` — `id`, `tandaId FK`, `autorRol Enum(PO|LT)`, `contenido TEXT`, `registradoEn`
- [ ] `InterruptHITL` — `id`, `featureId FK`, `grafo VARCHAR`, `tipo VARCHAR`, `estado Enum(ESPERANDO_RESPUESTA|RESPONDIDO|PROCESADO)`, `payloadPregunta JSONB`, `respuestaHumana TEXT nullable`, `respondidoEn nullable`, `creadoEn`

**Canal Agente (MCP gestiona, API solo lee):**

- [ ] `ArtefactoMemoriaAgente` — `id`, `featureId FK nullable`, `tipoArtefacto Enum(SE_VIAB|SE_DIAG|SE_COMP|GI_BORRADOR|GI_FINAL|CONTEXTO_SESION|SESION_ELICITACION|SESION_TECNICA|TANDA_PREGUNTAS|RESPUESTA_HUMANO|PLAN_DESARROLLO|HISTORIA_USUARIO|PRD)`, `version INT`, `payload JSONB`, `creadoEn`, `actualizadoEn`
- [ ] `ComponenteTecnico` — `id`, `featureId FK`, `nombre`, `tipo Enum(SERVICIO|MODULO|LIBRERIA|CAPA|WORKER|JOB)`, `responsabilidad TEXT`, `tecnologias JSONB (string[])`, `creadoEn`
- [ ] `NFR` — `id`, `featureId FK`, `metrica VARCHAR`, `valor FLOAT`, `unidad VARCHAR`, `tipo Enum(LATENCIA|DISPONIBILIDAD|THROUGHPUT|SEGURIDAD)`, `contexto TEXT nullable`, `estado Enum(BORRADOR|EN_REVISION|CONFIRMADO)`, `creadoEn`
- [ ] `ADR` — `id`, `featureId FK nullable`, `proyectoId FK nullable`, `titulo`, `contexto TEXT`, `alternativas JSONB (min 2 para FORMAL)`, `decisionElegida TEXT`, `consecuencias TEXT`, `tipoADR Enum(FORMAL|DECISION_IMPLEMENTACION)`, `alcance Enum(GLOBAL|PROYECTO|FEATURE)`, `capa VARCHAR`, `grafoOrigen VARCHAR`, `subagente VARCHAR`, `estado Enum(BORRADOR|APROBADO|VIGENTE|OBSOLETO)`, `creadoEn`
- [ ] `PlanDesarrollo` — `id`, `featureId FK`, `objetivosJson JSONB`, `componentesJson JSONB`, `version INT`, `aprobadoPor VARCHAR nullable`, `aprobadoEn nullable`, `creadoEn`
- [ ] `HistoriaUsuario` — `id`, `featureId FK`, `planDesarrolloId FK nullable`, `titulo`, `rol TEXT`, `accion TEXT`, `beneficio TEXT`, `criteriosAceptacionJson JSONB`, `componente VARCHAR`, `dependenciasJson JSONB`, `workerResponsable VARCHAR`, `estado Enum(PENDIENTE_REVISION|APROBADA|EN_ITERACION|CON_PRD)`, `comentarioPO TEXT nullable`, `version INT`, `creadoEn`, `actualizadoEn`
- [ ] `PRD` — `id`, `featureId FK`, `huIdsJson JSONB`, `titulo VARCHAR`, `contenidoMarkdown TEXT`, `conflictosJson JSONB nullable`, `version INT`, `estado Enum(EN_CONSTRUCCION|EN_REVISION_LT|APROBADO)`, `feedbackRevision TEXT nullable`, `estadoFeedback VARCHAR nullable`, `aprobadoPor VARCHAR nullable`, `aprobadoEn nullable`, `creadoEn`, `actualizadoEn`

- [ ] Generar primera migración Alembic con todos los modelos.
- [ ] Correr migración y verificar todas las tablas en pgAdmin.

### 2. Main API (FastAPI Gateway — Canal Aplicación)

- [ ] Inicializar proyecto `uv init main-api`.
- [ ] Instalar: `uv add fastapi uvicorn sqlalchemy asyncpg psycopg2-binary pydantic-settings python-jose httpx`.
- [ ] Configurar CORS (origen `http://localhost:4200`).
- [ ] Configurar `settings.py` con `DATABASE_URL`, `SERVICE_TOKEN` (para validar señales de grafos), `MCP_SSE_URL`.

#### Esquemas Pydantic

- [ ] `ProyectoCreate/Response`
- [ ] `FeatureCreate/Update/Response` — incluye `estadoFlujo`, `ltResponsableId`
- [ ] `EstadoTransicionRequest` — `{ estadoFlujo, [campos opcionales por transición] }`

#### Rutas CRUD Base

- [ ] `POST /proyectos` — INSERT proyecto
- [ ] `GET /proyectos` — SELECT ORDER BY creadoEn DESC
- [ ] `POST /proyectos/{pid}/features` — INSERT feature con `estadoFlujo=BORRADOR`
- [ ] `GET /proyectos/{pid}/features` — SELECT con estadoFlujo para dashboard
- [ ] `GET /features/{fid}` — SELECT feature JOIN proyecto
- [ ] `PATCH /features/{fid}` — UPDATE campos editables (título, descripción)

#### Infraestructura SSE (relay de interrupts HITL)

- [ ] Implementar `SSEManager` — gestor en memoria de conexiones SSE activas por `featureId`.
- [ ] `GET /features/{fid}/hitl/stream` — endpoint SSE; cliente se suscribe y recibe eventos en tiempo real.
- [ ] `GET /features/{fid}/hitl/activo` — polling endpoint; devuelve `InterruptHITL` con `estado=ESPERANDO_RESPUESTA`.
- [ ] `POST /features/{fid}/hitl/responder` — recibe `{ interruptId, respuesta, rol }`; marca interrupt RESPONDIDO; lanza BackgroundTask para reanudar el grafo pausado.
- [ ] Endpoint SSE para evaluación pre-feature: `GET /evaluacion/{evalId}/hitl/stream` (usado por Grafo 0 antes de crear el registro).
- [ ] `POST /evaluacion/{evalId}/hitl/responder` — equivalente pero con `evalId` (Fase 0 de Grafo 0).

#### Endpoint Interno (solo service token)

- [ ] `POST /internal/features/{fid}/estado` — acepta **solo** `X-Service-Token` (rechaza JWT); estados permitidos: `ELICITANDO`, `GI_FINAL_PENDIENTE`. Grafos 0 y 2 lo llaman respectivamente.
- [ ] `POST /internal/features/crear` — acepta **solo** `X-Service-Token`; crea feature en BD si Grafo 0 declara idea VIABLE; devuelve `featureId`.

#### Suscripción al SSE del MCP

- [ ] Implementar `MCPSSEClient` — cliente que se suscribe al `GET /mcp/sse/interrupts` del MCP Server y hace relay de eventos al `SSEManager` interno.

### 3. MCP Server (Python — Canal Agente)

- [ ] Inicializar proyecto `uv init mcp-server`.
- [ ] Configurar servidor MCP estándar con soporte a herramientas Python.
- [ ] Instalar: `uv add mcp sqlalchemy asyncpg psycopg2-binary pydantic`.

#### Middleware TOON

- [ ] Implementar `TOONSerializer`: toda respuesta de herramientas de **lectura** se formatea a TOON antes de retornar al LLM. Las escrituras aceptan tanto JSON como TOON.
- [ ] El formato TOON usa claves cortas y omite campos `null`/vacíos para minimizar tokens.

#### Gobierno ACL

- [ ] Implementar `GobiernoMCP` — interceptor transversal que valida en cada escritura:
  1. El `grafo` emisor tiene permiso para escribir ese `tipoArtefacto`.
  2. El `estadoFlujo` de la feature es compatible con la escritura.
  3. Inserta registro en tabla `AuditoriaArtefacto` (herramienta, grafo, featureId, tipoArtefacto, accion, timestamp).
  4. Asigna `version N+1` en cada PUT.

Matriz ACL:

| Grafo | Puede ESCRIBIR |
|---|---|
| Grafo 0 | `SE_VIAB`, `SE_DIAG`, `SE_COMP`, `CONTEXTO_SESION`, `InterruptHITL` (tipos: VIABILIDAD_REVISION, DIAGNOSTICO_REVISION, COMPRENSION_REVISION) |
| Grafo 1 | `GI_BORRADOR`, `SESION_ELICITACION`, `TANDA_PREGUNTAS`, `RESPUESTA_HUMANO`, `CONTEXTO_SESION`, `InterruptHITL` (tipo: TANDA_PREGUNTAS) |
| Grafo 2 | `GI_FINAL`, `COMPONENTE_TECNICO`, `ADR` (FORMAL + DECISION_IMPLEMENTACION), `NFR`, `SESION_TECNICA`, `TANDA_PREGUNTAS`, `RESPUESTA_HUMANO`, `CONTEXTO_SESION`, `InterruptHITL` (tipos: TANDA_PREGUNTAS, GI_REVISION) |
| Grafo 3 | `PLAN_DESARROLLO`, `HISTORIA_USUARIO`, `ADR` (solo DECISION_IMPLEMENTACION), `CONTEXTO_SESION`, `InterruptHITL` (tipos: PLAN_REVISION, HU_REVISION, HU_SET_LISTO) |
| Grafo 4 | `PRD`, `ADR` (solo DECISION_IMPLEMENTACION), `CONTEXTO_SESION`, `InterruptHITL` (tipo: PRD_REVISION) |
| Todos | LECTURA de ADR (todos los alcances + todos los grafos) |

#### Herramienta Base: `InterruptHITL`

- [ ] **POST InterruptHITL** — persiste el interrupt; emite SSE al Main API via `POST /mcp/sse/emit` o mediante un canal interno.
  - Campos: `featureId`, `grafo`, `tipo`, `estado=ESPERANDO_RESPUESTA`, `payloadPregunta JSONB`, `creadoEn`.
  - Al persistir: emite SSE `{ event: interrupt, data: { interruptId, tipo, payload } }` para que el API relay lo envíe al portal.
- [ ] **GET InterruptHITL** — lee interrupt con `estado=RESPONDIDO` para un `featureId`; retorna `respuestaHumana` en TOON.
- [ ] **PUT InterruptHITL estado=PROCESADO** — lo marca como procesado tras incorporar la respuesta en el grafo.

#### Emisión SSE desde MCP

- [ ] `GET /mcp/sse/interrupts` — endpoint SSE al que el Main API se suscribe; emite cada nuevo interrupt creado.

### 4. Frontend Angular (v20+ — Portal)

- [ ] Generar proyecto: `ng new portal-frontend --standalone --routing --style=css`.
- [ ] Configurar Tailwind CSS v4.
- [ ] Configurar `environment.ts` con `apiUrl: 'http://localhost:8000'`.

#### Servicios Base

- [ ] `ProyectoService` — CRUD `/proyectos`.
- [ ] `FeatureService` — CRUD `/features`; `patchEstado(fid, body)` para transiciones de estado.
- [ ] `HitlService` — suscripción SSE via `EventSource` a `/features/{fid}/hitl/stream`; método `responder(fid, interruptId, respuesta)` que hace `POST /features/{fid}/hitl/responder`.

#### Componentes UI Base

- [ ] `LayoutComponent` — sidebar + main content + router outlet.
- [ ] `BadgeEstadoComponent` — badge de color por `EstadoFlujoFeature` (colores definidos por estado).
- [ ] `SseStatusIndicatorComponent` — indicador visual de conexión SSE activa.

#### Pantallas (Rutas)

- [ ] **S0 — Dashboard** (`/`) — lista de proyectos y features con badge de estado. `GET /proyectos` + `GET /proyectos/{pid}/features`.
- [ ] **S1 — Borrador** (`/features/nueva`) — formulario para crear feature: título + descripción. Al confirmar: `POST /proyectos/{pid}/features` → navega a S2.

---

## Contratos de Datos Clave

### Feature (respuesta API)

```json
{
  "id": "uuid",
  "proyectoId": "uuid",
  "tituloIdea": "string",
  "descripcionIdea": "string",
  "estadoFlujo": "BORRADOR",
  "ltResponsableId": "string | null",
  "creadoEn": "datetime",
  "actualizadoEn": "datetime"
}
```

### EstadoTransicionRequest (PATCH /features/{fid}/estado)

```json
{ "estadoFlujo": "DIAGNOSTICANDO" }
```

### InterruptHITL (GET /features/{fid}/hitl/activo)

```json
{
  "id": "uuid",
  "featureId": "uuid",
  "grafo": "GRAFO_0",
  "tipo": "DIAGNOSTICO_REVISION",
  "estado": "ESPERANDO_RESPUESTA",
  "payloadPregunta": { "contenido": "..." },
  "creadoEn": "datetime"
}
```

### Señal Interna de Grafo (POST /internal/features/{fid}/estado)

```
Headers: { X-Service-Token: <SERVICE_TOKEN> }
Body:    { estadoFlujo: "ELICITANDO" }
```

La API rechaza con HTTP 401 si el token no coincide. Solo acepta `ELICITANDO` y `GI_FINAL_PENDIENTE`.

---

## Flujo SSE HITL (aplica a todos los MVPs)

```
Grafo escribe InterruptHITL via MCP Tool
    │
    ▼
MCP emite SSE → GET /mcp/sse/interrupts
    │
    ▼
Main API (MCPSSEClient) recibe evento
    │
    ▼
Main API reenvía via SSE → GET /features/{fid}/hitl/stream
    │
    ▼
Portal (EventSource) recibe evento y muestra interrupt al usuario
    │
    ▼  (usuario responde)
Portal → POST /features/{fid}/hitl/responder { interruptId, respuesta }
    │
    ▼
API marca InterruptHITL RESPONDIDO (en MCP)
API add_task(reanudar_grafo, thread_id, interruptId, respuesta)
    │
    ▼
LangGraph ainvoke(Command(resume={interruptId: respuesta}), config={thread_id})
```

---

## Checklist de Verificación

- [ ] `docker-compose up --build` levanta todos los servicios sin errores.
- [ ] PostgreSQL accesible con todas las tablas del dominio creadas.
- [ ] `GET http://localhost:8000/docs` muestra Swagger UI con todos los endpoints base.
- [ ] `POST /proyectos` + `POST /proyectos/{pid}/features` crea feature con `estadoFlujo=BORRADOR`.
- [ ] `GET /features/{fid}/hitl/stream` abre conexión SSE sin errores en el navegador.
- [ ] `POST /internal/features/{fid}/estado` con `X-Service-Token` válido actualiza el estado.
- [ ] `POST /internal/features/{fid}/estado` sin token válido devuelve HTTP 401.
- [ ] Angular compila y muestra S0 (Dashboard) y S1 (Borrador) sin errores.
- [ ] Herramientas MCP devuelven strings en formato TOON correctamente parseados.
- [ ] `GobiernoMCP` rechaza con 403 si un grafo intenta escribir un `tipoArtefacto` fuera de su ACL.
