# Grafo 1 — Elicitación Funcional

## Resumen

El Grafo 1 es el **segundo grafo del pipeline de especificación**. Su propósito es construir el conocimiento funcional completo de la feature mediante rondas de preguntas entre agentes especializados y el Product Owner (PO), produciendo como salida el **GI Borrador** (General de Ingeniería — borrador).

**Responsabilidad clave:** el Grafo 1 no repite el diagnóstico ni la comprensión — esos artefactos son responsabilidad del Grafo 0 y ya están confirmados por el PO en MCP cuando este grafo arranca. El Grafo 1 arranca directamente en el **loop de elicitación** y trabaja sobre los artefactos `SE_DIAG` y `SE_COMP` como base de contexto.

A diferencia del Grafo 0 (un único Orquestador), el Grafo 1 opera con **7 workers especializados en paralelo** coordinados por el Orquestador de rondas. Cada worker analiza la feature desde su perspectiva exclusiva. El **Sub Crítico** evalúa la completitud del contexto acumulado total tras cada ronda y bloquea el cierre mientras queden ítems abiertos.

Cuando el Sub Crítico declara completitud total y el PO confirma el cierre, el Grafo 1 consolida el GI Borrador en MCP y el estado de la feature avanza a `GI_BORRADOR`, dejando el pipeline listo para el Grafo 2.

---

## Contexto en el flujo

```
Grafo 0 completo — PO aprobó diagnóstico y comprensión
SE_DIAG + SE_COMP disponibles en MCP
Feature en estado ELICITANDO
   │
   │  Grafo 0 señaliza via POST /internal/features/{fid}/estado { ELICITANDO }
   │  API lanza Grafo 1 via BackgroundTasks con thread_id=featureId
   ▼
Grafo 1 — Loop de Elicitación
   │
   │  Rondas: 7 workers en paralelo → síntesis → Sub Crítico evalúa
   │
   ├─── Sub Crítico: items abiertos
   │    → preguntas dirigidas → interrupt HITL → PO responde → nueva ronda
   │
   └─── Sub Crítico: todo cerrado
        → consolida GI Borrador en MCP
        → PO confirma cierre en pantalla S4
        → PATCH ELICITACION_COMPLETADA + giArtefactoId
        │
        │  Auto-avance con giArtefactoId
        ▼
     GI_BORRADOR  ◄──── Grafo 2 puede iniciar
```

---

## Datos de operación

| Concepto | Valor |
|---|---|
| **Estado de trigger** | `ELICITANDO` — feature ya existe en BD; `SE_DIAG` y `SE_COMP` en MCP |
| **Estado de salida** | `ELICITACION_COMPLETADA` → auto-avance a `GI_BORRADOR` |
| **Actor HITL** | PO (Product Owner) |
| **Pantallas del portal** | S3 · ELICITANDO (Frame `O81eT`) — S4 · ELICITACION_COMPLETADA (Frame `1yvU1`) |
| **Agentes activos** | Orquestador + 7 workers + Sub Crítico |
| **Workers paralelos** | 7 (Sub Funcional, Sub UX, Sub Datos, Sub Impacto, Sub Legal, Sub PO, Sub Contexto) |
| **`thread_id`** | `= featureId` — la feature ya existe en BD desde el Grafo 0 |
| **Lanzamiento** | `FastAPI BackgroundTasks` → `add_task(lanzar_grafo_1, thread_id=featureId)` |
| **Reanudación tras HITL** | `LangGraph ainvoke(Command(resume=...))` con `config={thread_id: featureId}` |
| **Persistencia de pausa** | PostgreSQL checkpointer |
| **Único tipo de interrupt en el loop** | `TANDA_PREGUNTAS` — Sub Crítico genera preguntas dirigidas a ítems abiertos |

---

## Agentes

### Orquestador de rondas

Coordinador del loop de elicitación. No genera contenido propio — su rol es gestionar el flujo entre workers, Sub Crítico y el interrupt HITL.

**Responsabilidades:**
- Leer el contexto inicial desde MCP: `SE_DIAG` + `SE_COMP` del Grafo 0 y sesiones previas si hay reanudación
- Despachar los 7 workers en paralelo en cada ronda con el contexto acumulado
- Consolidar la síntesis de aportes de cada ronda
- Invocar el Sub Crítico tras cada síntesis
- Gestionar el interrupt HITL: escribir `TandaPreguntas`, pausar el grafo, reanudar con `Command(resume=...)`
- Consolidar el GI Borrador al recibir señal de completitud del Sub Crítico
- Persistir el GI Borrador via MCP Tool GI

---

### Workers IA — ejecución paralela

Los 7 workers corren en paralelo en cada ronda. Cada uno lee el **contexto acumulado completo** desde MCP antes de analizar y produce aportes exclusivos desde su perspectiva.

**Principio de exclusividad:** ningún worker repite el trabajo de otro. Si el Sub Crítico detecta ítems abiertos, solo los workers propietarios de esos ítems vuelven a correr en la siguiente ronda — los workers sin brechas no se ejecutan de nuevo.

#### Sub Funcional

Perspectiva: reglas de negocio y comportamiento funcional.

**Acciones exclusivas:**
- Identificar reglas de negocio no explícitas en el diagnóstico
- Definir casos de uso principales y alternativos
- Formular criterios de aceptación funcionales preliminares
- Detectar ambigüedades funcionales (¿qué sucede si…?)
- Revisar coherencia con features existentes del dominio

#### Sub UX

Perspectiva: experiencia de usuario e interfaz.

**Acciones exclusivas:**
- Mapear flujos de pantalla: secuencia de pasos del usuario
- Identificar todos los estados de UI requeridos: éxito, error, carga, vacío, sin permisos
- Especificar interacciones no triviales: confirmaciones, validaciones en tiempo real, notificaciones
- Detectar requisitos de accesibilidad (WCAG) relevantes para la feature
- Señalar flujos de navegación que afectan otras pantallas

#### Sub Datos

Perspectiva: modelo de datos y ciclo de vida de la información.

**Acciones exclusivas:**
- Identificar entidades nuevas o modificadas que la feature requiere
- Definir ownership del dato: quién crea, quién actualiza, quién puede leer
- Determinar ciclo de vida: qué se almacena, por cuánto tiempo, cuándo se elimina
- Detectar datos sensibles o regulados (PII, datos financieros)
- Revisar impacto en esquema de BD: tablas nuevas, columnas, relaciones, índices

#### Sub Impacto

Perspectiva: afectaciones al sistema existente.

**Acciones exclusivas:**
- Identificar features y módulos del sistema actualmente afectados por la nueva feature
- Mapear usuarios y roles que ven su flujo modificado
- Estimar la superficie de regresión funcional: qué puede romperse
- Detectar dependencias de datos compartidos con otras features activas
- Señalar integraciones actuales que deben actualizarse

#### Sub Legal

Perspectiva: cumplimiento normativo y regulatorio.

**Acciones exclusivas:**
- Identificar datos personales involucrados y requisitos de consentimiento (GDPR, LOPD u otras)
- Definir políticas de retención y eliminación de datos según regulación aplicable
- Detectar obligaciones de auditoría o trazabilidad requeridas por ley
- Señalar restricciones legales específicas del dominio de telecomunicaciones
- Identificar necesidad de controles de exportación o acceso internacional

#### Sub PO

Perspectiva: alineación con la visión de producto.

**Acciones exclusivas:**
- Verificar coherencia de la feature con la hoja de ruta y la visión de producto
- Proponer una delimitación de MVP: qué es esencial vs. qué puede diferirse
- Evaluar si la feature debe segmentarse como épico, feature o tarea
- Identificar valor de negocio por entrega incremental (si aplica)
- Detectar conflictos de prioridad con features en curso o planificadas

#### Sub Contexto

Perspectiva: integraciones y flujos externos.

**Acciones exclusivas:**
- Identificar dependencias externas: sistemas de terceros, APIs, eventos, colas
- Mapear el flujo extremo a extremo que involucra la feature (desde el actor externo hasta el dato persistido)
- Detectar casos borde y flujos excepcionales no cubiertos por otros workers
- Señalar limitaciones o restricciones impuestas por sistemas externos
- Revisar compatibilidad con contratos de integración existentes

---

### Sub Crítico

Actor de control de calidad del loop. **No genera contenido elicitado** — su único rol es evaluar si el contexto acumulado total es suficiente para producir un GI Borrador completo.

**Responsabilidades:**
- Revisar el contexto acumulado **total** (no solo la última ronda) tras cada síntesis
- Producir una lista explícita de ítems: **cerrados** (suficientemente cubiertos) vs. **abiertos** (con brechas)
- Escalar ítems que no han tenido progreso en `N` rondas consecutivas (parámetro configurable `MAX_RONDAS_SIN_PROGRESO`)
- Generar preguntas dirigidas **solo a los ítems abiertos** cuando decide continuar
- Declarar completitud y proponer cierre cuando todos los ítems están cerrados
- **Bloquear el cierre mientras exista al menos un ítem abierto** — el cierre nunca puede omitirse

**Criterios de completitud** — todos deben estar cerrados para proponer cierre:

| # | Criterio | Propietario |
|---|---|---|
| 1 | Reglas de negocio principales definidas sin ambigüedades | Sub Funcional |
| 2 | Casos de uso y criterios de aceptación preliminares cubiertos | Sub Funcional |
| 3 | Flujos de pantalla y todos los estados de UI mapeados | Sub UX |
| 4 | Entidades de datos, ownership y ciclo de vida definidos | Sub Datos |
| 5 | Superficie de regresión e impacto en features existentes evaluada | Sub Impacto |
| 6 | Requisitos legales y de privacidad identificados (o explícitamente descartados) | Sub Legal |
| 7 | Alcance MVP delimitado y coherencia con producto confirmada | Sub PO |
| 8 | Dependencias externas y flujos extremo a extremo mapeados | Sub Contexto |
| 9 | Sin preguntas sin respuesta del PO de rondas anteriores | — |

---

## Loop de elicitación — flujo detallado

```
Orquestador lee contexto inicial (SE_DIAG + SE_COMP) via MCP
  │
  ▼
[RONDA N]
  Orquestador despacha workers en paralelo (solo los que tienen ítems abiertos o es la ronda 1)
  │
  ▼
  Cada worker lee contexto acumulado via MCP Tool Contexto
  Genera aportes exclusivos desde su perspectiva
  │
  ▼
  Orquestador consolida síntesis de ronda
  │
  ▼
  Sub Crítico evalúa completitud del contexto TOTAL acumulado
  │
  ├── ítems abiertos detectados
  │     │
  │     ▼
  │   Sub Crítico genera preguntas dirigidas a ítems abiertos
  │   Orquestador persiste TandaPreguntas via MCP Tool Sesión
  │   Orquestador escribe InterruptHITL tipo TANDA_PREGUNTAS via MCP
  │     │
  │     ▼
  │   ⏸ PAUSA — portal S3 muestra tanda de preguntas al PO
  │     │
  │     ▼
  │   PO responde preguntas en portal S3
  │   POST /features/{fid}/hitl/responder
  │     │
  │     ▼
  │   API persiste RespuestaHumano via MCP Tool Sesión
  │   API marca InterruptHITL RESPONDIDO
  │   API add_task(reanudar_grafo_1)
  │   LangGraph ainvoke(Command(resume=...))
  │     │
  │     ▼
  │   Orquestador incorpora respuestas al contexto acumulado
  │   └──► nueva RONDA N+1
  │
  └── todo cerrado — Sub Crítico propone cierre
        │
        ▼
      Orquestador consolida GI Borrador con todo el contexto acumulado
      Persistir via MCP Tool GI { tipoArtefacto: GI_BORRADOR }
        │
        ▼
      ⏸ PAUSA — portal S4 muestra GI Borrador al PO para confirmar cierre
        │
        ▼
      PO confirma cierre de elicitación en portal S4
      PATCH /features/{fid}/estado { ELICITACION_COMPLETADA, giArtefactoId }
        │
        ▼
      Auto-avance → GI_BORRADOR
```

---

## Interrupt HITL — canal completo de mensajes

Un único tipo de interrupt en el loop: `TANDA_PREGUNTAS`.

```
Sub Crítico propone preguntas → Orquestador escribe InterruptHITL en MCP
    │
    ▼
MCP persiste InterruptHITL { tipo: TANDA_PREGUNTAS, estado: ESPERANDO_RESPUESTA }
    │
    ▼
MCP emite SSE → /mcp/sse/interrupts { interruptId, tipo, payload }
    │
    ▼
API Backend hace relay → SSE /features/{fid}/hitl/stream
    │
    ▼
Portal S3 muestra tanda de preguntas al PO
    │
    ▼  (PO responde)
Portal → POST /features/{fid}/hitl/responder { interruptId, respuestas }
    │
    ▼
API marca InterruptHITL RESPONDIDO en MCP
    │
    ▼
API persiste RespuestaHumano via MCP Tool Sesión
    │
    ▼
API add_task(reanudar_grafo_1, thread_id=featureId, interruptId, respuesta)
    │
    ▼
LangGraph ainvoke(Command(resume={interruptId: respuesta}), config={thread_id: featureId})
    │
    ▼
Orquestador continúa desde el punto de pausa con respuestas incorporadas
API marca InterruptHITL PROCESADO en MCP
```

**Tipos de respuesta del PO en el loop:**

| Situación | Acción del PO | Efecto |
|---|---|---|
| Tanda de preguntas activa | Responde cada pregunta de la tanda | Grafo reanuda; Orquestador incorpora respuestas y lanza nueva ronda |
| Sub Crítico propone cierre | Confirma cierre en pantalla S4 | `PATCH ELICITACION_COMPLETADA + giArtefactoId` → auto-avance a `GI_BORRADOR` |
| Sub Crítico propone cierre | Solicita ajustes al GI Borrador | Orquestador incorpora ajustes y regenera GI Borrador; PO debe re-confirmar |

---

## Estructura del GI Borrador

El GI Borrador es el artefacto central producido por el Grafo 1. Consolida todo el conocimiento elicitado en el loop.

**Artefacto producido** — guardado en MCP con `tipoArtefacto: GI_BORRADOR`:

```json
{
  "featureId": "string",
  "version": "BORRADOR",
  "descripcionFuncional": "string — qué se construye, para quién, por qué",
  "reglasNegocio": [
    { "id": "string", "descripcion": "string", "condicion": "string" }
  ],
  "casosDeUso": [
    {
      "id": "string",
      "titulo": "string",
      "actor": "string",
      "flujoNormal": "string",
      "flujoAlternativo": "string (nullable)",
      "precondiciones": "string (nullable)",
      "postcondiciones": "string (nullable)"
    }
  ],
  "criteriosAceptacionPreliminares": [
    { "id": "string", "descripcion": "string" }
  ],
  "flujosUX": [
    {
      "pantalla": "string",
      "estadosUI": ["CARGA", "VACIO", "ERROR", "EXITOSO"],
      "accesibilidad": "string (nullable)"
    }
  ],
  "entidadesDatos": [
    {
      "nombre": "string",
      "accion": "NUEVA | MODIFICADA",
      "owner": "string",
      "cicloVida": "string",
      "sensible": "boolean"
    }
  ],
  "impacto": {
    "modulosAfectados": ["string"],
    "featuresAfectadas": ["string"],
    "superficieRegresion": "string"
  },
  "requisitosLegales": [
    { "tipo": "string", "descripcion": "string", "aplicable": "boolean" }
  ],
  "alcanceMVP": "string",
  "dependenciasExternas": [
    { "sistema": "string", "tipo": "API | EVENTO | COLA | OTRO", "descripcion": "string" }
  ],
  "itemsAbiertos": []
}
```

> **Invariante:** cuando el Grafo 1 consolida el GI Borrador, `itemsAbiertos` **debe estar vacío** — el Sub Crítico ha declarado completitud total. Si hay ítems abiertos al momento de consolidar, es un error del grafo.

---

## Operaciones MCP

| Tool MCP | Operación | Momento |
|---|---|---|
| **Tool Contexto** | `GET SE_DIAG + SE_COMP` — lee artefactos del Grafo 0 | Al inicio del grafo |
| **Tool Contexto** | `UPSERT CONTEXTO_SESION` — persiste contexto acumulado de cada ronda | Tras cada síntesis de ronda |
| **Tool Sesión** | `POST SESION_ELICITACION` — registra apertura de sesión de elicitación | Al iniciar el loop |
| **Tool Sesión** | `POST TANDA_PREGUNTAS` — escribe la tanda generada por Sub Crítico | Antes de cada interrupt HITL |
| **Tool Sesión** | `POST RESPUESTA_HUMANO` — escribe las respuestas del PO a la tanda | Tras reanudar el grafo |
| **Tool InterruptHITL** | `POST TANDA_PREGUNTAS` (estado `ESPERANDO_RESPUESTA`) — emite SSE al portal | Al generar cada tanda |
| **Tool InterruptHITL** | `GET` — lee respuesta del PO | Al reanudar tras cada interrupt |
| **Tool InterruptHITL** | `PUT RESPONDIDO` — marca el interrupt como respondido | Tras leer la respuesta en API |
| **Tool InterruptHITL** | `PUT PROCESADO` — marca el interrupt como procesado | Tras incorporar respuesta en el grafo |
| **Tool GI** | `POST GI_BORRADOR` — consolida y persiste el GI Borrador completo | Al declarar completitud total |

**Gobierno ACL — tipos permitidos para Grafo 1:**

| Tipo de artefacto | Permitido |
|---|---|
| `GI_BORRADOR` | ✓ Grafo 1 — borrador del GI |
| `SESION_ELICITACION` | ✓ Grafo 1 — registro de la sesión |
| `TANDA_PREGUNTAS` | ✓ Grafo 1 — preguntas del Sub Crítico |
| `RESPUESTA_HUMANO` | ✓ Grafo 1 — respuestas del PO |
| `InterruptHITL` tipo: `TANDA_PREGUNTAS` | ✓ Grafo 1 |
| `SE_DIAG`, `SE_COMP` | ✓ Grafo 1 — solo lectura (escritura exclusiva de Grafo 0) |
| `GI_FINAL`, `ADR`, `NFR`, `COMPONENTE_TECNICO` | ✗ Rechazado — exclusivo de Grafo 2 |
| `PLAN_DESARROLLO`, `HISTORIA_USUARIO` | ✗ Rechazado — exclusivo de Grafo 3 |
| `PRD` | ✗ Rechazado — exclusivo de Grafo 4 |

---

## Operaciones API Backend

| Endpoint | Quién lo llama | Qué hace |
|---|---|---|
| `GET /features/{fid}/hitl/stream` | Portal (SSE) | Relay de SSE para interrupts `TANDA_PREGUNTAS` del loop de elicitación |
| `POST /features/{fid}/hitl/responder` | Portal (PO) | Entrega respuesta del PO a la tanda activa; API reanuda el grafo con `featureId` |
| `PATCH /features/{fid}/estado` | Portal (PO) | Transición `ELICITACION_COMPLETADA` con `giArtefactoId`; auto-avance a `GI_BORRADOR` |
| `GET /features/{fid}/gi` | Portal | Sirve el GI Borrador en el panel derecho de pantalla S3; incluye campo `nfrs[]` (vacío en borrador) |

---

## Operaciones SQL (vía API Backend)

Los agentes **nunca acceden a PostgreSQL directamente** — toda escritura es vía MCP.

| Operación | Cuándo |
|---|---|
| `INSERT sesionelicitacion(featureId, tipo=ELICITACION, estadoSesion=ACTIVA)` | Al avanzar a `ELICITANDO` (ejecutado por API al recibir señal del Grafo 0) |
| `INSERT tandapreguntas(sesionId, ronda, preguntas)` | Al persistir cada tanda via MCP Tool Sesión |
| `INSERT respuestahumano(tandaId, respuestas)` | Al persistir respuestas del PO via MCP Tool Sesión |
| `UPDATE feature SET estadoFlujo=ELICITACION_COMPLETADA` | Al recibir `PATCH /features/{fid}/estado` del portal |
| `UPDATE sesionelicitacion SET estadoSesion=CERRADA` | En la misma transacción que `ELICITACION_COMPLETADA` |
| `UPDATE feature SET estadoFlujo=GI_BORRADOR, giArtefactoId={id}` | Auto-avance inmediato tras confirmar `giArtefactoId` válido |

---

## Pantallas del portal

### S3 · ELICITANDO (Frame `O81eT`)

Panel de trabajo activo durante el loop de elicitación.

| Zona | Contenido |
|---|---|
| **Panel izquierdo — chat** | Tanda de preguntas activa agrupadas por sub-agente propietario; historial de rondas anteriores; indicador de ronda actual (`N/máx`) |
| **Panel derecho — GI Borrador** | Vista en tiempo real del GI Borrador en construcción; secciones coloreadas por estado (completo / en progreso / pendiente) |
| **Indicador de sub-agentes** | Barra de estado que muestra qué workers están activos en la ronda actual |

### S4 · ELICITACION_COMPLETADA (Frame `1yvU1`)

Pantalla de confirmación de cierre del loop.

| Zona | Contenido |
|---|---|
| **Informe de completitud** | Resumen del Sub Crítico: todos los ítems cerrados, total de rondas ejecutadas, total de preguntas respondidas |
| **GI Borrador final** | Vista de solo lectura del GI Borrador consolidado con todas las secciones completas |
| **Zona de acción** | Botón "Confirmar cierre de elicitación" (acción principal) + opción "Solicitar ajustes al borrador" |

---

## Salida y contrato hacia Grafo 2

Al terminar, el Grafo 1 deja disponibles en MCP y PostgreSQL:

| Artefacto | Ubicación | Contenido |
|---|---|---|
| GI Borrador | MCP (`GI_BORRADOR`) | Documento completo de elicitación: reglas, casos de uso, UX, datos, impacto, legal, MVP, dependencias |
| Sesión de elicitación | PostgreSQL via MCP (`SESION_ELICITACION`) | Registro de la sesión con `estadoSesion=CERRADA` |
| Tandas y respuestas | PostgreSQL via MCP (`TANDA_PREGUNTAS`, `RESPUESTA_HUMANO`) | Historial completo del diálogo PO ↔ agentes |

El Grafo 2 **lee el GI Borrador directamente desde MCP** al arrancar con `Tool GI { tipoArtefacto: GI_BORRADOR }`. No repite la elicitación — trabaja sobre el documento consolidado para añadir la capa técnica (componentes, ADRs, NFRs).

---

## Diagrama de flujo simplificado

```
INICIO — Feature en estado ELICITANDO — SE_DIAG + SE_COMP en MCP
  │
  ▼
Orquestador lee contexto inicial (MCP Tool Contexto)
  │
  ▼
[RONDA 1..N]
  Despachar 7 workers en paralelo con contexto acumulado
  │
  ▼
  Síntesis de aportes de la ronda
  │
  ▼
  Sub Crítico evalúa completitud del contexto TOTAL
  │
  ├── ítems abiertos ──► generar preguntas dirigidas
  │                         │
  │                         ▼
  │                      Persistir TandaPreguntas (MCP Tool Sesión)
  │                      Escribir InterruptHITL TANDA_PREGUNTAS (MCP)
  │                         │
  │                         ▼
  │                      ⏸ PAUSA — PO ve tanda en portal S3
  │                         │
  │                         ▼
  │                      PO responde → POST /hitl/responder
  │                      Persistir RespuestaHumano (MCP Tool Sesión)
  │                      Grafo reanuda via ainvoke(Command(resume=...))
  │                         │
  │                         └──────────────────────────► nueva RONDA
  │
  └── todo cerrado ──► Sub Crítico propone cierre
                          │
                          ▼
                       Consolidar GI Borrador (MCP Tool GI · GI_BORRADOR)
                          │
                          ▼
                       ⏸ PAUSA — PO revisa GI Borrador en portal S4
                          │
                          ├── PO solicita ajustes ──► incorporar + regenerar GI Borrador
                          │
                          └── PO confirma cierre
                                 │
                                 ▼
                              PATCH ELICITACION_COMPLETADA + giArtefactoId
                              UPDATE sesionelicitacion CERRADA
                              Auto-avance → GI_BORRADOR
                                 │
                                 ▼
                              FIN — Grafo 2 puede iniciar
```

---

## Archivos de referencia

| Archivo | Contenido |
|---|---|
| [`grafo.mmd`](grafo.mmd) | Diagrama flowchart completo con MCP, API, portal y loop de elicitación |
| [`actividad.mmd`](actividad.mmd) | Diagrama de actividad con decisiones y bucles del loop |
| [`secuencia-hitl.mmd`](secuencia-hitl.mmd) | Secuencia detallada de mensajes entre todos los participantes (7 workers + Sub Crítico) |
