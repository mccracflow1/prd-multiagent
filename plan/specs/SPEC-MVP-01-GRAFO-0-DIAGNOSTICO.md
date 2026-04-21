# SPEC-MVP-01: Grafo 0 — Diagnóstico y Comprensión
> **Gestor de Proyecto** — Especificación Detallada de Implementación

| Campo | Valor |
|---|---|
| **MVP** | MVP-01 |
| **Estado Entrada** | La idea llega como payload — feature aún no existe en BD |
| **Estado Salida** | `ELICITANDO` (si VIABLE) / grafo termina sin BD (si NO_VIABLE) |
| **Estimación Total** | 40–55 h |
| **Riesgo** | 🔴 MEDIO |
| **Actor HITL** | PO (Product Owner) |
| **Pantalla Portal** | S2 · DIAGNOSTICANDO (Frame `lfTAM`) |
| **Prerequisito** | MVP-00 completado y verificado |
| **Referencia** | `plan/agents/AGENT-MVP-01-GRAFO-0-DIAGNOSTICO.md` |

---

## Concepto Clave: thread_id dual

```
Fase 0 (viabilidad):  thread_id = evalId   (UUID generado por API — feature NO existe en BD)
Fases 1 y 2:          thread_id = featureId (UUID creado en BD tras veredicto VIABLE)
```

El Grafo 0 es el único en el sistema que cambia su `thread_id` durante la ejecución.

---

## Descomposición en Etapas

```
Etapa 1 → Etapa 2 → Etapa 3
API +MCP   LangGraph   Angular S2
(12-15h)  (18-25h)   (10-15h)
```

---

## Etapa 1 — API Endpoints + Herramientas MCP

**Objetivo:** Todos los contratos HTTP y herramientas MCP que Grafo 0 necesita.

**Estimación:** 12–15 h  
**Responsable sugerido:** Backend Dev #1  
**Prerequisito:** MVP-00 Etapas 1 y 2 (tablas + API base)

### Tareas

#### 1.1 Verificaciones en shared-core

- [ ] Confirmar que `ArtefactoMemoriaAgente.tipo_artefacto` incluye: `SE_VIAB`, `SE_DIAG`, `SE_COMP`
- [ ] Confirmar que `InterruptHITL.tipo` puede contener: `VIABILIDAD_REVISION`, `DIAGNOSTICO_REVISION`, `COMPRENSION_REVISION`
- [ ] Si faltan valores en los Enums, generar migración Alembic: `alembic revision --autogenerate -m "add_grafo0_enum_values"`

#### 1.2 Endpoints Main API para Grafo 0

- [ ] **`POST /evaluacion/idea`** (público, no requiere auth):
  ```
  Body: { titulo_idea: str, descripcion_idea: str, proyecto_id: UUID }
  Lógica:
    1. Generar eval_id = uuid4()
    2. add_task(lanzar_grafo_0, eval_id=eval_id, payload=body)
    3. Retornar { eval_id: str }
  NOTA: NO crea feature en BD — la idea es solo payload
  ```

- [ ] **`GET /evaluacion/{eval_id}/hitl/stream`** (SSE):
  ```
  Suscribe al canal eval_id en SSEManager
  Emite eventos de tipo VIABILIDAD_REVISION
  ```

- [ ] **`POST /evaluacion/{eval_id}/hitl/responder`**:
  ```
  Body: { interrupt_id: UUID, tipo: "CORRECCION"|"ABANDONO"|"CONFIRMACION", respuesta?: str }
  Lógica:
    1. UPDATE interrupt_hitl SET estado=RESPONDIDO, respuesta_humana=respuesta
    2. add_task(reanudar_grafo_0, thread_id=eval_id, interrupt_id=interrupt_id, respuesta=respuesta)
  ```

- [ ] **`POST /internal/features/crear`** (solo X-Service-Token):
  ```
  Body: { proyecto_id: UUID, titulo_idea: str, descripcion_idea: str, lt_responsable_id?: str }
  Lógica (en una transacción):
    1. INSERT feature { estado_flujo=BORRADOR }
    2. UPDATE feature SET estado_flujo=DIAGNOSTICANDO
    3. Retornar { feature_id: UUID }
  Seguridad: verify_service_token() — HTTP 401 si falla
  ```

- [ ] **`GET /features/{fid}/diagnostico`** (portal, sin auth por ahora):
  ```
  Lógica: SELECT artefacto_memoria_agente
    WHERE feature_id=fid
    AND tipo_artefacto IN ('SE_VIAB','SE_DIAG','SE_COMP')
    ORDER BY tipo_artefacto, version DESC
  Retorna: { se_viab: {...}, se_diag: {...}, se_comp: {...} }  (TOON deserializado)
  ```

- [ ] **Ampliar `POST /internal/features/{fid}/estado`** para `ELICITANDO`:
  ```
  Si estado = ELICITANDO:
    UPDATE feature SET estado_flujo=ELICITANDO
    INSERT sesion_elicitacion { feature_id, tipo=ELICITACION, estado_sesion=ACTIVA, ronda_actual=1 }
    add_task(lanzar_grafo_1, thread_id=feature_id)
  ```

- [ ] **Función `lanzar_grafo_0`** en `services/grafos.py`:
  ```python
  async def lanzar_grafo_0(eval_id: str, payload: dict):
      # HTTP POST al microservicio grafo-0 en http://grafo-0:8001/grafo-0/invocar
      async with httpx.AsyncClient() as client:
          await client.post("http://grafo-0:8001/grafo-0/invocar",
                            json={"eval_id": eval_id, "payload": payload})
  ```

- [ ] **Función `reanudar_grafo_0`** en `services/grafos.py`:
  ```python
  async def reanudar_grafo_0(thread_id: str, interrupt_id: str, respuesta: str):
      # HTTP POST al microservicio grafo-0
      await client.post("http://grafo-0:8001/grafo-0/reanudar",
                        json={"thread_id": thread_id, "interrupt_id": interrupt_id, "respuesta": respuesta})
  ```

#### 1.3 Herramientas MCP para Grafo 0

- [ ] **Tool `upsert_contexto_sesion`** — ya implementado en MVP-00 Etapa 3, verificar funcionamiento

- [ ] **Tool `crear_se_viab`** en `tools/sesion.py`:
  ```
  ACL: solo GRAFO_0
  Params: feature_id (nullable — puede ser eval_id en Fase 0), veredicto, justificacion,
          criterios_fallidos?, sugerencias_mejora?, intentos_reformulacion
  Schema SE_VIAB:
    { veredicto: "VIABLE|NO_VIABLE", justificacion: str,
      criteriosFallidos: [{criterio, explicacion}],
      sugerenciasMejora: str | null, intentosReformulacion: int }
  Acción: INSERT artefacto_memoria_agente { tipo=SE_VIAB, version=N+1 }
  ```

- [ ] **Tool `crear_se_diag`** en `tools/sesion.py`:
  ```
  ACL: solo GRAFO_0
  Schema SE_DIAG:
    { vaciosDetectados: [{area, descripcion}],
      supuestosImplicitos: [{supuesto, riesgo}],
      contradiccionesDetectadas: [{descripcion, elementos}],
      correccionesPO: str | null }
  ```

- [ ] **Tool `crear_se_comp`** en `tools/sesion.py`:
  ```
  ACL: solo GRAFO_0
  Schema SE_COMP:
    { queSeVaAConstruir: str, objetivoNegocio: str, valorEntregado: str,
      alcance: str, fueraDeAlcance: str | null, correccionesPO: str | null }
  ```

- [ ] **Tool `leer_diagnostico`** en `tools/sesion.py`:
  ```
  Params: feature_id
  Retorna: TOON con SE_DIAG + SE_COMP más recientes
  ```

- [ ] **Tool `crear_interrupt_viabilidad`** en `tools/interrupt_hitl.py`:
  ```
  Params: eval_id (canal SSE), veredicto, justificacion, sugerencias?
  Acción: INSERT interrupt_hitl { feature_id=null, tipo=VIABILIDAD_REVISION }
          Emite SSE al canal eval_id
  ```

- [ ] **Tool `crear_interrupt_diagnostico`** en `tools/interrupt_hitl.py`:
  ```
  Params: feature_id, contenido_se_diag_toon
  Acción: INSERT interrupt_hitl { tipo=DIAGNOSTICO_REVISION }
          Emite SSE al canal feature_id
  ```

- [ ] **Tool `crear_interrupt_comprension`** en `tools/interrupt_hitl.py`:
  ```
  Params: feature_id, contenido_se_comp_toon
  Acción: INSERT + emite SSE al canal feature_id
  ```

### Criterios de Aceptación — Etapa 1

- [ ] `POST /evaluacion/idea` devuelve `{ eval_id }` sin tocar la tabla `features`
- [ ] `GET /evaluacion/{eval_id}/hitl/stream` abre SSE correctamente
- [ ] `POST /internal/features/crear` con service token → INSERT feature con estado `DIAGNOSTICANDO`
- [ ] `GET /features/{fid}/diagnostico` retorna los 3 artefactos cuando existen en BD
- [ ] Tools MCP `crear_se_viab`, `crear_se_diag`, `crear_se_comp` persisten en BD y retornan TOON
- [ ] ACL rechaza escritura de SE_VIAB desde GRAFO_1 con HTTP 403

---

## Etapa 2 — Microservicio Grafo 0 (LangGraph)

**Objetivo:** Implementar el grafo completo con los 3 nodos de pausa HITL.

**Estimación:** 18–25 h  
**Responsable sugerido:** Backend Dev #2  
**Prerequisito:** Etapa 1 completada

### Tareas

#### 2.1 Inicialización del microservicio

- [ ] `uv init grafo-0` en `/grafo-0`
- [ ] Instalar: `uv add langgraph langchain-openai langchain psycopg2-binary httpx fastapi uvicorn`
- [ ] Variable de entorno: `MAX_REFORMULACIONES=3`
- [ ] Estructura:
  ```
  grafo-0/
  ├── app/
  │   ├── main.py           ← FastAPI: POST /grafo-0/invocar, POST /grafo-0/reanudar
  │   ├── graph.py          ← definición del StateGraph
  │   ├── state.py          ← Grafo0State TypedDict
  │   ├── nodes/
  │   │   ├── inicializar.py
  │   │   ├── fase_0.py     ← evaluar_viabilidad + procesar_respuesta_viabilidad
  │   │   ├── fase_1.py     ← diagnostico + procesar_respuesta_diagnostico
  │   │   └── fase_2.py     ← comprension + procesar_respuesta_comprension
  │   └── mcp_client.py     ← cliente de herramientas MCP
  └── pyproject.toml
  ```

#### 2.2 Definición del Estado

- [ ] `state.py` — `Grafo0State(TypedDict)`:
  ```python
  class Grafo0State(TypedDict):
      eval_id: str
      feature_id: Optional[str]         # None hasta que la API crea la feature
      titulo_idea: str
      descripcion_idea: str
      proyecto_id: str
      veredicto: Optional[str]           # VIABLE | NO_VIABLE
      intentos_reformulacion: int
      fase_actual: str                   # VIABILIDAD | DIAGNOSTICO | COMPRENSION
      interrupt_id: Optional[str]        # ID del interrupt activo
      respuesta_po: Optional[str]        # respuesta más reciente del PO
      tipo_respuesta: Optional[str]      # CORRECCION | ABANDONO | CONFIRMACION | APROBACION
  ```

#### 2.3 Configuración del Checkpointer PostgreSQL

- [ ] Configurar `AsyncPostgresSaver` de LangGraph:
  ```python
  from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
  checkpointer = AsyncPostgresSaver.from_conn_string(DATABASE_URL)
  await checkpointer.setup()
  ```
- [ ] Al lanzar el grafo: `config = {"configurable": {"thread_id": eval_id}}`
- [ ] Al pasar a Fases 1/2: actualizar `thread_id = feature_id` en la config

#### 2.4 Nodo: `inicializar_contexto`

- [ ] Lee payload de la invocación (`titulo_idea`, `descripcion_idea`, `proyecto_id`)
- [ ] Llama `upsert_contexto_sesion` en MCP con el payload inicial
- [ ] Actualiza el estado con `eval_id`, `titulo_idea`, `descripcion_idea`
- [ ] Transición → `fase_0_evaluar_viabilidad`

#### 2.5 Nodo: `fase_0_evaluar_viabilidad`

Los **5 criterios de viabilidad** que el LLM debe evaluar:
1. **Comprensibilidad** — idea legible y analizable
2. **Valor de negocio** — problema o necesidad real
3. **Granularidad adecuada** — ni épico ni tarea trivial
4. **Sin bloqueadores evidentes** — no hay impedimentos legales, éticos, técnicos
5. **Contexto suficiente** — título + descripción no vacíos ni genéricos

- [ ] Construir prompt con los 5 criterios + `titulo_idea` + `descripcion_idea`
- [ ] LLM genera veredicto estructurado: `{ veredicto, justificacion, criterios_fallidos[], sugerencias_mejora? }`
- [ ] Llamar tool `crear_se_viab` con resultado
- [ ] Llamar tool `crear_interrupt_viabilidad` (emite SSE al canal `eval_id`)
- [ ] `interrupt()` — pausa el grafo
- [ ] Retornar estado actualizado con `veredicto`, `interrupt_id`

#### 2.6 Nodo: `procesar_respuesta_viabilidad`

- [ ] Llamar `leer_interrupt_hitl` en MCP → obtener `respuesta_humana`, `tipo`
- [ ] Llamar `marcar_interrupt_procesado`
- [ ] **Si `tipo = CORRECCION` y `intentos < MAX_REFORMULACIONES` y `veredicto = NO_VIABLE`**:
  - Actualizar `titulo_idea` / `descripcion_idea` con la corrección del PO
  - Llamar `upsert_contexto_sesion` con nueva idea
  - `intentos++` → transición → `fase_0_evaluar_viabilidad`
- [ ] **Si `tipo = CORRECCION` y `intentos >= MAX_REFORMULACIONES` y sigue `NO_VIABLE`**:
  - → `fin_sin_guardar`
- [ ] **Si `tipo = ABANDONO`**:
  - → `fin_sin_guardar`
- [ ] **Si `veredicto = VIABLE`** (PO confirma con `tipo = CONFIRMACION` o la idea ya era viable):
  - POST `http://main-api:8000/internal/features/crear` con `X-Service-Token`
  - Obtener `feature_id`
  - Actualizar estado: `feature_id = feature_id`
  - Actualizar `thread_id` del checkpointer a `feature_id`
  - → `fase_1_diagnostico`

#### 2.7 Nodo: `fase_1_diagnostico`

- [ ] Leer ADRs `GLOBAL + PROYECTO` via MCP Tool ADR (solo lectura — ACL lo permite):
  ```
  Tool leer_adrs(alcance=["GLOBAL","PROYECTO"], estado=["APROBADO","VIGENTE"])
  ```
- [ ] Construir prompt con `SE_DIAG` template: analizar en 4 dimensiones (vacíos, supuestos, contradicciones, alcance ambiguo)
- [ ] LLM genera análisis de diagnóstico
- [ ] Llamar `crear_se_diag` en MCP
- [ ] Llamar `crear_interrupt_diagnostico` (emite SSE al canal `feature_id`)
- [ ] `interrupt()` — pausa

#### 2.8 Nodo: `procesar_respuesta_diagnostico`

- [ ] Leer respuesta del PO via `leer_interrupt_hitl`
- [ ] Marcar `interrupt_procesado`
- [ ] **Si `tipo = CORRECCION`**:
  - Si implica cambiar `titulo_idea`/`descripcion_idea`: HTTP PATCH `/features/{feature_id}` al Main API
  - Incorporar correcciones al estado
  - → `fase_1_diagnostico` (re-análisis con correcciones)
- [ ] **Si `tipo = CONFIRMACION`**:
  - → `fase_2_comprension`

#### 2.9 Nodo: `fase_2_comprension`

- [ ] Construir prompt con `SE_COMP` template: 5 dimensiones (qué construir, objetivo negocio, valor, alcance, dependencias)
- [ ] LLM genera comprensión completa
- [ ] Llamar `crear_se_comp` en MCP
- [ ] Llamar `crear_interrupt_comprension`
- [ ] `interrupt()` — pausa

#### 2.10 Nodo: `procesar_respuesta_comprension`

- [ ] Leer respuesta, marcar procesado
- [ ] **Si `tipo = CORRECCION`**: → `fase_2_comprension`
- [ ] **Si `tipo = APROBACION`**: → `fin_elicitando`

#### 2.11 Nodo: `fin_elicitando`

- [ ] POST `http://main-api:8000/internal/features/{feature_id}/estado` con `{ estado_flujo: "ELICITANDO" }` y `X-Service-Token`
- [ ] Log: "Grafo 0 completado — VIABLE, feature {feature_id} en estado ELICITANDO"
- [ ] Grafo termina (retorna END)

#### 2.12 Nodo: `fin_sin_guardar`

- [ ] Llamar `upsert_contexto_sesion` con motivo de término (solo log interno TOON)
- [ ] Log: "Grafo 0 terminado sin feature — motivo: {motivo}"
- [ ] Grafo termina sin tocar BD de aplicación

#### 2.13 Armar el StateGraph

- [ ] Definir grafo en `graph.py`:
  ```python
  workflow = StateGraph(Grafo0State)
  workflow.add_node("inicializar_contexto", inicializar_contexto)
  workflow.add_node("fase_0_evaluar_viabilidad", fase_0_evaluar_viabilidad)
  workflow.add_node("procesar_respuesta_viabilidad", procesar_respuesta_viabilidad)
  workflow.add_node("fase_1_diagnostico", fase_1_diagnostico)
  # ... etc.
  workflow.set_entry_point("inicializar_contexto")
  # Edges condicionales según veredicto y tipo_respuesta
  ```
- [ ] Edges condicionales usando `add_conditional_edges`
- [ ] Compilar con checkpointer: `app = workflow.compile(checkpointer=checkpointer)`

#### 2.14 FastAPI del microservicio

- [ ] `POST /grafo-0/invocar`:
  ```python
  async def invocar(body: InvocarRequest):
      config = {"configurable": {"thread_id": body.eval_id}}
      await graph_app.ainvoke({"eval_id": body.eval_id, ...}, config=config)
  ```
- [ ] `POST /grafo-0/reanudar`:
  ```python
  async def reanudar(body: ReanudarRequest):
      config = {"configurable": {"thread_id": body.thread_id}}
      await graph_app.ainvoke(Command(resume=body.respuesta), config=config)
  ```

### Criterios de Aceptación — Etapa 2

- [ ] Grafo 0 arranca en puerto 8001 con checkpointer PostgreSQL activo
- [ ] Con idea NO_VIABLE: grafo emite `VIABILIDAD_REVISION` via SSE; nada en tabla `features`
- [ ] Con corrección hasta `MAX_REFORMULACIONES`: grafo re-evalúa y acepta reformulaciones
- [ ] Con idea VIABLE: `POST /internal/features/crear` crea feature con `DIAGNOSTICANDO`; grafo recibe `feature_id`
- [ ] Fases 1 y 2 usan `feature_id` como `thread_id` para el checkpointer
- [ ] `SE_DIAG` y `SE_COMP` legibles via `GET /features/{fid}/diagnostico`
- [ ] Al aprobar comprensión: `POST /internal/estado { ELICITANDO }` actualiza BD y la API lanza Grafo 1

---

## Etapa 3 — Frontend Angular S2 (DIAGNOSTICANDO)

**Objetivo:** Pantalla S2 que muestra las 3 fases del Grafo 0 al PO.

**Estimación:** 10–15 h  
**Responsable sugerido:** Frontend Dev  
**Prerequisito:** Etapa 1 completada (endpoints accesibles)

### Tareas

#### 3.1 Servicios Angular para Grafo 0

- [ ] **`EvaluacionService`** (`src/app/services/evaluacion.service.ts`):
  ```typescript
  enviarIdea(body: IdeaBody): Observable<{ eval_id: string }>
    → POST /evaluacion/idea
  responderEvaluacion(evalId: string, body: HitlBody): Observable<void>
    → POST /evaluacion/{evalId}/hitl/responder
  subscribeEvaluacion(evalId: string): Observable<MessageEvent>
    → EventSource /evaluacion/{evalId}/hitl/stream
  ```

- [ ] **`DiagnosticoService`** (`src/app/services/diagnostico.service.ts`):
  ```typescript
  getDiagnostico(fid: string): Observable<DiagnosticoData>
    → GET /features/{fid}/diagnostico
  responderHitl(fid: string, body: HitlBody): Observable<void>
    → POST /features/{fid}/hitl/responder
  ```

- [ ] **Ampliar `HitlService`**: soportar canal `evalId` además de `featureId`

#### 3.2 Modelos TypeScript para S2

- [ ] `interface SeViab` — `{ veredicto, justificacion, criteriosFallidos, sugerenciasMejora? }`
- [ ] `interface SeDiag` — `{ vaciosDetectados, supuestosImplicitos, contradiccionesDetectadas, correccionesPO? }`
- [ ] `interface SeComp` — `{ queSeVaAConstruir, objetivoNegocio, valorEntregado, alcance, fueraDeAlcance? }`

#### 3.3 Componente DiagnosticandoComponent

- [ ] Ruta: `/features/:fid/diagnosticando` (y antes: `/evaluacion/:evalId/diagnosticando`)
- [ ] El componente detecta en qué fase está (usando el estado de la feature o un query param)

**Sub-vista Fase 0 (Viabilidad)**:
- [ ] Al iniciar: abrir SSE en `evalId` via `EvaluacionService.subscribeEvaluacion(evalId)`
- [ ] `SseStatusIndicatorComponent` parpadeando "El agente está evaluando tu idea..."
- [ ] Al recibir evento SSE de tipo `VIABILIDAD_REVISION`:
  - Si `veredicto = VIABLE`: mostrar mensaje de éxito + navegar automáticamente a Fase 1 tras 2s
  - Si `veredicto = NO_VIABLE`:
    - Mostrar cuadro con `justificacion` y `sugerenciasMejora`
    - Mostrar criterios fallidos como lista
    - Mostrar formulario de reformulación: textarea para nueva descripción
    - Botón "Reformular": llama `responderEvaluacion(evalId, { tipo: CORRECCION, respuesta })`
    - Botón "Abandonar": llama `responderEvaluacion(evalId, { tipo: ABANDONO })`
    - Contador de intentos: `N de MAX_REFORMULACIONES`

**Sub-vista Fase 1 (Diagnóstico)**:
- [ ] Al iniciar: suscribirse a SSE de `featureId`; llamar `getDiagnostico(fid)` para cargar estado previo
- [ ] `SseStatusIndicatorComponent` — "El agente está analizando la idea..."
- [ ] Al recibir `DIAGNOSTICO_REVISION`:
  - Mostrar secciones: Vacíos Detectados, Supuestos Implícitos, Contradicciones
  - Textarea "¿Correcciones al diagnóstico?" (opcional)
  - Botón "Confirmar Diagnóstico": `POST /hitl/responder { tipo: CONFIRMACION }`
  - Botón "Corregir": `POST /hitl/responder { tipo: CORRECCION, respuesta: <texto> }`

**Sub-vista Fase 2 (Comprensión)**:
- [ ] Al recibir `COMPRENSION_REVISION`:
  - Mostrar: Qué se construye, Objetivo de negocio, Valor entregado, Alcance, Fuera de alcance
  - Textarea "¿Correcciones a la comprensión?" (opcional)
  - Botón "Aprobar Comprensión": `POST /hitl/responder { tipo: APROBACION }`
  - Al aprobar → navega a S3 (`/features/:fid/elicitando`)

#### 3.4 Actualizar S1 para integrar flujo real

- [ ] Al confirmar el formulario en S1 (BorradorComponent):
  - Llamar `EvaluacionService.enviarIdea(body)` → obtener `eval_id`
  - Navegar a `/evaluacion/:eval_id/diagnosticando` (Fase 0)

### Criterios de Aceptación — Etapa 3

- [ ] El flujo completo PO → S1 → Fase 0 → Fase 1 → Fase 2 → S3 funciona sin recarga de página
- [ ] Portal muestra cada interrupt en tiempo real via SSE sin polling
- [ ] Con NO_VIABLE: portal muestra sugerencias y formulario de reformulación
- [ ] Con VIABLE: portal avanza automáticamente a Fase 1
- [ ] Al aprobar comprensión: portal navega a `/features/:fid/elicitando`
- [ ] `SseStatusIndicatorComponent` está activo mientras el grafo procesa

---

## Checklist Global de MVP-01

| # | Verificación |
|---|---|
| 1 | Grafo 0 arranca en puerto 8001 con checkpointer PostgreSQL |
| 2 | `POST /evaluacion/idea` lanza grafo sin crear feature en BD |
| 3 | Idea NO_VIABLE: SSE emite `VIABILIDAD_REVISION`; nada en tabla features |
| 4 | Reformulación: MAX_REFORMULACIONES configurable; grafo re-evalúa |
| 5 | Idea VIABLE: API crea feature con `DIAGNOSTICANDO`; grafo recibe feature_id |
| 6 | thread_id cambia de eval_id a feature_id tras veredicto VIABLE |
| 7 | SE_DIAG + SE_COMP en MCP, legibles via `GET /features/{fid}/diagnostico` |
| 8 | Al aprobar comprensión: ELICITANDO + SesionElicitacion ACTIVA en BD |
| 9 | Portal S2 muestra cada fase en tiempo real via SSE |
| 10 | MCP rechaza escritura de ADR o GI_BORRADOR para GRAFO_0 con HTTP 403 |

---

## Dependencias entre Etapas

```
Etapa 1 (API + MCP) ──────────┬──────────────────┐
                               │                  │
                          Etapa 2 (LangGraph)  Etapa 3 (Angular)
```

Etapas 2 y 3 pueden iniciarse en paralelo una vez que Etapa 1 esté lista.  
Sin embargo, las pruebas de integración requieren las 3 etapas.
