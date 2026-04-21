# Grafo 0 — Diagnóstico y Comprensión

## Resumen

El Grafo 0 es el **primer grafo del pipeline de especificación**. Su propósito es establecer una comprensión compartida entre el agente y el Product Owner (PO) antes de iniciar la elicitación profunda.

**Responsabilidad clave:** la idea del PO llega como payload al grafo — todavía no existe ningún registro en la base de datos. El Orquestador decide si la idea es viable aplicando los criterios definidos en su prompt. Solo si la evalúa como viable crea el registro de la feature en la base de datos y el pipeline continúa. Si no es viable, el PO puede reformular la idea hasta el límite definido en `MAX_REFORMULACIONES` (parámetro configurable, no hardcodeado), o puede volver al formulario inicial (pantalla S1) para editar la idea desde cero; en cualquier caso el Grafo termina sin guardar nada.

Es el único grafo del sistema que **no tiene workers paralelos**: solo actúa el Orquestador. Esto es intencional — la idea cruda aún no tiene suficiente información para distribuir análisis entre agentes especializados.

Cuando el Grafo 0 completa su ejecución, el estado de la feature avanza automáticamente a `ELICITANDO` y el Grafo 1 puede comenzar.

---

## Contexto en el flujo

```
PO envía idea (título + descripción)
— la idea NO existe todavía en la base de datos —
   │
   │  Portal envía payload al API
   │  API lanza Grafo 0 via BackgroundTasks
   ▼
Grafo 0 — Evaluación de viabilidad (Fase 0)
   │
   ├─── Orquestador determina NO VIABLE
   │    → retroalimentación al PO
   │    → Grafo 0 termina
   │    → NADA se guarda en la base de datos
   │
   └─── Orquestador determina VIABLE
        → API crea el registro: INSERT feature (estadoFlujo=BORRADOR)
        → API actualiza: UPDATE feature (estadoFlujo=DIAGNOSTICANDO)
        → Grafo 0 continúa con Fase 1 y Fase 2
           │  [⚠] Si en Fase 1 el PO corrige la idea original (título/descripción),
           │  el Orquestador actualiza el análisis Y el API aplica
           │  PATCH /features/{fid} para persistir el cambio en BD.
           │
           │  HTTP POST /internal → { ELICITANDO }
           ▼
        ELICITANDO  ◄──── Grafo 1 toma el control
```

---

## Datos de operación

| Concepto | Valor |
|---|---|
| **Estado de trigger** | La idea llega como payload — no hay estado previo en BD |
| **Estados creados si VIABLE** | `BORRADOR` → `DIAGNOSTICANDO` → `ELICITANDO` |
| **Actor HITL** | PO (Product Owner) |
| **Pantalla del portal** | S2 · DIAGNOSTICANDO (Frame `lfTAM`) |
| **Agentes activos** | Solo el Orquestador |
| **Workers paralelos** | Ninguno |
| **Lanzamiento** | `FastAPI BackgroundTasks` → `add_task(lanzar_grafo_0)` |
| **`thread_id` en Fase 0** | `= evalId` — UUID generado por el API al recibir la idea (no existe `featureId` aún) |
| **`thread_id` en Fases 1 y 2** | `= featureId` — asignado una vez que el API crea el registro |
| **Reanudación tras HITL** | `LangGraph ainvoke(Command(resume=...))` |
| **Persistencia de pausa** | PostgreSQL checkpointer |

---

## Agentes

### Orquestador Grafo 0

Actor único. No hay sub-agents ni workers. El Orquestador ejecuta todo el procesamiento del grafo en **tres fases secuenciales**.

**Responsabilidades:**
- Leer el payload inicial de la idea (título + descripción) vía MCP Tool Contexto
- **Fase 0:** Evaluar la viabilidad de la idea
  - Si **NO viable**: devolver retroalimentación al PO y terminar — no se guarda nada en BD
  - Si **viable**: señalizar al API para crear el registro de la feature en BD con `estadoFlujo=DIAGNOSTICANDO`
- **Fase 1:** Ejecutar el análisis de diagnóstico
- **Fase 2:** Elaborar la comprensión completa de la feature
- Gestionar los tres interrupts HITL con el PO
- Incorporar las correcciones del PO en cada ciclo de revisión
- Señalizar la transición a `ELICITANDO` al completar

---

## Fases de ejecución

### Fase 0 — Evaluación de viabilidad

El Orquestador evalúa si la idea presentada por el PO tiene suficiente sustancia para entrar al pipeline de especificación. **Esta es la única fase que determina si la feature se crea o no en la base de datos.** Las fases posteriores trabajan sobre el registro ya creado: actualizan su estado y persisten artefactos en MCP.

#### Criterios de viabilidad (los 5 deben cumplirse)

| # | Criterio | Descripción |
|---|---|---|
| 1 | **Comprensibilidad** | La idea puede leerse y analizarse. No es ambigua hasta el punto de ser ininterpretable. |
| 2 | **Valor de negocio identificable** | Existe un problema o necesidad en el ámbito de negocio de telecomunicaciones que la idea pretende resolver, aunque sea descrito informalmente. |
| 3 | **Granularidad adecuada** | No es un épico demasiado amplio ni una tarea trivial. Corresponde a una feature trabajable. |
| 4 | **Sin bloqueadores evidentes** | No hay impedimentos legales, éticos o técnicos que hagan la idea imposible de ejecutar. |
| 5 | **Contexto suficiente para diagnosticar** | La descripción provee suficientes elementos para comenzar el diagnóstico (título + descripción no están vacíos ni son genéricos). |

#### Artefacto producido — guardado en MCP con `tipoArtefacto: SE_VIAB`

```json
{
  "veredicto": "VIABLE | NO_VIABLE",
  "justificacion": "string — razón del veredicto en lenguaje claro para el PO",
  "criteriosFallidos": [
    { "criterio": "string", "explicacion": "string" }
  ],
  "sugerenciasMejora": "string (solo si NO_VIABLE — qué debería agregar o aclarar el PO)"
}
```

**Interrupt HITL 0** — `VIABILIDAD_REVISION`:
- El portal muestra el veredicto al PO en la pantalla S2
- El PO tiene tres opciones de respuesta:
  1. **Reformular** (`CORRECCION`) — edita título y/o descripción en el chat y reenvía
  2. **Volver al formulario** (`ABANDONO`) — regresa a la pantalla S1 para editar la idea desde el formulario inicial
  3. **Descartar** (`CONFIRMACION`) — descarta la idea sin guardar nada

**Si el veredicto es `NO_VIABLE`:**
- El Orquestador escribe `SE_VIAB` en MCP con las sugerencias de mejora e incluye el contador de intentos actual
- Si el PO envía `CORRECCION` y `intentosReformulacion < MAX_REFORMULACIONES`: re-evalúa con la nueva descripción
- Si el PO envía `CORRECCION` y se alcanzó `MAX_REFORMULACIONES` y sigue NO_VIABLE: el Grafo termina — **no se guarda ningún registro en la base de datos**
- Si el PO envía `ABANDONO` o `CONFIRMACION`: el Grafo termina — **no se guarda ningún registro en la base de datos**

**Si el veredicto es `VIABLE`:**
- El Orquestador escribe `SE_VIAB` en MCP con la justificación positiva
- Señaliza al API: `HTTP POST /internal/features/estado { DIAGNOSTICANDO, featurePayload }` con service token
- El API ejecuta: `INSERT feature` + `UPDATE estadoFlujo=DIAGNOSTICANDO`
- La feature queda **oficialmente registrada en BD** y el Grafo 0 continúa con la Fase 1

---

### Fase 1 — Diagnóstico de idea

El Orquestador analiza la idea viable (`tituloIdea` + `descripcionIdea`) y produce un mapa estructurado de cuatro dimensiones:

| Dimensión | Qué detecta |
|---|---|
| **Vacíos de información** | Qué falta para poder estimar o planificar |
| **Supuestos implícitos** | Lo que se asume sin decirlo, con su riesgo asociado |
| **Contradicciones detectadas** | Inconsistencias internas entre los elementos de la idea |
| **Alcance ambiguo** | Si la idea es una feature, un épico o una tarea |

**Artefacto producido** — guardado en MCP con `tipoArtefacto: SE_DIAG`:

```json
{
  "vaciosDetectados": [
    { "area": "string", "descripcion": "string" }
  ],
  "supuestosImplicitos": [
    { "supuesto": "string", "riesgo": "string" }
  ],
  "contradiccionesDetectadas": [
    { "descripcion": "string", "elementos": "string" }
  ],
  "correccionesPO": "texto libre (nullable)"
}
```

**Interrupt HITL 1** — `DIAGNOSTICO_REVISION`:
- El portal muestra el diagnóstico al PO en la pantalla S2
- El PO puede confirmar el diagnóstico o enviar correcciones
- Si envía correcciones → el Orquestador las incorpora y vuelve a presentar el diagnóstico (bucle)
- La fase termina cuando el PO confirma sin correcciones

> **¿Puede el PO modificar la idea original en esta fase?** Sí. Si las correcciones del PO implican cambios en el título o descripción original de la feature (no solo en el análisis del agente), el Orquestador lo señaliza y el API aplica `PATCH /features/{fid}` para actualizar `tituloIdea` y/o `descripcionIdea` en BD. Si el cambio es tan sustancial que invalida la viabilidad declarada, el Orquestador puede retroceder a Fase 0 y re-evaluar.

---

### Fase 2 — Comprensión y validación

Partiendo del diagnóstico confirmado, el Orquestador elabora la comprensión completa de la feature en cinco dimensiones:

| Dimensión | Contenido |
|---|---|
| **Qué se quiere construir** | Descripción técnica concreta de la solución |
| **Objetivo de negocio** | Por qué existe esta feature, qué problema resuelve |
| **Valor que entrega** | Para quién y cómo mejora su situación |
| **Alcance definitivo** | Qué incluye y qué queda explícitamente excluido |
| **Dependencias conocidas** | Sistemas, equipos y datos que se ven afectados |

**Artefacto producido** — guardado en MCP con `tipoArtefacto: SE_COMP`:

```json
{
  "queSeVaAConstruir": "string",
  "objetivoNegocio": "string",
  "valorEntregado": "string",
  "alcance": "string",
  "fueraDeAlcance": "texto libre (nullable)",
  "correccionesPO": "texto libre (nullable)"
}
```

**Interrupt HITL 2** — `COMPRENSION_REVISION`:
- El portal muestra la comprensión al PO en la pantalla S2
- El PO puede aprobarla o enviar correcciones
- Si envía correcciones → el Orquestador las incorpora y vuelve a presentar la comprensión (bucle)
- La fase termina cuando el PO aprueba sin correcciones

---

## Canal HITL — flujo completo de mensajes

> **Nota de identificadores:** En la Fase 0 no existe `featureId` — la feature aún no está en la base de datos. El canal HITL de viabilidad usa `evalId` (UUID generado por el API al recibir la idea). A partir de la Fase 1, ya existe `featureId` y se usa como identificador en todos los endpoints.

**Fase 0 — canal HITL con `evalId`:**

```
Grafo 0 escribe InterruptHITL en MCP (VIABILIDAD_REVISION)
    │
    ▼
MCP emite SSE → /mcp/sse/interrupts { interruptId, tipo, payload }
    │
    ▼
API Backend hace relay → SSE /evaluacion/{evalId}/hitl/stream
    │
    ▼
Portal muestra veredicto al PO
    │
    ▼  (PO responde)
Portal → POST /evaluacion/{evalId}/hitl/responder { interruptId, tipo, payload }
    │
    ▼
API marca InterruptHITL como RESPONDIDO en MCP
    │
    ▼
API add_task(reanudar_grafo_0, thread_id=evalId, interruptId, respuesta)
    │
    ▼
LangGraph ainvoke(Command(resume={interruptId: respuesta}), config={thread_id: evalId})
```

**Fases 1 y 2 — canal HITL con `featureId`** (la feature ya existe en BD):

```
Grafo 0 escribe InterruptHITL en MCP (DIAGNOSTICO_REVISION o COMPRENSION_REVISION)
    │
    ▼
MCP emite SSE → /mcp/sse/interrupts { interruptId, tipo, payload }
    │
    ▼
API Backend hace relay → SSE /features/{fid}/hitl/stream
    │
    ▼
Portal muestra contenido al PO (pantalla S2)
    │
    ▼  (PO responde)
Portal → POST /features/{fid}/hitl/responder { interruptId, tipo, payload }
    │
    ▼
API marca InterruptHITL como RESPONDIDO en MCP
    │
    ▼
API add_task(reanudar_grafo_0, thread_id=featureId, interruptId, respuesta)
    │
    ▼
LangGraph ainvoke(Command(resume={interruptId: respuesta}), config={thread_id: featureId})
    │
    ▼
Orquestador continúa desde el punto de pausa
```

**Tipos de respuesta del PO por fase:**

| Fase | Tipo de respuesta | Efecto |
|---|---|---|
| Fase 0 | `CORRECCION` (reformula idea) | Orquestador re-evalúa viabilidad; si se alcanzó `MAX_REFORMULACIONES` y sigue NO_VIABLE, el Grafo termina |
| Fase 0 | `ABANDONO` (volver al formulario S1) | Grafo termina — nada se guarda en BD; el portal navega a S1 |
| Fase 0 | `CONFIRMACION` (descarta la idea) | Grafo termina — no se guarda nada en BD |
| Fase 1 | `CORRECCION` | Orquestador incorpora correcciones al diagnóstico y vuelve a presentar |
| Fase 1 | `CONFIRMACION` | Avanza a Fase 2 |
| Fase 2 | `CORRECCION` | Orquestador incorpora correcciones a la comprensión y vuelve a presentar |
| Fase 2 | `APROBACION` | Grafo señaliza `ELICITANDO` y termina |

---

## Operaciones MCP

| Tool MCP | Operación | Momento |
|---|---|---|
| **Tool Contexto** | `UPSERT CONTEXTO_SESION` — persiste el payload inicial como contexto base | Al inicio del grafo |
| **Tool Sesión** | `POST SE_VIAB` — escribe el veredicto de viabilidad | Tras la evaluación en Fase 0 |
| **Tool InterruptHITL** | `POST VIABILIDAD_REVISION` — emite SSE al portal con el veredicto | Al finalizar Fase 0 |
| **Tool InterruptHITL** | `GET` — lee respuesta del PO | Al reanudar tras cada interrupt |
| **Tool InterruptHITL** | `PUT PROCESADO` — marca el interrupt como procesado | Tras leer la respuesta |
| **Tool Sesión** | `POST SE_DIAG` — escribe el diagnóstico | Tras el análisis en Fase 1 |
| **Tool InterruptHITL** | `POST DIAGNOSTICO_REVISION` — emite SSE al portal | Al finalizar Fase 1 |
| **Tool Sesión** | `POST SE_COMP` — escribe la comprensión | Tras la elaboración en Fase 2 |
| **Tool InterruptHITL** | `POST COMPRENSION_REVISION` — emite SSE al portal | Al finalizar Fase 2 |

**Gobierno ACL — tipos permitidos para Grafo 0:**

| Tipo de artefacto | Permitido |
|---|---|
| `SE_VIAB` | ✓ Grafo 0 — evaluación de viabilidad |
| `SE_DIAG` | ✓ Grafo 0 — diagnóstico |
| `SE_COMP` | ✓ Grafo 0 — comprensión |
| `InterruptHITL` tipos: `VIABILIDAD_REVISION`, `DIAGNOSTICO_REVISION`, `COMPRENSION_REVISION` | ✓ Grafo 0 |
| Cualquier otro tipo | ✗ Rechazado por el Gobierno MCP |

---

## Operaciones API Backend

| Endpoint | Quién lo llama | Qué hace |
|---|---|---|
| `POST /evaluacion/idea` | Portal (PO) | Envía el payload de la idea; API genera `evalId` y dispara Grafo 0 vía `BackgroundTasks` — no crea feature en BD |
| `GET /evaluacion/{evalId}/hitl/stream` | Portal (SSE) | Relay de SSE para el interrupt de viabilidad — usa `evalId` porque no hay `featureId` aún |
| `POST /evaluacion/{evalId}/hitl/responder` | Portal (PO) | Entrega la respuesta del PO al veredicto de viabilidad; API reanuda el grafo con `evalId` |
| `POST /internal/features/crear { DIAGNOSTICANDO, featurePayload }` | Grafo 0 (service token) | Crea el registro de la feature en BD solo si la idea es viable; devuelve `featureId` |
| `GET /features/{fid}/hitl/stream` | Portal (SSE) | Relay de SSE para los interrupts de Fases 1 y 2 — usa `featureId` ya existente |
| `POST /features/{fid}/hitl/responder` | Portal (PO) | Entrega respuesta del PO para Fases 1 y 2; API reanuda el grafo con `featureId` |
| `PATCH /features/{fid}` | API (por señal del Grafo 0) | Actualiza `tituloIdea` y/o `descripcionIdea` si el PO corrige la idea original en Fase 1 |
| `GET /features/{fid}/diagnostico` | Portal | Sirve `SE_VIAB` + `SE_DIAG` + `SE_COMP` al PO en pantalla S2 |
| `POST /internal/features/{fid}/estado { ELICITANDO }` | Grafo 0 (service token) | Transición final al completar Fase 2; la API lanza el Grafo 1 |

**Notas sobre el service token:**
- Todas las llamadas a `/internal/` requieren el header `X-Service-Token`
- El service token es exclusivo para grafos — no es un JWT de usuario
- La API rechaza con HTTP 401 cualquier llamada sin service token válido

---

## Operaciones SQL (vía API Backend)

| Operación | Cuándo |
|---|---|
| *(ninguna)* | Mientras el Orquestador evalúa viabilidad — la idea es solo un payload en memoria |
| `INSERT feature(proyectoId, tituloIdea, descripcionIdea, estadoFlujo=BORRADOR)` | Solo si el Orquestador declara la idea VIABLE |
| `UPDATE feature SET estadoFlujo=DIAGNOSTICANDO` | Inmediatamente tras el INSERT, en la misma transacción |
| `UPDATE feature SET estadoFlujo=ELICITANDO` | Al recibir señal interna del Grafo 0 (comprensión aprobada) |
| `INSERT sesionelicitacion(featureId, tipo=ELICITACION, estadoSesion=ACTIVA)` | Al avanzar a `ELICITANDO` |

---

## Salida y contrato hacia Grafo 1

Al terminar (solo si la idea fue viable), el Grafo 0 deja disponibles en MCP:

| Artefacto | Tipo | Contenido |
|---|---|---|
| Viabilidad | `SE_VIAB` | Veredicto VIABLE + justificación |
| Diagnóstico | `SE_DIAG` | Vacíos, supuestos, contradicciones, alcance |
| Comprensión | `SE_COMP` | Objetivo, valor, alcance, dependencias |

El Grafo 1 **lee `SE_DIAG` + `SE_COMP` directamente desde MCP** al arrancar. No tiene Fase 0 ni Fase 1 propias — el estado `ELICITANDO` implica que la viabilidad, el diagnóstico y la comprensión ya están confirmados por el PO.

---

## Diagrama de flujo simplificado

```
INICIO — PO envía idea (título + descripción) — nada en BD todavía
  │
  ▼
Leer payload idea (MCP Tool Contexto)
  │
  ▼
[FASE 0] Evaluar viabilidad → 5 criterios
  │
  ▼
Persistir SE_VIAB (MCP) + escribir InterruptHITL VIABILIDAD_REVISION
  │
  ▼
⏸ PAUSA — PO ve veredicto de viabilidad en S2
  │
  ├── PO reformula (CORRECCION) ─ límite no alcanzado ──► Re-evaluar viabilidad (bucle)
  │
  ├── PO reformula (CORRECCION) ─ MAX_REFORMULACIONES alcanzado + sigue NO_VIABLE
  │                                              │
  │                                              ▼
  │                                         Grafo termina
  │
  ├── PO vuelve al formulario (ABANDONO) ──► Grafo termina → portal navega a S1
  │
  ├── PO descarta (CONFIRMACION) ──► Grafo termina
  │                                    │
  │                                    ▼
  │                               FIN — NADA se guarda en BD.
  │
  └── Veredicto VIABLE ──────────────────────────────────────────┐
       POST /internal/features/crear { featurePayload }          │
       INSERT feature + UPDATE estadoFlujo=DIAGNOSTICANDO en BD  │
  ┌──────────────────────────────────────────────────────────────┘
  ▼
[FASE 1] Analizar idea viable → vacíos, supuestos, contradicciones, alcance
  │
  ▼
Persistir SE_DIAG (MCP) + escribir InterruptHITL DIAGNOSTICO_REVISION
  │
  ▼
⏸ PAUSA — PO revisa diagnóstico en S2
  │
  ├── PO envía correcciones ──► Incorporar + volver a presentar Fase 1
  │
  └── PO confirma ──────────────────────────────────────────────┐
  ┌──────────────────────────────────────────────────────────────┘
  ▼
[FASE 2] Elaborar comprensión completa (objetivo, valor, alcance, dependencias)
  │
  ▼
Persistir SE_COMP (MCP) + escribir InterruptHITL COMPRENSION_REVISION
  │
  ▼
⏸ PAUSA — PO revisa comprensión en S2
  │
  ├── PO envía correcciones ──► Incorporar + volver a presentar Fase 2
  │
  └── PO aprueba ────────────────────────────────────────────┐
  ┌──────────────────────────────────────────────────────────┘
  ▼
POST /internal/features/{fid}/estado { ELICITANDO } (service token)
  │
  ▼
FIN — Grafo 1 puede iniciar
```

---

## Archivos de referencia

| Archivo | Contenido |
|---|---|
| [`grafo.mmd`](grafo.mmd) | Diagrama flowchart completo con MCP, API y portal |
| [`actividad.mmd`](actividad.mmd) | Diagrama de actividad con decisiones y bucles |
| [`secuencia-hitl.mmd`](secuencia-hitl.mmd) | Secuencia detallada de mensajes entre todos los participantes |
| [`prompt.md`](prompt.md) | Prompt del sistema para el Orquestador Grafo 0 |
