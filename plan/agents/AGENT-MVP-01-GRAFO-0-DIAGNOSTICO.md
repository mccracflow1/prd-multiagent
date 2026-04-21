# MVP-01: Grafo 0 — Diagnóstico y Comprensión

**Estado Entrada**: La idea llega como payload — no hay estado previo en BD
**Estado Salida**: `ELICITANDO` (si idea VIABLE) / Grafo termina sin escribir nada (si NO_VIABLE)
**Estimación**: 40-55h
**Actor HITL**: PO (Product Owner)
**Pantalla Portal**: S2 · DIAGNOSTICANDO (Frame `lfTAM`)

---

## Objetivos

Implementar el **Grafo 0** como microservicio independiente. Es el único grafo del sistema sin workers paralelos — solo actúa el Orquestador. Su responsabilidad clave es **decidir si la idea es viable** antes de crear cualquier registro en la base de datos.

- **Fase 0 — Viabilidad**: evalúa la idea (payload en memoria). Si NO viable, el grafo termina sin tocar la BD. Si viable, señaliza al API para crear el registro de la feature.
- **Fase 1 — Diagnóstico**: analiza la idea viable produciendo vacíos, supuestos, contradicciones y alcance.
- **Fase 2 — Comprensión**: elabora la comprensión completa en 5 dimensiones y señaliza la transición a `ELICITANDO`.

### Diferencia crítica respecto al archivo anterior

El archivo anterior asumía que la feature ya existía en BD al iniciar el grafo. **Incorrecto**: en la Fase 0, la feature aún no existe. El `thread_id` durante Fase 0 es `evalId` (UUID generado por la API al recibir la idea). Solo si el veredicto es `VIABLE` se crea el registro.

### MCP devuelve TOON

Toda respuesta de herramientas de lectura del MCP usa formato TOON (Token Optimized Object Notation). Las escrituras aceptan JSON del LLM.

### SSE — no WebSockets

El transporte en tiempo real es **SSE relay**: MCP emite SSE → API relay → Portal. No hay WebSockets directos entre grafos y frontend.

---

## Contexto en el flujo

```
PO envía idea en S1 (título + descripción)
→ Portal: POST /evaluacion/idea { tituloIdea, descripcionIdea, proyectoId }
→ API genera evalId (UUID), responde { evalId }
→ API add_task(lanzar_grafo_0, thread_id=evalId, payload)
    │
    ▼
[FASE 0] Orquestador evalúa viabilidad con 5 criterios
    │
    ├── NO_VIABLE → escribe SE_VIAB en MCP, emite InterruptHITL VIABILIDAD_REVISION
    │   PO reformula (con límite MAX_REFORMULACIONES) o abandona → Grafo termina, NADA en BD
    │
    └── VIABLE → escribe SE_VIAB en MCP
                 → POST /internal/features/crear { featurePayload } (X-Service-Token)
                 → API: INSERT feature + UPDATE estadoFlujo=DIAGNOSTICANDO
                 → featureId asignado → thread_id cambia a featureId
    │
    ▼
[FASE 1] Diagnóstico → SE_DIAG en MCP → InterruptHITL DIAGNOSTICO_REVISION
    PO confirma o corrige (bucle) → Fase termina cuando PO confirma
    │
    ▼
[FASE 2] Comprensión → SE_COMP en MCP → InterruptHITL COMPRENSION_REVISION
    PO aprueba → POST /internal/features/{fid}/estado { ELICITANDO } (X-Service-Token)
    → API: UPDATE feature + INSERT sesionelicitacion ACTIVA + add_task(lanzar_grafo_1)
```

---

## Datos de Operación

| Concepto | Valor |
|---|---|
| `thread_id` Fase 0 | `evalId` — UUID generado por API al recibir la idea; no existe featureId |
| `thread_id` Fases 1 y 2 | `featureId` — asignado tras INSERT en BD por POST /internal/features/crear |
| Workers paralelos | Ninguno — solo el Orquestador |
| Lanzamiento | `FastAPI BackgroundTasks → add_task(lanzar_grafo_0)` |
| Reanudación HITL | `LangGraph ainvoke(Command(resume=...))` con `config={thread_id}` |
| Persistencia de pausa | PostgreSQL checkpointer |
| Tipos de interrupt | `VIABILIDAD_REVISION`, `DIAGNOSTICO_REVISION`, `COMPRENSION_REVISION` |

---

## Tareas Atómicas a Implementar

### 1. Base de Datos — shared-core

No se añaden modelos nuevos: todos los modelos necesarios fueron creados en MVP-00 (`Feature`, `SesionElicitacion`, `ArtefactoMemoriaAgente`, `InterruptHITL`).

- [ ] Verificar que `ArtefactoMemoriaAgente.tipoArtefacto` incluye `SE_VIAB`, `SE_DIAG`, `SE_COMP`.
- [ ] Verificar que `InterruptHITL.tipo` incluye `VIABILIDAD_REVISION`, `DIAGNOSTICO_REVISION`, `COMPRENSION_REVISION`.

### 2. Main API (FastAPI)

#### Nuevos endpoints para Grafo 0

- [ ] **`POST /evaluacion/idea`** (PO)
  - Body: `{ tituloIdea, descripcionIdea, proyectoId }`
  - API genera `evalId` (UUID), responde `{ evalId }`
  - `add_task(lanzar_grafo_0, thread_id=evalId, payload=body)`
  - **No crea feature en BD** — la idea es solo un payload

- [ ] **`GET /evaluacion/{evalId}/hitl/stream`** (Portal — SSE)
  - Relay SSE para interrupt `VIABILIDAD_REVISION` durante Fase 0
  - Usa `evalId` como clave de suscripción en `SSEManager`

- [ ] **`POST /evaluacion/{evalId}/hitl/responder`** (Portal — PO)
  - Body: `{ interruptId, tipo: CORRECCION|ABANDONO|CONFIRMACION, respuesta? }`
  - Marca interrupt RESPONDIDO; reanuda grafo con `thread_id=evalId`

- [ ] **`POST /internal/features/crear`** (Grafo 0 — `X-Service-Token`)
  - Body: `{ featurePayload: { proyectoId, tituloIdea, descripcionIdea, ltResponsableId? } }`
  - Solo acepta `X-Service-Token` — rechaza JWT con HTTP 401
  - INSERT feature con `estadoFlujo=BORRADOR` + UPDATE `estadoFlujo=DIAGNOSTICANDO` (misma transacción)
  - Responde `{ featureId }`

- [ ] **`GET /features/{fid}/diagnostico`** (Portal)
  - SELECT `ArtefactoMemoriaAgente WHERE featureId=fid AND tipoArtefacto IN (SE_VIAB, SE_DIAG, SE_COMP) ORDER BY tipoArtefacto, version DESC LIMIT 1 cada tipo`
  - Sirve los tres artefactos del Grafo 0 al portal en S2

- [ ] **`PATCH /features/{fid}`** (usado por API ante señal de Grafo 0)
  - Actualiza `tituloIdea` y/o `descripcionIdea` si el PO corrige la idea original en Fase 1
  - Solo acepta campos editables: `tituloIdea`, `descripcionIdea`

#### Transición interna: DIAGNOSTICANDO → ELICITANDO

- [ ] En `POST /internal/features/{fid}/estado` con `estadoFlujo=ELICITANDO`:
  - `UPDATE feature SET estadoFlujo=ELICITANDO`
  - `INSERT sesionelicitacion(featureId, tipo=ELICITACION, estadoSesion=ACTIVA, rondaActual=1)`
  - `add_task(lanzar_grafo_1, thread_id=featureId)`

### 3. MCP Server

#### Tool Contexto (Grafo 0)

- [ ] **`UPSERT CONTEXTO_SESION`** — persiste payload inicial (tituloIdea, descripcionIdea, proyectoId) como contexto base al inicio del grafo. Usada por el Orquestador.

#### Tool Sesión (Grafo 0)

- [ ] **`POST SE_VIAB`** — escribe veredicto de viabilidad.
  ```json
  {
    "veredicto": "VIABLE | NO_VIABLE",
    "justificacion": "string",
    "criteriosFallidos": [{ "criterio": "string", "explicacion": "string" }],
    "sugerenciasMejora": "string (solo si NO_VIABLE)",
    "intentosReformulacion": "integer"
  }
  ```
  - ACL: solo Grafo 0 puede escribir `SE_VIAB`.

- [ ] **`POST SE_DIAG`** — escribe diagnóstico.
  ```json
  {
    "vaciosDetectados": [{ "area": "string", "descripcion": "string" }],
    "supuestosImplicitos": [{ "supuesto": "string", "riesgo": "string" }],
    "contradiccionesDetectadas": [{ "descripcion": "string", "elementos": "string" }],
    "correccionesPO": "string (nullable)"
  }
  ```

- [ ] **`POST SE_COMP`** — escribe comprensión.
  ```json
  {
    "queSeVaAConstruir": "string",
    "objetivoNegocio": "string",
    "valorEntregado": "string",
    "alcance": "string",
    "fueraDeAlcance": "string (nullable)",
    "correccionesPO": "string (nullable)"
  }
  ```

- [ ] **`GET SE_DIAG + SE_COMP`** — lectura del contexto para Grafo 1 al arrancar. Devuelve ambos en **TOON**.

#### Tool InterruptHITL (Grafo 0)

- [ ] **`POST VIABILIDAD_REVISION`** — emite SSE al portal con veredicto de viabilidad.
  - `payloadPregunta: { veredicto, justificacion, sugerenciasMejora? }`
  - Al emitir: `SSE event=interrupt` al canal `evaluacion/{evalId}/hitl/stream`

- [ ] **`POST DIAGNOSTICO_REVISION`** — emite SSE con diagnóstico.
  - `payloadPregunta: { contenido: SE_DIAG_TOON }`
  - Al emitir: `SSE event=interrupt` al canal `features/{fid}/hitl/stream`

- [ ] **`POST COMPRENSION_REVISION`** — emite SSE con comprensión.
  - `payloadPregunta: { contenido: SE_COMP_TOON }`

- [ ] **`GET InterruptHITL`** — lee respuesta del PO (`estado=RESPONDIDO`). Devuelve en TOON.
- [ ] **`PUT InterruptHITL PROCESADO`** — marca procesado tras incorporar la respuesta.

### 4. Microservicio Independiente: Grafo 0 (LangGraph + uv)

- [ ] Inicializar proyecto `uv init grafo-0`.
- [ ] Instalar: `uv add langgraph langchain-openai langchain psycopg2-binary httpx`.
- [ ] Configurar FastAPI interno (Puerto 8001) con endpoint `POST /grafo-0/invocar`.
- [ ] **Configurar PostgreSQL checkpointer** de LangGraph.

#### Nodos LangGraph

- [ ] **`inicializar_contexto`**: lee payload inicial (tituloIdea, descripcionIdea, proyectoId) de la invocación. Persiste en MCP via Tool Contexto (`UPSERT CONTEXTO_SESION`).

- [ ] **`fase_0_evaluar_viabilidad`**: evalúa los 5 criterios de viabilidad.

  **5 criterios (todos deben cumplirse para VIABLE):**
  1. **Comprensibilidad** — la idea puede leerse y analizarse; no es ambigua hasta el punto de ser ininterpretable.
  2. **Valor de negocio identificable** — existe un problema o necesidad de negocio que la idea pretende resolver.
  3. **Granularidad adecuada** — no es un épico demasiado amplio ni una tarea trivial; corresponde a una feature trabajable.
  4. **Sin bloqueadores evidentes** — no hay impedimentos legales, éticos o técnicos que hagan la idea imposible de ejecutar.
  5. **Contexto suficiente** — título + descripción no están vacíos ni son genéricos.

  - Escribe `SE_VIAB` en MCP.
  - Escribe `InterruptHITL VIABILIDAD_REVISION` en MCP (emite SSE al canal `evalId`).
  - `interrupt()` — pausa el grafo.

- [ ] **`procesar_respuesta_viabilidad`** (nodo tras reanudar): lee respuesta del PO.
  - `CORRECCION` + `intentos < MAX_REFORMULACIONES`: actualiza CONTEXTO con nueva descripción → vuelve a `fase_0_evaluar_viabilidad`.
  - `CORRECCION` + MAX alcanzado + sigue NO_VIABLE → `nodo_fin_sin_guardar`.
  - `ABANDONO` o `CONFIRMACION`: → `nodo_fin_sin_guardar`.
  - VIABLE: `POST /internal/features/crear { featurePayload }` con `X-Service-Token`. Recibe `featureId`. Actualiza `thread_id` del grafo a `featureId`. → `fase_1_diagnostico`.

- [ ] **`fase_1_diagnostico`**: analiza idea viable en 4 dimensiones (vacíos, supuestos, contradicciones, alcance ambiguo).
  - Lee ADRs `GLOBAL + PROYECTO` via `Tool ADR` (solo lectura — Grafo 0 no escribe ADRs).
  - Escribe `SE_DIAG` en MCP.
  - Escribe `InterruptHITL DIAGNOSTICO_REVISION` (emite SSE al canal `featureId`).
  - `interrupt()` — pausa.

- [ ] **`procesar_respuesta_diagnostico`**: lee respuesta del PO.
  - `CORRECCION`: incorpora correcciones al análisis. Si implica cambiar tituloIdea/descripcionIdea → `PATCH /features/{fid}` vía API. → vuelve a `fase_1_diagnostico`.
  - `CONFIRMACION`: → `fase_2_comprension`.

- [ ] **`fase_2_comprension`**: elabora comprensión en 5 dimensiones (qué se construye, objetivo de negocio, valor entregado, alcance, dependencias conocidas).
  - Escribe `SE_COMP` en MCP.
  - Escribe `InterruptHITL COMPRENSION_REVISION`.
  - `interrupt()` — pausa.

- [ ] **`procesar_respuesta_comprension`**: lee respuesta del PO.
  - `CORRECCION`: incorpora → vuelve a `fase_2_comprension`.
  - `APROBACION`: → `nodo_fin_elicitando`.

- [ ] **`nodo_fin_elicitando`**: llama `POST /internal/features/{fid}/estado { ELICITANDO }` con `X-Service-Token`. Grafo termina.
- [ ] **`nodo_fin_sin_guardar`**: registra el motivo en TOON (log interno); Grafo termina sin persistir nada en BD.

#### Parámetro configurable

- [ ] `MAX_REFORMULACIONES` — definido como variable de entorno del microservicio, por defecto 3.

### 5. Frontend Angular — Pantalla S2 (DIAGNOSTICANDO)

- [ ] **`EvaluacionService`** — métodos `enviarIdea(body)` que llama `POST /evaluacion/idea`; `responderEvaluacion(evalId, body)` → `POST /evaluacion/{evalId}/hitl/responder`.
- [ ] **`HitlService`** — extender para manejar `evalId` además de `featureId` en la suscripción SSE inicial.
- [ ] **`DiagnosticoService`** — `getDiagnostico(fid)` → `GET /features/{fid}/diagnostico`; `responderHitl(fid, body)` → `POST /features/{fid}/hitl/responder`.

#### Componentes S2

- [ ] **Pantalla S2 — `DiagnosticandoComponent`** (ruta `/features/:fid/diagnosticando`)
  - **Fase 0 (evalId):** muestra el veredicto de viabilidad recibido via SSE. Si NO_VIABLE: muestra sugerencias de mejora + formulario de reformulación. Si VIABLE: avanza automáticamente a Fases 1 y 2.
  - **Fase 1 (featureId):** muestra el `SE_DIAG` recibido. Textarea "Correcciones" + botón "Confirmar". `POST /features/{fid}/hitl/responder { tipo: CONFIRMACION | CORRECCION }`.
  - **Fase 2:** muestra el `SE_COMP` recibido. Textarea "Correcciones" + botón "Aprobar Comprensión". Al aprobar: API navega a S3.
  - **`SseIndicatorComponent`** — indica que el grafo está procesando (mientras no hay interrupt activo).
  - El componente suscribe al SSE correspondiente (`evalId` o `featureId` según fase actual) y actualiza la UI al recibir nuevos interrupts.

---

## Operaciones MCP — Tabla Completa

| Tool | Operación | Momento |
|---|---|---|
| Tool Contexto | `UPSERT CONTEXTO_SESION` | Al inicio — persiste idea como contexto base |
| Tool Sesión | `POST SE_VIAB` | Tras evaluar viabilidad en Fase 0 |
| Tool InterruptHITL | `POST VIABILIDAD_REVISION` | Al finalizar Fase 0 (emite SSE a evalId) |
| Tool InterruptHITL | `GET` + `PUT PROCESADO` | Al reanudar tras cada interrupt |
| Tool Sesión | `POST SE_DIAG` | Tras análisis en Fase 1 |
| Tool InterruptHITL | `POST DIAGNOSTICO_REVISION` | Al finalizar Fase 1 (emite SSE a featureId) |
| Tool Sesión | `POST SE_COMP` | Tras elaboración en Fase 2 |
| Tool InterruptHITL | `POST COMPRENSION_REVISION` | Al finalizar Fase 2 (emite SSE a featureId) |

**ACL Grafo 0:** puede escribir `SE_VIAB`, `SE_DIAG`, `SE_COMP`, `CONTEXTO_SESION`, `InterruptHITL`. NO puede escribir `ADR`, `GI_BORRADOR`, ni ningún otro tipo.

---

## Operaciones API — Tabla Completa

| Endpoint | Quién llama | Qué hace |
|---|---|---|
| `POST /evaluacion/idea` | Portal (PO) | Genera evalId, dispara Grafo 0 — NO crea feature en BD |
| `GET /evaluacion/{evalId}/hitl/stream` | Portal (SSE) | Relay SSE para interrupt de viabilidad (evalId) |
| `POST /evaluacion/{evalId}/hitl/responder` | Portal (PO) | Entrega respuesta del PO al veredicto; reanuda grafo con evalId |
| `POST /internal/features/crear` | Grafo 0 (service token) | Crea feature en BD solo si VIABLE; devuelve featureId |
| `GET /features/{fid}/hitl/stream` | Portal (SSE) | Relay SSE para interrupts de Fases 1 y 2 (featureId) |
| `POST /features/{fid}/hitl/responder` | Portal (PO) | Entrega respuesta para Fases 1 y 2; reanuda grafo con featureId |
| `PATCH /features/{fid}` | API (por señal del Grafo 0) | Actualiza tituloIdea/descripcionIdea si PO corrige en Fase 1 |
| `GET /features/{fid}/diagnostico` | Portal | Sirve SE_VIAB + SE_DIAG + SE_COMP en pantalla S2 |
| `POST /internal/features/{fid}/estado` | Grafo 0 (service token) | Transición ELICITANDO; API lanza Grafo 1 |

---

## Operaciones SQL — Tabla Completa

| Operación | Cuándo | Quién ejecuta |
|---|---|---|
| *(ninguna)* | Mientras evalúa viabilidad (Fase 0) | — |
| `INSERT feature(proyectoId, tituloIdea, descripcionIdea, estadoFlujo=BORRADOR)` | Solo si VIABLE — al recibir POST /internal/features/crear | API |
| `UPDATE feature SET estadoFlujo=DIAGNOSTICANDO` | En la misma transacción que el INSERT | API |
| `PATCH /features/{fid}` → UPDATE tituloIdea/descripcionIdea | Si PO corrige idea original en Fase 1 | API |
| `UPDATE feature SET estadoFlujo=ELICITANDO` | Al recibir POST /internal/features/{fid}/estado | API |
| `INSERT sesionelicitacion(featureId, tipo=ELICITACION, estadoSesion=ACTIVA, rondaActual=1)` | En la misma transacción que ELICITANDO | API |

---

## Salida — Contrato hacia Grafo 1

Al terminar (solo si VIABLE), quedan disponibles en MCP:

| Artefacto | Tipo | Contenido |
|---|---|---|
| Viabilidad | `SE_VIAB` | Veredicto VIABLE + justificación |
| Diagnóstico | `SE_DIAG` | Vacíos, supuestos, contradicciones, alcance |
| Comprensión | `SE_COMP` | Objetivo, valor, alcance, dependencias |

El Grafo 1 **lee `SE_DIAG` + `SE_COMP` directamente desde MCP** al arrancar. No repite diagnóstico ni comprensión.

---

## Checklist de Verificación

- [ ] Grafo 0 arranca en puerto 8001 con PostgreSQL checkpointer activo.
- [ ] `POST /evaluacion/idea` genera `evalId` y dispara el grafo sin crear feature en BD.
- [ ] Con idea NO_VIABLE: el grafo emite `VIABILIDAD_REVISION` vía SSE; el portal muestra el veredicto. Nada se guarda en BD.
- [ ] Con corrección hasta `MAX_REFORMULACIONES`: el grafo acepta reformulaciones y re-evalúa.
- [ ] Con idea VIABLE: la API crea feature en BD con `estadoFlujo=DIAGNOSTICANDO`; Grafo 0 recibe `featureId`.
- [ ] Fases 1 y 2 usan `featureId` como `thread_id` para el checkpointer.
- [ ] `SE_DIAG` y `SE_COMP` se persisten en MCP y son legibles via `GET /features/{fid}/diagnostico`.
- [ ] Al aprobar comprensión: `POST /internal/features/{fid}/estado { ELICITANDO }` actualiza BD y lanza Grafo 1.
- [ ] El portal en S2 muestra cada interrupt en tiempo real via SSE sin polling.
- [ ] MCP rechaza escritura de `ADR` o `GI_BORRADOR` con HTTP 403 para Grafo 0.
