# MVP-03: Grafo 2 — Definición Técnica

**Estado Entrada**: `GI_BORRADOR`
**Estado Salida**: `REQ_TECNICOS_APROBADOS`
**Estimación**: 60-75h
**Nivel Riesgo**: 🔴 ALTO
**Actor HITL**: LT

---

## Objetivos

Llevar el `GI_BORRADOR` al `GI_FINAL`, definiendo Componentes Técnicos, NFRs con valores numéricos y ADRs (con mínimo 2 alternativas + tradeoffs), usando hasta 9 workers en un microservicio independiente (Grafo 2). Todo artefacto creado por MCP queda disponible en el portal para que el LT complete el DSR checklist (6 ítems todos bloqueantes).

**Características técnicas de este MVP:**
- **SSE relay** (no WebSockets): el razonamiento en tiempo real de los workers llega al portal via `MCP → SSE → API Backend relay → /features/{fid}/hitl/stream`.
- **TOON**: las listas largas (GI_BORRADOR, ADRs existentes, contexto acumulado) se comprimen a TOON antes de enviarse al LLM para minimizar tokens.
- **Dos interrupts HITL**: `TANDA_PREGUNTAS` (loop técnico) y `GI_REVISION` (revisión final del GI).
- **Transición de estado automática**: `GI_FINAL_PENDIENTE` la señaliza el propio grafo via `POST /internal/features/{fid}/estado` con `X-Service-Token` — no la dispara el LT.

---

## Correcciones críticas respecto al borrador original

| Aspecto | Borrador original | Definición correcta |
|---|---|---|
| Transporte tiempo real | WebSockets | SSE relay (MCP → API → Portal) |
| Número de workers | 8 | 9 disponibles (Sub Arquitecto, Sub Funcional, **Sub LT**, Sub Datos, Sub Integraciones, Sub Performance, Sub DevOps, Sub Riesgos, Sub Deuda) |
| Workers siempre activos | Sub Arquitecto | Sub Arquitecto + Sub Funcional (ambos siempre) |
| Interrupts HITL | 1 genérico | 2 tipos distintos: `TANDA_PREGUNTAS` + `GI_REVISION` |
| Quién señaliza `GI_FINAL_PENDIENTE` | LT | El propio grafo via `POST /internal/` con `X-Service-Token` |
| Workers excluidos | No mencionado | Plan de activación ACTIVO/EXCLUIDO; criterios de excluidos = N/A en Sub Crítico |

---

## Flujo completo del Grafo 2

```
LT hace PATCH /features/{fid}/estado { DEFINIENDO_REQ_TECNICOS }
  → API lanza BackgroundTasks: lanzar_grafo_2(thread_id=featureId)
  │
  ▼
Orquestador lee GI_BORRADOR via MCP Tool GI
Evalúa alcance técnico → plan de activación (ACTIVO / EXCLUIDO por worker)
Persiste plan en MCP Tool Contexto (CONTEXTO_SESION)
  │
  ▼
[RONDA N]
  Despacha en paralelo solo los workers ACTIVOS con GI_BORRADOR + contexto acumulado
  Cada worker genera aportes técnicos exclusivos desde su perspectiva
  Orquestador consolida síntesis → persiste MCP Tool Contexto (UPSERT)
  │
  ▼
  Sub Crítico evalúa completitud TOTAL acumulada
  (solo criterios de workers ACTIVOS; criterios EXCLUIDOS → N/A)
  │
  ├── ítems abiertos
  │     Sub Crítico genera preguntas técnicas dirigidas
  │     MCP Tool Sesión POST TANDA_PREGUNTAS
  │     MCP Tool InterruptHITL POST TANDA_PREGUNTAS (estado ESPERANDO_RESPUESTA)
  │     MCP emite SSE → API relay → Portal S5
  │     ⏸ PAUSA — LT responde preguntas
  │     POST /features/{fid}/hitl/responder → API reanuda grafo
  │     ainvoke(Command(resume=respuestas), config={thread_id: featureId})
  │     └──► nueva RONDA
  │
  └── todo cerrado
        Consolidar GI Final (ComponentesTécnicos + ADRs + NFRs)
        MCP Tool GI POST GI_FINAL
        HTTP POST /internal/features/{fid}/estado { GI_FINAL_PENDIENTE }
          Header: X-Service-Token (no JWT de usuario)
        MCP Tool InterruptHITL POST GI_REVISION (estado ESPERANDO_RESPUESTA)
        MCP emite SSE → API relay → Portal S6
        ⏸ PAUSA — LT revisa GI Final
          │
          ├── LT solicita ajustes
          │     POST /features/{fid}/hitl/responder { conforme: false, ajustes }
          │     API reanuda grafo; workers de secciones ajustadas re-ejecutan
          │     → nueva ronda → nueva consolidación → nuevo GI_REVISION
          │
          └── LT conforme
                POST /features/{fid}/hitl/responder { conforme: true }
                Grafo termina
                LT completa DSR checklist en portal S6
                PATCH /features/{fid}/estado { REQ_TECNICOS_APROBADOS, dsr_checklist }
                API valida 6 ítems DSR (HTTP 422 si alguno false)
```

---

## Tareas Atómicas a Implementar

### 1. Base de Datos y Modelos (shared-core)

- [ ] **Modelo SQLAlchemy**: `ComponenteTecnico`
  ```python
  id: UUID, feature_id: UUID FK,
  nombre: str, tipo: Enum(SERVICIO, MODULO, LIBRERIA, CAPA, WORKER, JOB),
  responsabilidad: str, tecnologias: list[str] (JSONB),
  interfaces_expuestas: list[dict] (JSONB)
  ```
- [ ] **Modelo SQLAlchemy**: `NFR`
  ```python
  id: UUID, feature_id: UUID FK,
  metrica: str, valor: float, unidad: str,
  tipo: Enum(LATENCIA, DISPONIBILIDAD, THROUGHPUT, SEGURIDAD),
  contexto: str
  ```
- [ ] **Modelo SQLAlchemy**: `ADR`
  ```python
  id: UUID, feature_id: UUID, proyecto_id: UUID,
  titulo: str, contexto: str,
  alternativas: list[dict] (JSONB),  # nombre, descripcion, ventajas[], desventajas[], riesgos[]
  decision_elegida: str, justificacion: str, consecuencias: str,
  tipo_adr: Enum(FORMAL, DECISION_IMPLEMENTACION),
  alcance: Enum(GLOBAL, PROYECTO, FEATURE),
  capa: str, grafo_origen: str, subagente: str,
  estado: Enum(PROPUESTO, APROBADO, RECHAZADO, DEPRECADO, VIGENTE)
  ```
- [ ] **Modelo SQLAlchemy**: `SesionTecnica`
  ```python
  id: UUID, feature_id: UUID FK,
  tipo: Literal["DEFINICION_TECNICA"],
  estado_sesion: Enum(ACTIVA, CERRADA),
  created_at: datetime
  ```
- [ ] Generar y aplicar migraciones Alembic correspondientes.

### 2. Main API (FastAPI Gateway)

**Endpoints de dominio:**
- [ ] `GET /features/{fid}/gi` — GI actual (borrador o final). Response incluye `nfrs[]`, `adrs[]`, `componentesTecnicos[]`.
- [ ] `GET/POST/PUT/DELETE /features/{fid}/componentes/{cid}` — CRUD ComponenteTecnico.
- [ ] `GET/POST/PUT/DELETE /features/{fid}/nfrs/{nid}` — CRUD NFR.
- [ ] `GET/POST/PUT/DELETE /features/{fid}/adrs/{aid}` — CRUD ADR.
- [ ] `GET /features/{fid}/dsr` — Valida los 6 ítems DSR y retorna estado de cada uno.

**Endpoints de estado y HITL:**
- [ ] `PATCH /features/{fid}/estado` — Acepta `DEFINIENDO_REQ_TECNICOS` (lanza grafo), `REQ_TECNICOS_APROBADOS` (requiere `dsr_checklist`).
- [ ] `POST /internal/features/{fid}/estado` — Solo acepta `X-Service-Token`. Acepta `GI_FINAL_PENDIENTE` (señalizado por el grafo). Rechaza JWT de usuario con 403.
- [ ] `GET /features/{fid}/hitl/stream` — SSE relay de interrupts `TANDA_PREGUNTAS` y `GI_REVISION`.
- [ ] `POST /features/{fid}/hitl/responder` — Entrega respuesta del LT. API persiste via MCP y reanuda el grafo: `add_task(reanudar_grafo_2)` → `ainvoke(Command(resume=...), config={thread_id: featureId})`.

**Validación DSR (HTTP 422):**
```
PATCH /features/{fid}/estado { "estado": "REQ_TECNICOS_APROBADOS", "dsr_checklist": {
  "gi_final_con_nfrs_numericos": bool,
  "adrs_con_tradeoffs": bool,
  "componentes_con_responsabilidades": bool,
  "sin_tbds_sin_responsable": bool,
  "sesion_elicitacion_cerrada": bool,  ← API verifica en BD
  "sub_critico_grafo2_aprobo": bool    ← API verifica en checkpointer
}}
→ HTTP 422 { "detail": "DSR checklist incompleto", "item_fallido": "nombre_item" }
```

### 3. MCP Server — Herramientas (Grafo 2)

> Todas las lecturas extensas usan formato **TOON** para compresión de tokens.

| Herramienta | Tipo | Descripción |
|---|---|---|
| `Tool GI { tipoArtefacto: GI_BORRADOR }` | Lectura | Lee GI Borrador completo en TOON |
| `Tool GI { tipoArtefacto: GI_FINAL }` (POST) | Escritura | Persiste GI Final consolidado (incluye `nfrs[]`, `adrs[]`, `componentesTecnicos[]`, `itemsAbiertos: []`) |
| `Tool Contexto UPSERT CONTEXTO_SESION` | Escritura | Persiste plan de activación y síntesis de cada ronda |
| `Tool Sesión POST SESION_TECNICA` | Escritura | Registra apertura de sesión técnica |
| `Tool Sesión POST TANDA_PREGUNTAS` | Escritura | Escribe tanda de preguntas técnicas del Sub Crítico |
| `Tool Sesión POST RESPUESTA_HUMANO` | Escritura | Escribe respuestas técnicas del LT |
| `Tool InterruptHITL POST TANDA_PREGUNTAS` | Escritura | Estado `ESPERANDO_RESPUESTA`; emite SSE al portal |
| `Tool InterruptHITL POST GI_REVISION` | Escritura | Estado `ESPERANDO_RESPUESTA`; emite SSE con GI Final completo |
| `Tool InterruptHITL PUT RESPONDIDO/PROCESADO` | Escritura | Ciclo de vida del interrupt |

**ACL — tipos permitidos para Grafo 2:**

| Tipo de artefacto | Permiso |
|---|---|
| `GI_FINAL`, `COMPONENTE_TECNICO`, `ADR`, `NFR` | ✓ escritura |
| `SESION_TECNICA`, `TANDA_PREGUNTAS`, `RESPUESTA_HUMANO` | ✓ escritura |
| `InterruptHITL` tipos `TANDA_PREGUNTAS`, `GI_REVISION` | ✓ escritura |
| `GI_BORRADOR`, `SE_DIAG`, `SE_COMP` | ✓ solo lectura |
| `PLAN_DESARROLLO`, `HISTORIA_USUARIO`, `PRD` | ✗ rechazado (403) |

### 4. Microservicio Independiente: Grafo 2 (LangGraph + uv)

- [ ] `uv init grafo-2` — microservicio independiente.
- [ ] FastAPI interno en **Puerto 8003** con endpoints:
  - `POST /lanzar` — recibe `featureId`; arranca el grafo.
  - `POST /reanudar` — recibe `thread_id` + `Command(resume=...)`; reanuda el grafo.
- [ ] **Checkpointer PostgreSQL**: `AsyncPostgresSaver` con `thread_id = featureId`.
- [ ] **Nodos LangGraph**:
  - `orquestador`: Lee GI_BORRADOR (TOON via MCP). Evalúa alcance técnico. Produce plan de activación ACTIVO/EXCLUIDO. Persiste en MCP. Despacha workers activos via Send API. Consolida síntesis de cada ronda. Invoca Sub Crítico. Gestiona ambos interrupts HITL.
  - `worker_arquitecto`: Siempre activo. Genera ADRs FORMALES (min 2 alternativas + tradeoffs), NFRs con valores numéricos, ComponentesTécnicos. Llama herramientas MCP de escritura.
  - `worker_funcional`: Siempre activo. Verifica que ninguna decisión técnica contradice reglas de negocio del GI_BORRADOR.
  - `worker_lt`: Activado según condición. Aplica patrones/estándares del equipo ya establecidos; descarta explícitamente si no hay contexto previo.
  - `worker_datos`, `worker_integraciones`, `worker_performance`, `worker_devops`, `worker_riesgos`, `worker_deuda`: Condicionales. Escriben ADRs `DECISION_IMPLEMENTACION`.
  - `sub_critico`: Evalúa 13 criterios de completitud (solo los de workers ACTIVOS; excluidos = N/A). Genera preguntas técnicas dirigidas. Propone cierre cuando todo está cerrado.
  - Nodo de pausa `TANDA_PREGUNTAS`: `interrupt()` de LangGraph; reanuda via `Command(resume=respuestas)`.
  - Nodo de pausa `GI_REVISION`: consolida GI Final, señaliza `GI_FINAL_PENDIENTE` via `/internal/`, escribe InterruptHITL en MCP; `interrupt()`.

**Invariantes del GI Final (validados antes de consolidar):**
- `itemsAbiertos` debe estar vacío.
- Todos los NFRs deben tener `valor` numérico (no strings como "alto", "rápido").
- Cada ADR FORMAL tiene mínimo 2 entradas en `alternativas[]` con `ventajas[]`, `desventajas[]`, `riesgos[]`.

**Criterios de completitud del Sub Crítico (13 ítems):**

| # | Criterio | Propietario | Si excluido |
|---|---|---|---|
| 1 | Componentes técnicos con responsabilidades explícitas | Sub Arquitecto | — (siempre) |
| 2 | Al menos 1 ADR FORMAL por decisión significativa, min 2 alternativas + tradeoffs | Sub Arquitecto | — (siempre) |
| 3 | NFRs con valores numéricos para LATENCIA, DISPONIBILIDAD, THROUGHPUT, SEGURIDAD | Sub Arquitecto | — (siempre) |
| 4 | Ninguna regla de negocio contradecida o sin cobertura técnica | Sub Funcional | — (siempre) |
| 5 | Esquema de BD: tablas, columnas, relaciones, índices, estrategia de migración | Sub Datos | N/A |
| 6 | Contratos de API/integración con schemas request/response | Sub Integraciones | N/A |
| 7 | Cuellos de botella + estrategia de caché definida | Sub Performance | N/A |
| 8 | Impacto en infra, variables de entorno, estrategia de despliegue | Sub DevOps | N/A |
| 9 | Implicaciones de seguridad, modos de fallo, requisitos de observabilidad | Sub Riesgos | N/A |
| 10 | Ítems de deuda técnica con owner y plazo (o cero deuda declarado) | Sub Deuda | N/A |
| 11 | Patrones del equipo aplicados; restricciones organizacionales documentadas o descartadas | Sub LT | N/A |
| 12 | Sin TBDs sin responsable y sin plazo | — | — |
| 13 | Sin preguntas del LT de rondas anteriores sin respuesta | — | — |

### 5. Frontend Angular — Pantallas S5, S6, S7

**Servicios:**
- [ ] `TecnicoService` — CRUD de ComponenteTecnico, NFR, ADR y lectura de GI Final.
- [ ] `HitlService` — suscripción SSE a `/features/{fid}/hitl/stream`; `POST /hitl/responder`.
- [ ] `DsrService` — `GET /features/{fid}/dsr` y `PATCH /features/{fid}/estado`.

**Pantalla S5 — DEFINIENDO_REQ_TECNICOS (Frame `HIyB0`)**
- [ ] Panel central — chat técnico: tanda de preguntas activa agrupada por sub-agente propietario, historial de rondas, indicador de ronda actual.
- [ ] Panel derecho — GI en construcción: tabs para Componentes (`0KMZm`), ADRs (`ycr3N`), NFRs (`euJ0A`) con datos en tiempo real via polling o evento SSE `on_tool_end`.
- [ ] Indicador de sub-agentes: barra de estado con workers activos en la ronda actual.
- [ ] Al llegar el interrupt `TANDA_PREGUNTAS` via SSE: mostrar formulario de respuesta por pregunta. Botón "Responder" → `POST /hitl/responder`.

**Pantalla S6 — GI_FINAL_PENDIENTE (Frame `vT7t7`)**
- [ ] Al llegar el interrupt `GI_REVISION` via SSE: navegar automáticamente a S6.
- [ ] GI Final completo en modo revisión: ComponentesTécnicos, ADRs con tradeoffs visibles (alternativas expandibles), NFRs con valores numéricos y unidades.
- [ ] **DSR Checklist**: 6 ítems desde `GET /features/{fid}/dsr`. Todos bloqueantes. Indicador visual de ítems pendientes.
- [ ] Tablas CRUD editables para ComponenteTecnico, NFR, ADR via PUT correspondiente.
- [ ] Botón "Solicitar ajustes" → `POST /hitl/responder { conforme: false, ajustes }`.
- [ ] Botón "Aprobar GI Final" (activo solo si todos los ítems DSR en verde) → `POST /hitl/responder { conforme: true }`.
- [ ] Tab NFRs confirmados (Frame `OhdfV`). Tab DSR Modal con detalle de validación (Frame `bKHEs`).

**Pantalla S7 — REQ_TECNICOS_APROBADOS (Frame `fwZNY`)**
- [ ] Vista de solo lectura del GI Final aprobado con DSR en verde.
- [ ] Botón "Generar Historias de Usuario" — visible solo para PO — dispara `PATCH /features/{fid}/estado { GENERANDO_HU }` que lanza el Grafo 3.

---

## Operaciones API Backend

| Endpoint | Quién lo llama | Qué hace |
|---|---|---|
| `PATCH /features/{fid}/estado` → `DEFINIENDO_REQ_TECNICOS` | Portal (LT) | Crea `SesionTecnica` en BD; lanza Grafo 2 via BackgroundTasks |
| `GET /features/{fid}/hitl/stream` | Portal (SSE) | Relay de SSE para interrupts del Grafo 2 |
| `POST /features/{fid}/hitl/responder` | Portal (LT) | Persiste respuesta del LT via MCP; `add_task(reanudar_grafo_2)` |
| `POST /internal/features/{fid}/estado` | Grafo 2 (X-Service-Token) | Transición a `GI_FINAL_PENDIENTE`; rechaza JWT con 403 |
| `PATCH /features/{fid}/estado` → `REQ_TECNICOS_APROBADOS` | Portal (LT) | Valida DSR checklist (422 si algún ítem false); cierra SesionTecnica |
| `GET /features/{fid}/gi` | Portal | Sirve GI (borrador o final) con `nfrs[]`, `adrs[]`, `componentesTecnicos[]` |

---

## Operaciones SQL (vía API Backend — los agentes nunca acceden a SQL directamente)

| Operación SQL | Cuándo |
|---|---|
| `UPDATE feature SET estadoFlujo=DEFINIENDO_REQ_TECNICOS` | Al recibir `PATCH /estado` del portal (LT) |
| `INSERT sesion_tecnica(featureId, tipo=DEFINICION_TECNICA, estadoSesion=ACTIVA)` | Al lanzar Grafo 2 |
| `INSERT tandapreguntas(sesionId, ronda, preguntas, tipo=TECNICA)` | Via MCP Tool Sesión al generar cada tanda |
| `INSERT respuestahumano(tandaId, respuestas)` | Via MCP Tool Sesión al persistir respuestas del LT |
| `UPDATE feature SET estadoFlujo=GI_FINAL_PENDIENTE` | Al recibir `POST /internal/` del grafo con service token |
| `UPDATE feature SET estadoFlujo=REQ_TECNICOS_APROBADOS` | Al recibir `PATCH /estado` con `dsr_checklist` completo |
| `UPDATE sesion_tecnica SET estadoSesion=CERRADA` | En la misma transacción que `REQ_TECNICOS_APROBADOS` |

---

## Estructura del GI Final (contrato hacia Grafo 3)

```json
{
  "featureId": "string",
  "version": "FINAL",
  "descripcionFuncional": "string — revisada técnicamente del GI Borrador",
  "componentesTecnicos": [
    {
      "id": "string", "nombre": "string",
      "tipo": "SERVICIO | MODULO | LIBRERIA | CAPA | WORKER | JOB",
      "responsabilidad": "string — acción exclusiva de este componente",
      "tecnologias": ["string"],
      "interfacesExpuestas": [{ "nombre": "string", "tipo": "REST | EVENTO | COLA | RPC", "descripcion": "string" }]
    }
  ],
  "adrs": [
    {
      "id": "string", "titulo": "string", "contexto": "string",
      "alternativas": [
        { "nombre": "string", "descripcion": "string", "ventajas": [], "desventajas": [], "riesgos": [] }
      ],
      "decisionTomada": "string", "justificacion": "string", "consecuencias": "string"
    }
  ],
  "nfrs": [
    { "id": "string", "metrica": "string", "valor": 300, "unidad": "ms", "tipo": "LATENCIA", "contexto": "string" }
  ],
  "esquemaDatos": { "tablasNuevas": [], "tablasModificadas": [], "migraciones": [] },
  "contratosIntegracion": [],
  "estrategiaDespliegue": { "tipo": "ROLLING | BLUE_GREEN | CANARY | FEATURE_FLAG", "rollbackPlan": "string", "variablesEntorno": [], "cambiosInfra": [] },
  "observabilidad": { "logs": [], "metricas": [], "alertas": [], "slos": [] },
  "deudaTecnica": [{ "descripcion": "string", "urgencia": "CRITICA | ALTA | MEDIA | BAJA", "owner": "string", "plazo": "string" }],
  "itemsAbiertos": []  // ← DEBE ser [] al consolidar; si no → error del grafo
}
```

El Grafo 3 lee este GI Final via `Tool GI { tipoArtefacto: GI_FINAL }`. No repite definición técnica — trabaja sobre él para generar HUs con Gherkin.

---

## Checklist de Verificación

- [ ] Grafo 2 arranca en puerto 8003 sin errores. `uv run` funciona.
- [ ] `POST /features/{fid}/hitl/responder` + `add_task(reanudar_grafo_2)` + `ainvoke(Command(resume=...))` funcionan en ciclo completo.
- [ ] El MCP formatea GI_BORRADOR a TOON antes de enviarlo al LLM.
- [ ] Worker Sub Arquitecto crea ADR FORMAL con mínimo 2 alternativas y valores NFR numéricos en MCP.
- [ ] Plan de activación persiste en MCP — criterios de workers EXCLUIDOS aparecen como N/A en Sub Crítico.
- [ ] Reanudación selectiva: solo los workers con ítems abiertos vuelven a ejecutar en rondas sucesivas.
- [ ] `POST /internal/features/{fid}/estado { GI_FINAL_PENDIENTE }` con `X-Service-Token` actualiza el estado. Rechaza JWT con 403.
- [ ] SSE relay: portal S5 recibe el interrupt `TANDA_PREGUNTAS` y portal S6 recibe `GI_REVISION` a través de `/hitl/stream`.
- [ ] Portal S6 muestra GI Final con tabs de NFRs y DSR Checklist.
- [ ] LT puede editar un ADR/NFR en portal S6 via PUT endpoint de Main API.
- [ ] `PATCH REQ_TECNICOS_APROBADOS` con DSR incompleto retorna HTTP 422 con `item_fallido`.
- [ ] `PATCH REQ_TECNICOS_APROBADOS` con DSR completo avanza el estado y cierra la SesionTecnica.

---

## Evaluación de Viabilidad

**Veredicto: Viable**

- **Tool calling nativo de LangChain** para invocar el servidor MCP con parámetros tipados (NFRs, alternativas de ADRs).
- **Separación de responsabilidades DSR**: la validación de los 6 ítems bloqueantes está en la Main API (FastAPI), no en el LLM. LangGraph solo consolida datos via MCP y emite la señal de término; la API garantiza la integridad antes de transicionar el estado.
- **Send API de LangGraph** para despacho paralelo de workers ACTIVOS en cada ronda.
- **Plan de activación** persiste en MCP para trazabilidad auditada por el LT.
- **SSE relay** es el mismo mecanismo que Grafos 0 y 1 — reutiliza infraestructura ya construida en MVP-00.
