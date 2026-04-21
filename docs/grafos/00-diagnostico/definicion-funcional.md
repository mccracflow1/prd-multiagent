# Grafo 0 — Diagnóstico y Comprensión

## Resumen

El Grafo 0 es el **primer grafo del pipeline de especificación**. Su propósito es establecer una comprensión compartida entre el agente y el Product Owner (PO) antes de iniciar la elicitación profunda.

**Responsabilidad clave:** cuando el Grafo 0 arranca, la feature ya existe en la base de datos con `estadoFlujo = DIAGNOSTICANDO`. El registro fue creado por el API cuando el PO completó el formulario en la pantalla S1. El Orquestador trabaja sobre ese registro — lee el payload de la idea vía MCP Tool Contexto y ejecuta dos fases secuenciales: diagnóstico de la idea y comprensión de la feature.

Es el único grafo del sistema que **no tiene workers paralelos**: solo actúa el Orquestador. Esto es intencional — la idea cruda aún no tiene suficiente información para distribuir análisis entre agentes especializados.

Cuando el Grafo 0 completa su ejecución, el estado de la feature avanza automáticamente a `ELICITANDO` y el Grafo 1 puede comenzar.

---

## Contexto en el flujo

```
PO llena formulario S1 (título + descripción + proyecto + LT responsable)
   │
   │  Portal → POST /features { tituloIdea, descripcionIdea, proyectoId, ltResponsableId }
   │  API: INSERT feature (estadoFlujo=BORRADOR)
   │  API: UPDATE feature (estadoFlujo=DIAGNOSTICANDO)
   │  API lanza Grafo 0 via BackgroundTasks con thread_id=featureId
   ▼
Grafo 0 — Fase 0 (Diagnóstico)
   │  Lee payload via MCP Tool Contexto
   │  Analiza: vacíos, supuestos, contradicciones, alcance
   │  Produce SE_DIAG → HITL DIAGNOSTICO_REVISION
   │  PO revisa y confirma el diagnóstico
   ▼
Grafo 0 — Fase 1 (Comprensión)
   │  Elabora comprensión completa: qué, objetivo, valor, alcance, dependencias
   │  Produce SE_COMP → HITL COMPRENSION_REVISION
   │  PO aprueba la comprensión
   │
   │  HTTP POST /internal → { ELICITANDO }
   ▼
ELICITANDO  ◄──── Grafo 1 toma el control
```

---

## Datos de operación

| Concepto | Valor |
|---|---|
| **Estado de trigger** | `DIAGNOSTICANDO` — feature ya registrada en BD |
| **`thread_id`** | `= featureId` — desde el inicio del grafo |
| **Actor HITL** | PO (Product Owner) |
| **Pantalla del portal** | S2 · DIAGNOSTICANDO (Frame `lfTAM`) |
| **Agentes activos** | Solo el Orquestador |
| **Workers paralelos** | Ninguno |
| **Lanzamiento** | `FastAPI BackgroundTasks` → `add_task(lanzar_grafo_0, featureId)` |
| **Reanudación tras HITL** | `LangGraph ainvoke(Command(resume=...))` |
| **Persistencia de pausa** | PostgreSQL checkpointer |

---

## Agentes

### Orquestador Grafo 0

Actor único. No hay sub-agents ni workers. El Orquestador ejecuta todo el procesamiento del grafo en **dos fases secuenciales**.

**Responsabilidades:**
- Leer el payload inicial de la idea (título + descripción) vía MCP Tool Contexto
- **Fase 0:** Ejecutar el análisis de diagnóstico — vacíos, supuestos, contradicciones, alcance
- **Fase 1:** Elaborar la comprensión completa de la feature
- Gestionar los dos interrupts HITL con el PO
- Incorporar las correcciones del PO en cada ciclo de revisión
- Señalizar la transición a `ELICITANDO` al completar

---

## Fases de ejecución

### Fase 0 — Diagnóstico de idea

El Orquestador analiza la idea del PO (`tituloIdea` + `descripcionIdea`) y produce un mapa estructurado de cuatro dimensiones:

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
  "evaluacionAlcance": {
    "tipo": "FEATURE | EPICO | TAREA",
    "justificacion": "string",
    "recomendacion": "string (solo si EPICO o TAREA)"
  },
  "correccionesPO": "texto libre (nullable)"
}
```

**Interrupt HITL 0** — `DIAGNOSTICO_REVISION`:
- El portal muestra el diagnóstico al PO en la pantalla S2
- El PO puede confirmar el diagnóstico o enviar correcciones
- Si envía correcciones → el Orquestador las incorpora y vuelve a presentar el diagnóstico (bucle)
- La fase termina cuando el PO confirma sin correcciones

> **¿Puede el PO modificar la idea original en esta fase?** Sí. Si las correcciones del PO implican cambios en el título o descripción original de la feature, el Orquestador lo señaliza y el API aplica `PATCH /features/{fid}` para actualizar `tituloIdea` y/o `descripcionIdea` en BD.

---

### Fase 1 — Comprensión y validación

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
  "dependenciasConocidas": [
    { "nombre": "string", "tipo": "SISTEMA | MODULO | SERVICIO | EQUIPO", "descripcion": "string" }
  ],
  "correccionesPO": "texto libre (nullable)"
}
```

**Interrupt HITL 1** — `COMPRENSION_REVISION`:
- El portal muestra la comprensión al PO en la pantalla S2
- El PO puede aprobarla o enviar correcciones
- Si envía correcciones → el Orquestador las incorpora y vuelve a presentar la comprensión (bucle)
- La fase termina cuando el PO aprueba sin correcciones

---

## Canal HITL — flujo completo de mensajes

Ambas fases usan `featureId` como identificador — la feature ya existe en BD desde el inicio del grafo.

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
| Fase 0 | `CORRECCION` | Orquestador incorpora correcciones al diagnóstico y vuelve a presentar |
| Fase 0 | `CONFIRMACION` | Avanza a Fase 1 |
| Fase 1 | `CORRECCION` | Orquestador incorpora correcciones a la comprensión y vuelve a presentar |
| Fase 1 | `APROBACION` | Grafo señaliza `ELICITANDO` y termina |

---

## Operaciones MCP

| Tool MCP | Operación | Momento |
|---|---|---|
| **Tool Contexto** | `UPSERT CONTEXTO_SESION` — persiste el payload inicial como contexto base | Al inicio del grafo |
| **Tool InterruptHITL** | `GET` — lee respuesta del PO | Al reanudar tras cada interrupt |
| **Tool InterruptHITL** | `PUT PROCESADO` — marca el interrupt como procesado | Tras leer la respuesta |
| **Tool Sesión** | `POST SE_DIAG` — escribe el diagnóstico | Tras el análisis en Fase 0 |
| **Tool InterruptHITL** | `POST DIAGNOSTICO_REVISION` — emite SSE al portal | Al finalizar Fase 0 |
| **Tool Sesión** | `POST SE_COMP` — escribe la comprensión | Tras la elaboración en Fase 1 |
| **Tool InterruptHITL** | `POST COMPRENSION_REVISION` — emite SSE al portal | Al finalizar Fase 1 |

**Gobierno ACL — tipos permitidos para Grafo 0:**

| Tipo de artefacto | Permitido |
|---|---|
| `SE_DIAG` | ✓ Grafo 0 — diagnóstico |
| `SE_COMP` | ✓ Grafo 0 — comprensión |
| `InterruptHITL` tipos: `DIAGNOSTICO_REVISION`, `COMPRENSION_REVISION` | ✓ Grafo 0 |
| Cualquier otro tipo | ✗ Rechazado por el Gobierno MCP |

---

## Operaciones API Backend

| Endpoint | Quién lo llama | Qué hace |
|---|---|---|
| `POST /features` | Portal (PO) | Crea la feature en BD con `estadoFlujo=BORRADOR` al completar el formulario S1 |
| `PATCH /features/{fid}/estado` | Portal (PO) | Avanza a `estadoFlujo=DIAGNOSTICANDO` y dispara Grafo 0 via `BackgroundTasks` |
| `GET /features/{fid}/hitl/stream` | Portal (SSE) | Relay de SSE para los interrupts de Fase 0 y Fase 1 |
| `POST /features/{fid}/hitl/responder` | Portal (PO) | Entrega respuesta del PO; API reanuda el grafo con `featureId` |
| `PATCH /features/{fid}` | API (por señal del Grafo 0) | Actualiza `tituloIdea` y/o `descripcionIdea` si el PO corrige la idea original en Fase 0 |
| `GET /features/{fid}/diagnostico` | Portal | Sirve `SE_DIAG` + `SE_COMP` al PO en pantalla S2 |
| `POST /internal/features/{fid}/estado { ELICITANDO }` | Grafo 0 (service token) | Transición final al completar Fase 1; la API lanza el Grafo 1 |

**Notas sobre el service token:**
- Todas las llamadas a `/internal/` requieren el header `X-Service-Token`
- El service token es exclusivo para grafos — no es un JWT de usuario
- La API rechaza con HTTP 401 cualquier llamada sin service token válido

---

## Operaciones SQL (vía API Backend)

| Operación | Cuándo |
|---|---|
| `INSERT feature(proyectoId, tituloIdea, descripcionIdea, estadoFlujo=BORRADOR)` | Portal envía formulario S1 |
| `UPDATE feature SET estadoFlujo=DIAGNOSTICANDO` | PO confirma creación y lanza Grafo 0 |
| `UPDATE feature SET tituloIdea, descripcionIdea` | Solo si el PO corrige la idea en Fase 0 (`PATCH /features/{fid}`) |
| `UPDATE feature SET estadoFlujo=ELICITANDO` | Al recibir señal interna del Grafo 0 (comprensión aprobada) |
| `INSERT sesionelicitacion(featureId, tipo=ELICITACION, estadoSesion=ACTIVA)` | Al avanzar a `ELICITANDO` |

---

## Salida y contrato hacia Grafo 1

Al terminar, el Grafo 0 deja disponibles en MCP:

| Artefacto | Tipo | Contenido |
|---|---|---|
| Diagnóstico | `SE_DIAG` | Vacíos, supuestos, contradicciones, alcance |
| Comprensión | `SE_COMP` | Objetivo, valor, alcance, dependencias |

El Grafo 1 **lee `SE_DIAG` + `SE_COMP` directamente desde MCP** al arrancar. El estado `ELICITANDO` implica que el diagnóstico y la comprensión ya están confirmados por el PO.

---

## Diagrama de flujo simplificado

```
INICIO — Feature en estado DIAGNOSTICANDO — ya existe en BD
  │
  ▼
Leer payload idea (MCP Tool Contexto)
  │
  ▼
[FASE 0] Analizar idea → vacíos, supuestos, contradicciones, alcance
  │
  ▼
Persistir SE_DIAG (MCP) + escribir InterruptHITL DIAGNOSTICO_REVISION
  │
  ▼
⏸ PAUSA — PO ve diagnóstico en S2
  │
  ├── PO envía correcciones ──► Incorporar + volver a presentar Fase 0 (bucle)
  │
  └── PO confirma ──────────────────────────────────────────────┐
  ┌──────────────────────────────────────────────────────────────┘
  ▼
[FASE 1] Elaborar comprensión completa (objetivo, valor, alcance, dependencias)
  │
  ▼
Persistir SE_COMP (MCP) + escribir InterruptHITL COMPRENSION_REVISION
  │
  ▼
⏸ PAUSA — PO ve comprensión en S2
  │
  ├── PO envía correcciones ──► Incorporar + volver a presentar Fase 1 (bucle)
  │
  └── PO aprueba ────────────────────────────────────────────┐
  ┌──────────────────────────────────────────────────────────┘
  ▼
POST /internal/features/{fid}/estado { ELICITANDO } (service token)
  │
  ▼
FIN — Grafo 1 puede iniciar
```
```

---

## Archivos de referencia

| Archivo | Contenido |
|---|---|
| [`grafo.mmd`](grafo.mmd) | Diagrama flowchart completo con MCP, API y portal |
| [`actividad.mmd`](actividad.mmd) | Diagrama de actividad con decisiones y bucles |
| [`secuencia-hitl.mmd`](secuencia-hitl.mmd) | Secuencia detallada de mensajes entre todos los participantes |
| [`prompt.md`](prompt.md) | Prompt del sistema para el Orquestador Grafo 0 |
