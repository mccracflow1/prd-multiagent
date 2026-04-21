# SPEC-MVP-00: Foundation Infrastructure
> **Gestor de Proyecto** — Especificación Detallada de Implementación

| Campo | Valor |
|---|---|
| **MVP** | MVP-00 |
| **Estado Entrada** | — (punto de partida) |
| **Estado Salida** | `BORRADOR` (feature creada en BD) |
| **Estimación Total** | 80–105 h |
| **Riesgo** | 🔴 MEDIO |
| **Equipo sugerido** | 2 devs backend + 1 dev frontend |
| **Referencia** | `plan/agents/AGENT-MVP-00-FOUNDATION.md` |

---

## Regla inviolable de canal (aplica a todos los MVPs)

| Canal | Quién | Qué pasa por él |
|---|---|---|
| **Aplicación** | Frontend ↔ API Backend | CRUD, transiciones de estado, HITL responses |
| **Agente** | LangGraph / Sub-agentes ↔ MCP Server | Artefactos de agente, GI, ADRs, HUs, PRDs |

- Agentes **nunca** llaman al API ni a SQL directamente.
- Frontend **nunca** llama al MCP.

---

## Descomposición en Etapas

```
Etapa 1 → Etapa 2 → Etapa 3 → Etapa 4
Infra DB   Main API   MCP Server  Angular Portal
(20-25h)   (25-30h)   (20-25h)    (15-25h)
```

---

## Etapa 1 — Infraestructura y Base de Datos

**Objetivo:** Levantar el entorno Docker completo y crear el esquema de dominio en PostgreSQL.

**Estimación:** 20–25 h  
**Responsable sugerido:** Backend Dev #1  
**Prerequisito:** ninguno (punto de partida)

### Tareas

#### 1.1 Docker Compose

- [ ] Crear `docker-compose.yml` en la raíz del repositorio con los servicios:
  - `postgres:15` — base de datos, puerto `5432`, volumen persistente
  - `pgadmin` — administración BD, puerto `5050`
  - `main-api` — FastAPI, puerto `8000`, depende de `postgres`
  - `mcp-server` — Python MCP, puerto `8010`, depende de `postgres`
  - `portal-frontend` — Angular dev-server, puerto `4200`
- [ ] Crear archivo `.env` con: `POSTGRES_DB=botsquad_studio`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `SERVICE_TOKEN` (UUID v4 secreto), `MCP_SSE_URL=http://mcp-server:8010`
- [ ] Crear `docker-compose.override.yml` para desarrollo local (mount de código fuente, hot-reload)
- [ ] Verificar: `docker-compose up --build` levanta sin errores

#### 1.2 Proyecto shared-core

- [ ] Ejecutar `uv init shared-core` en `/shared-core`
- [ ] Instalar dependencias: `uv add sqlalchemy alembic psycopg2-binary pydantic pydantic-settings`
- [ ] Crear estructura de carpetas:
  ```
  shared-core/
  ├── models/
  │   ├── __init__.py
  │   ├── aplicacion.py    ← modelos canal Aplicación
  │   └── agente.py        ← modelos canal Agente
  ├── database.py          ← engine + sessionmaker
  ├── settings.py          ← pydantic-settings con DATABASE_URL
  └── toon/
      ├── __init__.py
      └── serializer.py    ← utilidad TOON
  ```

#### 1.3 Utilidad TOON

- [ ] Implementar `TOONSerializer` en `shared-core/toon/serializer.py`:
  - `to_toon(data: dict | BaseModel) -> str` — convierte a string TOON (claves cortas, omite `null`/vacíos)
  - `from_toon(text: str) -> dict` — parsea string TOON a dict Python
  - Esquema de abreviaciones: definir mapa de campo → clave corta (ej: `featureId` → `fId`, `estadoFlujo` → `ef`)
  - Tests unitarios: al menos 5 casos (objeto complejo, campos null, lista vacía, lista con items, round-trip)

#### 1.4 Modelos SQLAlchemy — Canal Aplicación

Todos los modelos en español. Usar `Base = DeclarativeBase()`.

- [ ] `Proyecto` (`proyectos`):
  ```
  id: UUID PK default uuid4
  nombre: str NOT NULL
  descripcion: str nullable
  creado_en: datetime default now
  actualizado_en: datetime default now onupdate now
  ```

- [ ] `EstadoFlujoFeature` (Enum Python + PostgreSQL):
  ```
  BORRADOR, DIAGNOSTICANDO, ELICITANDO, ELICITACION_COMPLETADA,
  GI_BORRADOR, DEFINIENDO_REQ_TECNICOS, GI_FINAL_PENDIENTE,
  REQ_TECNICOS_APROBADOS, GENERANDO_HU, HU_APROBADAS, LISTA_PARA_DESARROLLO
  ```

- [ ] `Feature` (`features`):
  ```
  id, proyecto_id FK(proyectos), titulo_idea str NOT NULL,
  descripcion_idea TEXT, estado_flujo Enum(EstadoFlujoFeature) default BORRADOR,
  lt_responsable_id str nullable, gi_artefacto_id UUID nullable,
  creado_en, actualizado_en
  ```

- [ ] `SesionElicitacion` (`sesiones_elicitacion`):
  ```
  id, feature_id FK(features), tipo Enum(ELICITACION|DEFINICION_TECNICA),
  estado_sesion Enum(ACTIVA|CERRADA) default ACTIVA,
  ronda_actual INT default 1, creado_en, cerrada_en nullable
  ```

- [ ] `TandaPreguntas` (`tandas_preguntas`):
  ```
  id, sesion_id FK(sesiones_elicitacion), orden INT,
  preguntas_json JSONB NOT NULL, creado_en
  ```

- [ ] `RespuestaHumano` (`respuestas_humano`):
  ```
  id, tanda_id FK(tandas_preguntas), autor_rol Enum(PO|LT),
  contenido TEXT NOT NULL, registrado_en datetime default now
  ```

- [ ] `InterruptHITL` (`interrupts_hitl`):
  ```
  id, feature_id FK(features) nullable, grafo VARCHAR,
  tipo VARCHAR NOT NULL, estado Enum(ESPERANDO_RESPUESTA|RESPONDIDO|PROCESADO),
  payload_pregunta JSONB, respuesta_humana TEXT nullable,
  respondido_en nullable, creado_en
  ```

#### 1.5 Modelos SQLAlchemy — Canal Agente (MCP gestiona)

- [ ] `TipoArtefacto` (Enum):
  ```
  SE_VIAB, SE_DIAG, SE_COMP, GI_BORRADOR, GI_FINAL, CONTEXTO_SESION,
  SESION_ELICITACION, SESION_TECNICA, TANDA_PREGUNTAS, RESPUESTA_HUMANO,
  PLAN_DESARROLLO, HISTORIA_USUARIO, PRD
  ```

- [ ] `ArtefactoMemoriaAgente` (`artefactos_memoria_agente`):
  ```
  id, feature_id FK nullable, tipo_artefacto Enum(TipoArtefacto),
  version INT default 1, payload JSONB NOT NULL,
  creado_en, actualizado_en
  INDEX (feature_id, tipo_artefacto)
  ```

- [ ] `ComponenteTecnico` (`componentes_tecnicos`):
  ```
  id, feature_id FK, nombre str, tipo Enum(SERVICIO|MODULO|LIBRERIA|CAPA|WORKER|JOB),
  responsabilidad TEXT, tecnologias JSONB (list[str]),
  interfaces_expuestas JSONB nullable, creado_en
  ```

- [ ] `NFR` (`nfrs`):
  ```
  id, feature_id FK, metrica VARCHAR, valor FLOAT, unidad VARCHAR,
  tipo Enum(LATENCIA|DISPONIBILIDAD|THROUGHPUT|SEGURIDAD),
  contexto TEXT nullable, estado Enum(BORRADOR|EN_REVISION|CONFIRMADO) default BORRADOR,
  creado_en
  ```

- [ ] `ADR` (`adrs`):
  ```
  id, feature_id FK nullable, proyecto_id FK nullable,
  titulo str, contexto TEXT, alternativas JSONB (min 2 para FORMAL),
  decision_elegida TEXT, consecuencias TEXT,
  tipo_adr Enum(FORMAL|DECISION_IMPLEMENTACION),
  alcance Enum(GLOBAL|PROYECTO|FEATURE), capa VARCHAR,
  grafo_origen VARCHAR, subagente VARCHAR,
  estado Enum(PROPUESTO|APROBADO|VIGENTE|OBSOLETO|RECHAZADO|DEPRECADO) default PROPUESTO,
  creado_en
  ```

- [ ] `PlanDesarrollo` (`planes_desarrollo`):
  ```
  id, feature_id FK, titulo str, descripcion str,
  objetivos JSONB, componentes JSONB,
  aprobado_por VARCHAR nullable, aprobado_en nullable, creado_en
  ```

- [ ] `HistoriaUsuario` (`historias_usuario`):
  ```
  id, feature_id FK, plan_desarrollo_id FK nullable,
  titulo str, como TEXT, quiero TEXT, para TEXT,
  criterios_aceptacion_json JSONB, componente VARCHAR,
  dependencias JSONB, worker_responsable VARCHAR,
  estado Enum(BORRADOR|PENDIENTE_REVISION|APROBADA|EN_ITERACION|CON_PRD) default BORRADOR,
  comentario_po TEXT nullable, version INT default 1, creado_en, actualizado_en
  ```

- [ ] `PRD` (`prds`):
  ```
  id, feature_id FK, hu_ids JSONB, titulo VARCHAR,
  contenido_markdown TEXT, conflictos_json JSONB nullable,
  version INT default 1,
  estado Enum(EN_CONSTRUCCION|EN_REVISION_LT|APROBADO) default EN_CONSTRUCCION,
  feedback_revision TEXT nullable, tipo_feedback VARCHAR nullable,
  aprobado_por VARCHAR nullable, aprobado_en nullable, creado_en, actualizado_en
  ```

- [ ] `AuditoriaArtefacto` (`auditoria_artefactos`) — tabla de auditoría del gobierno MCP:
  ```
  id, herramienta VARCHAR, grafo VARCHAR, feature_id UUID nullable,
  tipo_artefacto VARCHAR, accion VARCHAR, timestamp datetime default now
  ```

#### 1.6 Migraciones Alembic

- [ ] Ejecutar `alembic init migrations` en `shared-core/`
- [ ] Configurar `alembic.ini` con `sqlalchemy.url` leyendo de env
- [ ] Generar primera migración: `alembic revision --autogenerate -m "initial_schema"`
- [ ] Aplicar: `alembic upgrade head`
- [ ] Verificar en pgAdmin: todas las tablas creadas con columnas y tipos correctos

### Criterios de Aceptación — Etapa 1

- [ ] `docker-compose up --build` arranca todos los servicios sin errores
- [ ] pgAdmin accesible en `http://localhost:5050` muestra la DB `botsquad_studio`
- [ ] Todas las tablas del dominio existen en PostgreSQL con las columnas correctas
- [ ] `alembic current` muestra la migración `head` aplicada
- [ ] `TOONSerializer.to_toon()` y `from_toon()` pasan todos los tests unitarios

---

## Etapa 2 — Main API (FastAPI Gateway)

**Objetivo:** Implementar el único punto de entrada del canal Aplicación.

**Estimación:** 25–30 h  
**Responsable sugerido:** Backend Dev #1  
**Prerequisito:** Etapa 1 completada (tablas en BD)

### Tareas

#### 2.1 Inicialización del proyecto

- [ ] `uv init main-api` en `/main-api`
- [ ] Instalar: `uv add fastapi uvicorn sqlalchemy asyncpg psycopg2-binary pydantic-settings python-jose httpx sse-starlette`
- [ ] Estructura de carpetas:
  ```
  main-api/
  ├── app/
  │   ├── main.py           ← FastAPI app + CORS + routers
  │   ├── settings.py       ← DATABASE_URL, SERVICE_TOKEN, MCP_SSE_URL
  │   ├── database.py       ← async engine + session
  │   ├── dependencies.py   ← get_db, verify_service_token
  │   ├── schemas/          ← Pydantic schemas
  │   │   ├── proyecto.py
  │   │   ├── feature.py
  │   │   └── hitl.py
  │   ├── routers/
  │   │   ├── proyectos.py
  │   │   ├── features.py
  │   │   └── hitl.py
  │   └── services/
  │       ├── sse_manager.py
  │       └── mcp_sse_client.py
  └── pyproject.toml
  ```
- [ ] Configurar CORS: `allow_origins=["http://localhost:4200"]`, `allow_methods=["*"]`, `allow_headers=["*"]`

#### 2.2 Schemas Pydantic

- [ ] `ProyectoCreate` — `{ nombre: str, descripcion: str | None }`
- [ ] `ProyectoResponse` — todos los campos + `id`, `creado_en`
- [ ] `FeatureCreate` — `{ titulo_idea: str, descripcion_idea: str, lt_responsable_id: str | None }`
- [ ] `FeatureUpdate` — `{ titulo_idea: str | None, descripcion_idea: str | None }`
- [ ] `FeatureResponse` — todos los campos incluyendo `estado_flujo`, `proyecto_id`
- [ ] `EstadoTransicionRequest` — `{ estado_flujo: EstadoFlujoFeature }`
- [ ] `HitlResponderRequest` — `{ interrupt_id: UUID, respuesta: str, rol: Literal["PO","LT"] }`
- [ ] `InterruptHITLResponse` — todos los campos del modelo

#### 2.3 Rutas CRUD Base

- [ ] `POST /proyectos` → INSERT, devuelve `ProyectoResponse`
- [ ] `GET /proyectos` → SELECT ORDER BY `creado_en DESC`, devuelve `list[ProyectoResponse]`
- [ ] `POST /proyectos/{pid}/features` → INSERT con `estado_flujo=BORRADOR`, devuelve `FeatureResponse`
- [ ] `GET /proyectos/{pid}/features` → SELECT WHERE `proyecto_id=pid`, devuelve `list[FeatureResponse]`
- [ ] `GET /features/{fid}` → SELECT JOIN proyecto, devuelve `FeatureResponse`
- [ ] `PATCH /features/{fid}` → UPDATE solo `titulo_idea` y `descripcion_idea`, devuelve `FeatureResponse`

#### 2.4 SSEManager

- [ ] Implementar `SSEManager` en `services/sse_manager.py`:
  - Dict interno: `{channel_id: list[asyncio.Queue]}`
  - `subscribe(channel_id) -> AsyncGenerator` — añade cola a la lista, hace yield de eventos, limpia al desconectar
  - `emit(channel_id, event_type, data)` — pone evento en todas las colas del canal
  - Channel IDs: tanto `featureId` como `evalId` son válidos

#### 2.5 Endpoints SSE HITL

- [ ] `GET /features/{fid}/hitl/stream` — SSE endpoint; subscribe al canal `fid`
- [ ] `GET /features/{fid}/hitl/activo` — GET polling; SELECT `interrupt_hitl WHERE feature_id=fid AND estado=ESPERANDO_RESPUESTA ORDER BY creado_en DESC LIMIT 1`
- [ ] `POST /features/{fid}/hitl/responder` — body: `HitlResponderRequest`; UPDATE `interrupt_hitl SET estado=RESPONDIDO, respuesta_humana=..., respondido_en=now`; lanza `BackgroundTask` para reanudar el grafo
- [ ] `GET /evaluacion/{eval_id}/hitl/stream` — SSE para canal `eval_id` (Fase 0 de Grafo 0)
- [ ] `POST /evaluacion/{eval_id}/hitl/responder` — equivalente para `eval_id`

#### 2.6 Endpoint Interno (solo X-Service-Token)

- [ ] Dependencia `verify_service_token(request)` en `dependencies.py`:
  - Lee header `X-Service-Token`
  - Compara con `settings.SERVICE_TOKEN`
  - Retorna HTTP 401 si no coincide
  - **Rechaza JWT** — este endpoint no acepta autenticación de usuario

- [ ] `POST /internal/features/{fid}/estado`:
  - Solo acepta `X-Service-Token`
  - Body: `{ estado_flujo: Literal["ELICITANDO", "GI_FINAL_PENDIENTE"] }`
  - UPDATE `feature SET estado_flujo=<nuevo estado>`
  - Si `ELICITANDO`: INSERT `sesion_elicitacion` ACTIVA + `add_task(lanzar_grafo_1)`
  - Si `GI_FINAL_PENDIENTE`: solo UPDATE estado

- [ ] `POST /internal/features/crear`:
  - Solo acepta `X-Service-Token`
  - Body: `{ proyecto_id, titulo_idea, descripcion_idea, lt_responsable_id? }`
  - INSERT `feature(estado_flujo=BORRADOR)` + UPDATE `estado_flujo=DIAGNOSTICANDO` en la misma transacción
  - Devuelve `{ feature_id: UUID }`

#### 2.7 MCPSSEClient

- [ ] Implementar `MCPSSEClient` en `services/mcp_sse_client.py`:
  - Se conecta a `GET {MCP_SSE_URL}/mcp/sse/interrupts` al arrancar la app
  - Por cada evento recibido: extrae `feature_id` o `eval_id` del payload
  - Llama `sse_manager.emit(channel_id, event_type="interrupt", data=payload)`
  - Reconexión automática con backoff exponencial si se corta la conexión

#### 2.8 Arranque de la app

- [ ] En `main.py`:
  - Registrar routers: `/proyectos`, `/features`, `/internal`
  - `@app.on_event("startup")`: iniciar `MCPSSEClient` como tarea async

### Criterios de Aceptación — Etapa 2

- [ ] `GET http://localhost:8000/docs` muestra Swagger con todos los endpoints
- [ ] `POST /proyectos` + `POST /proyectos/{pid}/features` crea feature con `estado_flujo=BORRADOR`
- [ ] `GET /features/{fid}/hitl/stream` abre SSE sin errores en el navegador (network tab)
- [ ] `POST /internal/features/{fid}/estado` con token válido actualiza estado
- [ ] `POST /internal/features/{fid}/estado` sin token válido retorna HTTP 401
- [ ] `POST /internal/features/crear` con token válido inserta feature y retorna `feature_id`

---

## Etapa 3 — MCP Server (Canal Agente)

**Objetivo:** Implementar el servidor MCP como único canal de escritura de artefactos de agente.

**Estimación:** 20–25 h  
**Responsable sugerido:** Backend Dev #2  
**Prerequisito:** Etapa 1 completada (tablas en BD)

### Tareas

#### 3.1 Inicialización del proyecto

- [ ] `uv init mcp-server` en `/mcp-server`
- [ ] Instalar: `uv add mcp sqlalchemy asyncpg psycopg2-binary pydantic fastapi uvicorn sse-starlette`
- [ ] Estructura:
  ```
  mcp-server/
  ├── server.py              ← FastMCP server + tools
  ├── settings.py
  ├── database.py
  ├── governance/
  │   ├── __init__.py
  │   └── acl.py             ← GobiernoMCP + ACL matrix
  ├── toon/
  │   └── serializer.py      ← importado desde shared-core o reimplementado
  ├── tools/
  │   ├── contexto.py
  │   ├── sesion.py
  │   ├── gi.py
  │   ├── plan_hu.py
  │   ├── prd.py
  │   └── interrupt_hitl.py
  └── sse/
      └── emitter.py         ← SSE endpoint hacia Main API
  ```

#### 3.2 Middleware TOON

- [ ] Implementar `TOONSerializer` (puede compartir código con `shared-core`)
- [ ] Crear decorador `@returns_toon` que aplica `to_toon()` a toda respuesta de lectura
- [ ] Las escrituras aceptan JSON del LLM (sin necesidad de TOON en la entrada)

#### 3.3 Gobierno ACL — GobiernoMCP

- [ ] Implementar `GobiernoMCP` en `governance/acl.py`:
  ```python
  ACL_MATRIX = {
    "GRAFO_0": {"write": ["SE_VIAB","SE_DIAG","SE_COMP","CONTEXTO_SESION","InterruptHITL"]},
    "GRAFO_1": {"write": ["GI_BORRADOR","SESION_ELICITACION","TANDA_PREGUNTAS","RESPUESTA_HUMANO","CONTEXTO_SESION","InterruptHITL"]},
    "GRAFO_2": {"write": ["GI_FINAL","COMPONENTE_TECNICO","ADR","NFR","SESION_TECNICA","TANDA_PREGUNTAS","RESPUESTA_HUMANO","CONTEXTO_SESION","InterruptHITL"]},
    "GRAFO_3": {"write": ["PLAN_DESARROLLO","HISTORIA_USUARIO","ADR_DECISION","CONTEXTO_SESION","InterruptHITL"]},
    "GRAFO_4": {"write": ["PRD","ADR_DECISION","CONTEXTO_SESION","InterruptHITL"]},
  }
  ```
  - `validar_escritura(grafo: str, tipo_artefacto: str) -> None` — lanza HTTP 403 si no permitido
  - `validar_estado_feature(feature_id, tipo_artefacto, db) -> None` — opcional, verifica estado compatible
  - `registrar_auditoria(herramienta, grafo, feature_id, tipo, accion, db)` — INSERT en `auditoria_artefactos`
  - `asignar_version(feature_id, tipo_artefacto, db) -> int` — SELECT MAX(version)+1

#### 3.4 Herramienta Base: InterruptHITL

- [ ] **Tool `crear_interrupt_hitl`** (POST):
  ```
  Params: feature_id, grafo, tipo, payload_pregunta (JSON)
  Acción: INSERT interrupt_hitl { estado=ESPERANDO_RESPUESTA }
          emite SSE via emitter.py al canal feature_id (o eval_id)
  ACL: todos los grafos pueden escribir InterruptHITL (con tipos restringidos)
  ```

- [ ] **Tool `leer_interrupt_hitl`** (GET):
  ```
  Params: feature_id
  Acción: SELECT WHERE estado=RESPONDIDO ORDER BY creado_en DESC LIMIT 1
  Retorna: TOON con {interruptId, respuestaHumana, respondidoEn}
  ```

- [ ] **Tool `marcar_interrupt_procesado`** (PUT):
  ```
  Params: interrupt_id
  Acción: UPDATE interrupt_hitl SET estado=PROCESADO
  ```

#### 3.5 Herramienta Contexto

- [ ] **Tool `upsert_contexto_sesion`**:
  ```
  Params: feature_id, payload (JSON)
  Acción: UPSERT artefacto_memoria_agente { tipo=CONTEXTO_SESION, version++ }
  ACL: todos los grafos
  Retorna: TOON { artefactoId, version }
  ```

- [ ] **Tool `leer_contexto_sesion`**:
  ```
  Params: feature_id
  Acción: SELECT ORDER BY version DESC LIMIT 1
  Retorna: TOON del payload
  ```

#### 3.6 Emisión SSE desde MCP

- [ ] `GET /mcp/sse/interrupts` — endpoint SSE al que el Main API se suscribe
- [ ] Al crear un `InterruptHITL`: emitir evento `{ event: "interrupt", data: {interrupt_id, feature_id, tipo, payload} }` a este stream
- [ ] Implementar cola de eventos interna para evitar pérdidas si el Main API se desconecta momentáneamente

### Criterios de Aceptación — Etapa 3

- [ ] MCP Server arranca en puerto 8010 sin errores
- [ ] `GobiernoMCP` rechaza escritura con HTTP 403 si grafo intenta escribir tipo no permitido
- [ ] `crear_interrupt_hitl` persiste en BD y emite SSE en `/mcp/sse/interrupts`
- [ ] Las herramientas de lectura retornan strings en formato TOON (verificar con cliente de prueba)
- [ ] `auditoria_artefactos` registra cada operación de escritura
- [ ] `asignar_version` incrementa correctamente (verificar con 2 escrituras consecutivas del mismo tipo)

---

## Etapa 4 — Portal Angular (Frontend Base)

**Objetivo:** Skeleton del portal con routing, servicios base, S0 (Dashboard) y S1 (Borrador).

**Estimación:** 15–25 h  
**Responsable sugerido:** Frontend Dev  
**Prerequisito:** Etapa 2 completada (API accesible)

### Tareas

#### 4.1 Inicialización del proyecto

- [ ] `ng new portal-frontend --standalone --routing --style=css` en `/portal-frontend`
- [ ] Instalar Tailwind CSS v4: `npm install tailwindcss @tailwindcss/vite`
- [ ] Configurar `environment.ts`:
  ```typescript
  export const environment = {
    production: false,
    apiUrl: 'http://localhost:8000'
  };
  ```
- [ ] Configurar proxy Angular dev-server: `proxy.conf.json` redirige `/api/*` → `http://localhost:8000/*`

#### 4.2 Modelos TypeScript

- [ ] `src/app/models/proyecto.model.ts` — interface `Proyecto`, `ProyectoCreate`
- [ ] `src/app/models/feature.model.ts` — interface `Feature`, `FeatureCreate`, enum `EstadoFlujoFeature`
- [ ] `src/app/models/hitl.model.ts` — interface `InterruptHITL`, `HitlResponderRequest`

#### 4.3 Servicios Base

- [ ] `ProyectoService` (`src/app/services/proyecto.service.ts`):
  - `getProyectos(): Observable<Proyecto[]>` → `GET /proyectos`
  - `createProyecto(data): Observable<Proyecto>` → `POST /proyectos`

- [ ] `FeatureService` (`src/app/services/feature.service.ts`):
  - `getFeatures(proyectoId): Observable<Feature[]>` → `GET /proyectos/{pid}/features`
  - `getFeature(fid): Observable<Feature>` → `GET /features/{fid}`
  - `createFeature(pid, data): Observable<Feature>` → `POST /proyectos/{pid}/features`
  - `patchFeature(fid, data): Observable<Feature>` → `PATCH /features/{fid}`

- [ ] `HitlService` (`src/app/services/hitl.service.ts`):
  - `subscribeHitl(channelId: string): Observable<MessageEvent>` — abre `EventSource` a `/features/{fid}/hitl/stream`
  - `getInterruptActivo(fid): Observable<InterruptHITL | null>` → `GET /features/{fid}/hitl/activo`
  - `responder(fid, body): Observable<void>` → `POST /features/{fid}/hitl/responder`

#### 4.4 Componentes UI Base

- [ ] `LayoutComponent` (`src/app/layout/`):
  - Sidebar izquierdo con navegación (Dashboard, futuras secciones)
  - Main content area con `<router-outlet>`
  - Responsive: colapsa sidebar en móvil

- [ ] `BadgeEstadoComponent` (`src/app/shared/badge-estado/`):
  - Input: `estado: EstadoFlujoFeature`
  - Colores por estado:
    - `BORRADOR` → gris
    - `DIAGNOSTICANDO` → amarillo
    - `ELICITANDO` / `GI_BORRADOR` → azul
    - `DEFINIENDO_REQ_TECNICOS` / `GI_FINAL_PENDIENTE` → naranja
    - `REQ_TECNICOS_APROBADOS` / `GENERANDO_HU` / `HU_APROBADAS` → verde-claro
    - `LISTA_PARA_DESARROLLO` → verde-fuerte

- [ ] `SseStatusIndicatorComponent` (`src/app/shared/sse-status/`):
  - Indicador visual (dot animado) cuando hay conexión SSE activa
  - Props: `connected: boolean`

#### 4.5 Pantalla S0 — Dashboard

- [ ] Ruta: `/` → `DashboardComponent`
- [ ] Carga proyectos via `ProyectoService.getProyectos()`
- [ ] Por cada proyecto: muestra tarjetas de features con `BadgeEstadoComponent`
- [ ] Carga features via `FeatureService.getFeatures(pid)` para cada proyecto visible
- [ ] Botón "Nueva Feature" → navega a `/features/nueva`
- [ ] Estado vacío: mensaje cuando no hay proyectos ni features
- [ ] Skeleton loaders mientras carga

#### 4.6 Pantalla S1 — Borrador (Nueva Feature)

- [ ] Ruta: `/features/nueva` → `BorradorComponent`
- [ ] Formulario reactivo: `titulo_idea` (required, max 200), `descripcion_idea` (required, max 2000), selector de `proyecto_id`
- [ ] Al submit: `FeatureService.createFeature(pid, data)` → navega a `/features/:fid/diagnosticando` (placeholder hasta MVP-01)
- [ ] Validación inline de campos requeridos
- [ ] Botón "Cancelar" → vuelve a S0

### Criterios de Aceptación — Etapa 4

- [ ] Angular compila sin errores: `ng build`
- [ ] `http://localhost:4200` muestra S0 (Dashboard) con datos reales de la API
- [ ] `POST /proyectos/{pid}/features` desde S1 crea feature y muestra en S0
- [ ] `BadgeEstadoComponent` renderiza el color correcto para cada estado
- [ ] `EventSource` abre sin errores de CORS en el network tab del browser

---

## Checklist Global de MVP-00

| # | Verificación | Etapa |
|---|---|---|
| 1 | `docker-compose up --build` sin errores | 1 |
| 2 | PostgreSQL con todas las tablas del dominio | 1 |
| 3 | `TOONSerializer` round-trip sin pérdida de datos | 1 |
| 4 | `GET /docs` muestra Swagger con endpoints base | 2 |
| 5 | `POST /proyectos` + `POST /features` → `BORRADOR` | 2 |
| 6 | SSE `/hitl/stream` abre sin errores | 2 |
| 7 | `POST /internal/estado` con token válido → actualiza estado | 2 |
| 8 | `POST /internal/estado` sin token → HTTP 401 | 2 |
| 9 | MCP arranca en puerto 8010 | 3 |
| 10 | ACL rechaza escritura no permitida con HTTP 403 | 3 |
| 11 | InterruptHITL se persiste y emite SSE | 3 |
| 12 | Herramientas MCP retornan TOON | 3 |
| 13 | Angular compila, S0 y S1 funcionales | 4 |
| 14 | S1 crea feature → visible en S0 con badge `BORRADOR` | 4 |

---

## Dependencias entre Etapas

```
Etapa 1 (DB) ──────────────────┬──────────────────┐
                               │                  │
                          Etapa 2 (API)      Etapa 3 (MCP)
                               │
                          Etapa 4 (Angular)
```

Etapas 2 y 3 pueden ejecutarse en paralelo una vez terminada la Etapa 1.  
Etapa 4 puede iniciarse cuando Etapa 2 está funcional (al menos los endpoints CRUD base).
