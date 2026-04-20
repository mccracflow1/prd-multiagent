# Grafo 4 — Generación de PRD

## Resumen

El Grafo 4 es el **quinto y último grafo del pipeline de especificación**. Su propósito es transformar un lote de Historias de Usuario aprobadas en un **PRD (Product Requirements Document)** en Markdown — el documento de implementación listo para que el equipo de desarrollo construya sin ambigüedades.

**Diferencias clave respecto a los grafos anteriores:**

1. **Invocable N veces por feature.** El LT selecciona 1 o más HU por cada invocación. El grafo puede ejecutarse múltiples veces sobre la misma feature con distintos lotes de HU — un PRD por lote.

2. **Sub Consistencia corre en paralelo con los workers.** Mientras los workers generan las secciones del PRD, el Sub Consistencia detecta simultáneamente duplicaciones, contradicciones y solapamientos con los PRDs ya existentes y con las demás HU del feature — no espera a que los workers terminen.

3. **Sub Redactor corre secuencialmente al final.** Tras workers + Sub Consistencia + Sub Crítico, el Sub Redactor hace el pase de escritura final: coherencia entre secciones, lenguaje preciso, Markdown bien estructurado. Solo después de este pase se presenta el PRD al LT.

4. **El LT tiene tres rutas de feedback:** aprobar, revisión puntual (comentarios por sección) o reconstruir (notas generales para regeneración completa).

5. **El disparo no cambia el estado de la feature.** El LT lanza el grafo via `POST /prds/generar` sin modificar `estadoFlujoFeature`. La feature permanece en `HU_APROBADAS` mientras se generan PRDs. Solo transiciona a `LISTA_PARA_DESARROLLO` cuando el LT confirma manualmente que todas las HU tienen estado `CON_PRD`.

---

## Contexto en el flujo

```
Grafo 3 completo — todas las HU están en estado APROBADA
Feature en estado HU_APROBADAS
   │
   │  LT selecciona 1 o más HU en portal S9 y pulsa "Generar PRD"
   │  Portal → POST /features/{fid}/prds/generar { huIds[] }
   │  API lanza Grafo 4 via BackgroundTasks con thread_id=prdId
   ▼
Grafo 4 — Generación de PRD (puede repetirse N veces)
   │
   │  Orquestador lee HUs seleccionadas, GI Final, ADRs,
   │  todos los PRDs existentes del feature y todas las HUs del feature
   │
   │  Workers generan secciones en paralelo
   │  Sub Consistencia verifica cruces en paralelo con workers
   │
   │  Sub Crítico valida implementabilidad + conflictos resueltos
   │  Sub Redactor pasa final de escritura (secuencial)
   │
   ├─── interrupt HITL (PRD_REVISION) → LT revisa PRD Markdown + mapa de conflictos
   │
   │    Ruta A — APROBADO
   │      PRD guardado · HUs cubiertas → CON_PRD
   │
   │    Ruta B — REVISION_PUNTUAL
   │      Workers de secciones comentadas re-generan
   │      Sub Consistencia re-verifica si aplica
   │      Sub Redactor nuevo pase final → nuevo interrupt PRD_REVISION
   │
   │    Ruta C — RECONSTRUIR
   │      Todos los workers regeneran desde cero con notas del LT
   │      Sub Consistencia re-verifica todo
   │      Sub Redactor nuevo pase final → nuevo interrupt PRD_REVISION
   │
   └─── LT repite el flujo con otro lote de HUs (opcional)

Cuando todas las HUs del feature tienen CON_PRD:
   LT hace PATCH /features/{fid}/estado { LISTA_PARA_DESARROLLO } manualmente
   ▼
LISTA_PARA_DESARROLLO ◄──── Feature lista para el equipo de desarrollo
```

---

## Datos de operación

| Concepto | Valor |
|---|---|
| **Estado de trigger** | `HU_APROBADAS` — feature con todas las HU aprobadas |
| **Disparo** | LT hace `POST /features/{fid}/prds/generar { huIds[] }` — no modifica `estadoFlujoFeature` |
| **Estado de salida de la feature** | `LISTA_PARA_DESARROLLO` — PATCH manual del LT cuando todas las HU tienen `CON_PRD` |
| **Estado de HUs cubiertas** | `CON_PRD` — al aprobar el PRD, las HU del lote pasan a este estado |
| **Actor HITL** | LT (Líder Técnico) |
| **Pantallas del portal** | S9 · HU_APROBADAS (Frame `VxzXZ`) — S10 · PRD VIEWER (Frame `6gdTc`) — S11 · LISTA_PARA_DESARROLLO (Frame `0cs8x`) |
| **Invocaciones por feature** | N (una por cada lote de HU que el LT seleccione) |
| **`thread_id`** | `= prdId` (no featureId — cada PRD tiene su propia ejecución) |
| **Lanzamiento** | `FastAPI BackgroundTasks` → `add_task(lanzar_grafo_4, thread_id=prdId, huIds=[...])` |
| **Reanudación tras HITL** | `LangGraph ainvoke(Command(resume=...))` con `config={thread_id: prdId}` |
| **Persistencia de pausa** | PostgreSQL checkpointer |
| **Tipo de interrupt HITL** | `PRD_REVISION` (único tipo — tres rutas de respuesta del LT) |

---

## Agentes

### Orquestador generación PRD

Coordinador del ciclo de generación. No produce secciones del PRD propias — gestiona el flujo entre workers, Sub Consistencia, Sub Crítico, Sub Redactor e interrupt HITL.

**Responsabilidades:**
- Leer via MCP: HUs seleccionadas, GI Final con ADRs, todos los PRDs existentes del feature y todas las HUs del feature
- Despachar en **paralelo** los 7 workers y el Sub Consistencia al inicio de cada ciclo de generación
- Combinar las secciones de los workers con el mapa de conflictos del Sub Consistencia
- Persistir el mapa de conflictos en el PRD via MCP (`conflictosJson = { detectados, resueltos }`)
- Invocar el Sub Crítico con el PRD ensamblado + mapa de conflictos
- Si Sub Crítico detecta problemas: despachar solo los workers afectados + Sub Consistencia (en paralelo) para resolver
- Si Sub Crítico confirma implementabilidad y sin conflictos: invocar el Sub Redactor (secuencial)
- Persistir el PRD final via MCP Tool PRD (`{ contenidoMarkdown, conflictosJson, estado: EN_REVISION_LT }`)
- Gestionar el interrupt HITL tipo `PRD_REVISION`: presentar PRD al LT, pausar, reanudar con `Command(resume=...)`
- Procesar las tres rutas de feedback del LT:
  - **APROBADO:** marcar InterruptHITL PROCESADO, terminar
  - **REVISION_PUNTUAL:** identificar workers dueños de las secciones comentadas, despachar solo ellos, Sub Redactor nuevo pase, nuevo interrupt
  - **RECONSTRUIR:** despachar todos los workers + Sub Consistencia con notas del LT como contexto adicional, Sub Redactor nuevo pase, nuevo interrupt

---

### Workers IA — ejecución paralela

Los **7 workers** corren en paralelo en cada ciclo de generación. Cada worker lee el contexto acumulado completo desde MCP antes de generar su sección. En revisiones puntuales, solo los workers dueños de secciones comentadas vuelven a correr.

**Principio de sección exclusiva:** cada worker es propietario de su sección del PRD. Ningún worker duplica el contenido de otro. Si el Sub Crítico detecta superposición: señala qué worker debe corregirlo.

---

#### Sub Arquitecto

Perspectiva: consistencia arquitectural del PRD con el GI Final y los ADRs aprobados.

**Acciones exclusivas:**
- Redactar la sección **Consistencia Arquitectural**: verificar que las decisiones técnicas del PRD son coherentes con los ADRs del GI Final; señalar cualquier divergencia
- Redactar la sección **Puntos de Integración**: qué sistemas externos, servicios internos o módulos compartidos la feature impacta o depende; contratos de interfaz con referencias específicas a los componentes del GI Final
- Redactar la sección **Patrones de Diseño Aplicados**: qué patrones específicos (del GI Final o del catálogo del equipo) gobiernan la implementación y por qué
- Redactar la sección **Dependencias entre HU del lote**: qué HU del lote deben implementarse antes de otras y por qué (orden de construcción recomendado)
- Señalar si alguna HU del lote requiere una decisión arquitectural que no está cubierta por los ADRs del GI Final — esto es un ítem abierto para el Sub Crítico

---

#### Sub Backend

Perspectiva: especificación de API, lógica de negocio y acceso a datos.

**Acciones exclusivas:**
- Redactar la sección **API Spec**: para cada endpoint que las HU del lote requieren: método HTTP, path, request schema (campos, tipos, validaciones), response schema (campos, códigos HTTP exitosos y de error), headers requeridos
- Redactar la sección **Lógica de Negocio**: paso a paso de cada regla de dominio que los endpoints implementan — condiciones, ramas, transformaciones, validaciones de negocio — suficiente para implementar sin revisar el GI Final
- Redactar la sección **Casos de Error de Backend**: para cada endpoint: qué condiciones producen cada código de error, qué mensaje devuelve el sistema, cómo el cliente debe manejar ese error
- Redactar la sección **Acceso a Datos**: qué queries o repositorios cada endpoint necesita, consideraciones de transaccionalidad, manejo de concurrencia si aplica
- Incluir referencias explícitas a los criterios Gherkin de las HU del lote en la sección de lógica de negocio

---

#### Sub Frontend

Perspectiva: especificación de componentes UI, flujos de pantalla y gestión de estado en cliente.

**Acciones exclusivas:**
- Redactar la sección **Especificación de Componentes**: para cada componente UI nuevo o modificado: props/inputs, outputs/eventos, estados internos, relaciones con componentes padre/hijo
- Redactar la sección **Flujos de Pantalla**: paso a paso de cada flujo de usuario cubierto por las HU del lote — qué pantalla se muestra, qué acción dispara la transición, qué estado del sistema determina el flujo
- Redactar la sección **Gestión de Estado en Cliente**: qué datos se almacenan en el cliente, en qué store/signal, cuándo se actualizan, cuándo se invalidan
- Redactar la sección **Llamadas a API desde el Cliente**: para cada llamada a la API backend: cuándo se hace, con qué payload, cómo se maneja la respuesta, cómo se manejan los errores
- Redactar la sección **Estados de UI**: loading, error y vacío para cada componente — qué muestra el usuario en cada estado, cómo se recupera

---

#### Sub QA

Perspectiva: criterios de aceptación verificables, escenarios de prueba y definición de Done.

**Acciones exclusivas:**
- Redactar la sección **Criterios de Aceptación por HU**: para cada HU del lote, expandir los criterios Gherkin del Grafo 3 en criterios de aceptación completos con precondiciones explícitas, datos de prueba recomendados y resultado esperado observable
- Redactar la sección **Escenarios de Prueba Adicionales**: escenarios de regresión, flujos negativos complejos y casos borde que no están en los Gherkin de las HU pero que el GI Final implica
- Redactar la sección **Definition of Done**: lista concreta y verificable de condiciones que deben cumplirse para considerar cada HU del lote como completada — incluyendo cobertura de tests, revisión de código, documentación requerida
- Verificar que cada criterio Gherkin del Grafo 3 está representado en el PRD con suficiente detalle para automatizarse
- Señalar cualquier criterio Gherkin del lote que sea demasiado ambiguo para automatizarse — ítem abierto para el Sub Crítico

---

#### Sub UX

Perspectiva: flujos de usuario detallados, wireframes descriptivos y todos los estados de UI.

**Acciones exclusivas:**
- Redactar la sección **Flujos de Usuario Paso a Paso**: para cada flujo cubierto por las HU del lote, describir cada paso desde la perspectiva del usuario — qué ve, qué puede hacer, qué feedback recibe del sistema
- Redactar la sección **Descripción de Wireframes**: descripción textual precisa de cada pantalla o estado de pantalla involucrado — estructura de la página, jerarquía visual, elementos presentes, posición relativa — suficiente para construir sin un diseño visual
- Redactar la sección **Todos los Estados de UI**: para cada componente o pantalla: estado inicial, estado de carga, estado de error (con mensaje legible), estado vacío (con call-to-action), estado de éxito
- Redactar la sección **Accesibilidad**: requisitos de WCAG que aplican a esta feature — navegación por teclado, etiquetas ARIA, contraste mínimo, anuncios de lector de pantalla para cambios de estado
- Validar que los flujos de pantalla de Sub Frontend son coherentes con los flujos de usuario — señalar divergencias al Sub Crítico

---

#### Sub Datos

Perspectiva: esquema de base de datos, migraciones y validaciones de integridad.

**Acciones exclusivas:**
- Redactar la sección **Cambios de Esquema de BD**: para cada tabla nueva o modificada: definición de columnas (nombre, tipo, constraints, valor por defecto), relaciones (FK, cardinalidad), índices requeridos con justificación de rendimiento
- Redactar la sección **Scripts de Migración**: descripción detallada de cada migración necesaria — qué ejecuta, en qué orden, si es reversible, cómo hacer rollback, si requiere migración de datos existentes y cómo
- Redactar la sección **Validaciones de Integridad**: constraints de BD que garantizan la consistencia de los datos — checks, unique constraints, triggers si aplica
- Redactar la sección **Seeds e Inicialización**: datos de referencia que deben insertarse al desplegar la feature — formato, condiciones de idempotencia, orden de inserción
- Señalar incompatibilidades entre el esquema propuesto y los datos existentes en producción — ítem abierto para el Sub Crítico si las hay

---

#### Sub Seguridad

Perspectiva: autenticación, autorización, validaciones de entrada y manejo de datos sensibles.

**Acciones exclusivas:**
- Redactar la sección **Matriz de Autorización**: para cada endpoint del PRD, qué roles tienen acceso, qué condiciones adicionales aplican (ej: dueño del recurso), qué respuesta se devuelve al rechazar
- Redactar la sección **Validaciones de Entrada de Seguridad**: para cada endpoint: campos que requieren sanitización, longitudes máximas, caracteres prohibidos, patrones de validación — suficiente para implementar el middleware/validator
- Redactar la sección **Manejo de Datos Sensibles**: qué datos se consideran sensibles, cómo se cifran en tránsito y en reposo, qué datos no pueden aparecer en logs, cómo se gestiona la expiración
- Redactar la sección **Vectores de Ataque Mitigados**: para los vectores relevantes a esta feature (CSRF, XSS, IDOR, inyección) — qué mecanismo de mitigación se implementa y dónde
- Verificar que los endpoints del Sub Backend tienen los checks de autorización correctos — señalar ausencias al Sub Crítico

---

### Sub Consistencia

**Ejecución:** paralela con los workers en cada ciclo de generación.

El Sub Consistencia es el guardián de la coherencia entre PRDs del mismo feature. Mientras los workers generan el nuevo PRD, el Sub Consistencia lee todos los PRDs ya aprobados y todas las HU del feature (no solo las del lote) para detectar conflictos antes de que el PRD llegue al LT.

**Responsabilidades:**
- Leer **todos los PRDs existentes** del feature aprobados o en revisión (no solo el actual)
- Leer **todas las HU del feature** (no solo las del lote actual) para detectar solapamiento de fronteras
- Producir el **mapa de conflictos** con referencias específicas (qué PRD o qué HU, qué sección, qué campo)

**Tipos de conflicto que detecta:**

| Tipo | Descripción |
|---|---|
| **Duplicación** | Dos PRDs definen la misma funcionalidad, endpoint o comportamiento — riesgo de implementación doble |
| **Contradicción de contratos** | Dos PRDs definen el mismo endpoint con schemas incompatibles, o el mismo campo con tipos distintos |
| **Contradicción de comportamiento** | Dos PRDs definen respuestas distintas para la misma condición de negocio |
| **Solapamiento de fronteras** | Dos HU de distintos PRDs se superponen en el dominio que cubren — riesgo de lógica duplicada |
| **Inconsistencia de datos** | Dos PRDs referencian la misma tabla o entidad con definiciones incompatibles de columnas o relaciones |

**Formato del mapa de conflictos:**
```json
{
  "detectados": [
    {
      "id": "CONF-n",
      "tipo": "DUPLICACION | CONTRADICCION_CONTRATO | CONTRADICCION_COMPORTAMIENTO | SOLAPAMIENTO_FRONTERAS | INCONSISTENCIA_DATOS",
      "descripcion": "string — qué conflicto se detectó",
      "referenciaA": "string — PRD o HU origen",
      "referenciaB": "string — PRD o HU que conflictúa",
      "seccionAfectada": "string — sección del PRD actual impactada",
      "propuestaResolucion": "string — cómo el worker propietario debe resolver"
    }
  ],
  "resueltos": [],
  "excluidos": []
}
```

> Si no hay conflictos: Sub Consistencia declara explícitamente "Sin conflictos detectados con PRDs existentes ni con otras HU del feature." con justificación. El descarte explícito es obligatorio.

---

### Sub Crítico

Actor de control de calidad del ciclo de generación. **No genera secciones del PRD** — evalúa implementabilidad y resolución de conflictos.

**Responsabilidades:**
- Verificar que el PRD ensamblado no contiene ningún TBD, ambigüedad ni interfaz indefinida
- Verificar que **todos los conflictos** del mapa de Sub Consistencia están en estado `resueltos` o `excluidos` — ningún conflicto puede estar `detectado` sin resolución
- Verificar que cada HU del lote tiene cobertura completa en el PRD (todas las secciones relevantes la cubren)
- Bloquear el paso al Sub Redactor mientras exista al menos un ítem abierto
- En cada ciclo: indicar qué workers deben re-ejecutar y qué Sub Consistencia debe re-verificar

**Criterios de completitud del PRD:**

| # | Criterio | Sección propietaria |
|---|---|---|
| 1 | Consistencia arquitectural con ADRs del GI Final — sin divergencias no justificadas | Sub Arquitecto |
| 2 | API Spec completa: todos los endpoints con request/response schemas y códigos de error | Sub Backend |
| 3 | Lógica de negocio cubierta: cada regla del GI Final tiene implementación explícita | Sub Backend |
| 4 | Criterios de aceptación por HU expandidos y verificables | Sub QA |
| 5 | Definition of Done concreto y verificable por HU | Sub QA |
| 6 | Flujos de usuario paso a paso completos | Sub UX |
| 7 | Todos los estados de UI (carga, error, vacío, éxito) descritos | Sub UX / Sub Frontend |
| 8 | Especificación de componentes con props/outputs/estados internos | Sub Frontend |
| 9 | Cambios de esquema y scripts de migración completos | Sub Datos |
| 10 | Matriz de autorización completa por endpoint | Sub Seguridad |
| 11 | Cero conflictos sin resolver en el mapa de Sub Consistencia | Sub Consistencia |
| 12 | Cero TBDs sin responsable y sin plazo en todo el documento | — (siempre) |
| 13 | Cero interfaces indefinidas o secciones ambiguas | — (siempre) |

---

### Sub Redactor

**Ejecución:** secuencial, después de Sub Crítico — solo cuando el Sub Crítico confirma implementabilidad y sin conflictos.

El Sub Redactor es el **último agente** que toca el PRD antes de presentarlo al LT. No añade contenido técnico — su rol es garantizar que el documento sea coherente, preciso y bien estructurado como documento de implementación.

**Acciones exclusivas:**
- Revisar coherencia entre secciones: verificar que lo que describe Sub Backend es consistente con lo que describe Sub Frontend, Sub QA, Sub UX — señalar y corregir discrepancias de terminología o de flujo
- Unificar terminología: un mismo concepto debe tener el mismo nombre en todo el documento
- Revisar la estructura Markdown: encabezados correctos, tablas bien formateadas, listas consistentes, código en bloques de código
- Eliminar redundancias: si dos secciones describen lo mismo, fusionar o eliminar la repetición
- Garantizar que el lenguaje es preciso: ningún párrafo puede tener interpretación ambigua — si lo hay, lo reformula con mayor precisión
- Persistir el PRD final via MCP Tool PRD: `{ contenidoMarkdown, conflictosJson (todos resueltos/excluidos), estado: EN_REVISION_LT }`
- **No puede añadir ni eliminar requisitos técnicos** — solo edita el lenguaje y la estructura

---

## Ciclo de generación — flujo detallado

```
Orquestador lee via MCP:
  — HUs seleccionadas por el LT (lote actual)
  — GI Final completo con ADRs y NFRs
  — Todos los PRDs existentes del feature (para Sub Consistencia)
  — Todas las HUs del feature (para Sub Consistencia)
  │
  ▼
[CICLO DE GENERACIÓN]
  Orquestador despacha en paralelo:
    7 workers → generan secciones del PRD
    Sub Consistencia → lee PRDs existentes + todas las HUs → produce mapa de conflictos
  │
  ▼
  Orquestador combina secciones de workers + mapa de conflictos
  Persiste mapa de conflictos en MCP: UPDATE PRD { conflictosJson = { detectados, resueltos: [] } }
  │
  ▼
  Sub Crítico evalúa PRD ensamblado:
    — Implementabilidad: cero TBD, cero ambigüedades, cero interfaces indefinidas
    — Conflictos: todos los detectados tienen propuesta de resolución
  │
  ├── secciones problemáticas o conflictos sin resolver
  │     Sub Crítico indica workers afectados y qué conflictos Sub Consistencia debe re-verificar
  │     Orquestador despacha solo workers afectados + Sub Consistencia (en paralelo)
  │     └──► nuevo ciclo parcial
  │
  └── implementable y sin conflictos
        Sub Redactor hace pase final (secuencial):
          — revisa coherencia entre secciones
          — unifica terminología
          — corrige estructura Markdown
        Persiste PRD final via MCP Tool PRD { contenidoMarkdown, conflictosJson, estado: EN_REVISION_LT }
        │
        ▼
⏸ PAUSA — interrupt HITL tipo PRD_REVISION
  Portal S10 muestra PRD Markdown completo + mapa de conflictos al LT
        │
  LT revisa el PRD completo
        │
  Ruta A — APROBADO:
    POST /features/{fid}/hitl/responder { interruptId, tipo: APROBACION }
    API marca InterruptHITL RESPONDIDO y PRD APROBADO en MCP
    API hace PATCH HUs del lote a estado CON_PRD en BD
    Grafo termina esta invocación

  Ruta B — REVISION_PUNTUAL:
    POST /features/{fid}/hitl/responder { interruptId, tipo: REVISION_PUNTUAL, comentarios_por_seccion[] }
    API persiste comentarios via MCP Tool Contexto
    API reanuda grafo via ainvoke(Command(resume=comentarios))
    Orquestador identifica workers dueños de secciones comentadas
    Despacha solo esos workers + Sub Consistencia si comentario afecta consistencia (en paralelo)
    Sub Redactor hace nuevo pase final
    Persiste versión actualizada del PRD en MCP
    └──► nuevo interrupt PRD_REVISION

  Ruta C — RECONSTRUIR:
    POST /features/{fid}/hitl/responder { interruptId, tipo: RECONSTRUIR, notas_rebuild }
    API persiste notas de rebuild via MCP Tool Contexto
    API reanuda grafo via ainvoke(Command(resume=notas_rebuild))
    Todos los workers regeneran sus secciones con notas del LT como contexto adicional
    Sub Consistencia re-verifica todo desde cero (en paralelo con workers)
    Sub Redactor hace pase final
    Persiste nueva versión del PRD en MCP
    └──► nuevo interrupt PRD_REVISION
```

---

## Interrupt HITL — canal completo de mensajes

### Tipo: PRD_REVISION (único tipo — tres rutas de respuesta)

```
Sub Redactor finaliza PRD → Orquestador persiste en MCP
    │
    ▼
Orquestador escribe InterruptHITL en MCP:
{ tipo: PRD_REVISION, grafo: GRAFO_4, estado: ESPERANDO_RESPUESTA,
  payloadPregunta: { prdId, contenidoMarkdown, conflictosJson } }
    │
    ▼
MCP persiste InterruptHITL + emite SSE → /mcp/sse/interrupts
    │
    ▼
API Backend hace relay → SSE /features/{fid}/hitl/stream
    │
    ▼
Portal S10 muestra PRD completo + mapa de conflictos al LT
    │
Ruta A — APROBADO:
  Portal → POST /features/{fid}/hitl/responder { interruptId, tipo: APROBACION }
  API marca InterruptHITL RESPONDIDO en MCP
  API PATCH PRD estado=APROBADO en BD
  API PATCH HUs del lote estado=CON_PRD en BD
  API add_task(reanudar_grafo_4, thread_id=prdId, interruptId, aprobacion)
  LangGraph ainvoke(Command(resume={aprobacion}), config={thread_id: prdId})
  → Orquestador marca InterruptHITL PROCESADO en MCP → grafo termina

Ruta B — REVISION_PUNTUAL:
  Portal → POST /features/{fid}/hitl/responder
    { interruptId, tipo: REVISION_PUNTUAL, comentarios_por_seccion: [{seccion, comentario}] }
  API marca InterruptHITL RESPONDIDO en MCP
  API Tool Contexto — persiste comentarios como CONTEXTO_SESION
  API add_task(reanudar_grafo_4, thread_id=prdId, interruptId, comentarios)
  LangGraph ainvoke(Command(resume={comentarios}), config={thread_id: prdId})
  → Workers afectados re-generan → Sub Consistencia re-verifica → Sub Redactor pase final
  → Nuevo InterruptHITL PRD_REVISION

Ruta C — RECONSTRUIR:
  Portal → POST /features/{fid}/hitl/responder
    { interruptId, tipo: RECONSTRUIR, notas_rebuild: "string" }
  API marca InterruptHITL RESPONDIDO en MCP
  API Tool Contexto — persiste notas como contexto adicional
  API add_task(reanudar_grafo_4, thread_id=prdId, interruptId, notas_rebuild)
  LangGraph ainvoke(Command(resume={notas_rebuild}), config={thread_id: prdId})
  → Todos los workers regeneran con notas como contexto → Sub Consistencia desde cero
  → Sub Redactor pase final → Nuevo InterruptHITL PRD_REVISION
```

---

## Transición a LISTA_PARA_DESARROLLO

Esta transición **no la dispara el grafo** — la hace el LT manualmente en el portal S11 cuando todas las HU del feature tienen estado `CON_PRD`.

```
LT verifica en portal S9 que todas las HUs tienen el badge CON_PRD
LT pulsa el botón "Marcar lista para desarrollo" en portal S11
Portal → PATCH /features/{fid}/estado { LISTA_PARA_DESARROLLO }
API valida que todas las HistoriaUsuario.estado = CON_PRD
  — si alguna HU no tiene CON_PRD: HTTP 422 con las HU pendientes
  — si todas CON_PRD: UPDATE estadoFlujo = LISTA_PARA_DESARROLLO en BD
```

---

## Operaciones MCP por grafo

| Tool MCP | Operación | Quién la invoca | Momento |
|---|---|---|---|
| Tool GI | GET GI_FINAL | Orquestador | Inicio del grafo |
| Tool GI | GET GI_FINAL | Cada worker | Antes de generar su sección |
| Tool GI | GET GI_FINAL | Sub Consistencia | Para verificar coherencia con ADRs |
| Tool Plan y HU | GET HISTORIA_USUARIO (lote) | Orquestador | Inicio — HUs seleccionadas |
| Tool Plan y HU | GET HISTORIA_USUARIO (todas) | Orquestador | Inicio — para Sub Consistencia |
| Tool Plan y HU | PUT HISTORIA_USUARIO estado=CON_PRD | API Backend | Tras aprobación del PRD |
| Tool PRD | POST PRD | Orquestador | Primer ciclo — crear PRD inicial |
| Tool PRD | PUT PRD { conflictosJson } | Orquestador | Tras mapa de conflictos de Sub Consistencia |
| Tool PRD | PUT PRD { contenidoMarkdown, estado: EN_REVISION_LT } | Sub Redactor | Tras pase final |
| Tool PRD | GET PRD (todos del feature) | Sub Consistencia | Para detectar conflictos con PRDs previos |
| Tool PRD | GET PRD (todos del feature) | Orquestador | Inicio del grafo |
| Tool Contexto | UPSERT CONTEXTO_SESION | Orquestador | Tras cada ciclo de generación |
| Tool Contexto | UPSERT CONTEXTO_SESION | API Backend | Al persistir comentarios del LT (revisión/rebuild) |
| Tool Contexto | GET CONTEXTO_SESION | Cada worker | Antes de cada ciclo |
| Tool Contexto | GET CONTEXTO_SESION | Sub Consistencia | Para contexto acumulado |
| Tool InterruptHITL | POST InterruptHITL PRD_REVISION | Orquestador | Antes de cada pausa LT |
| Tool InterruptHITL | PUT InterruptHITL RESPONDIDO | API Backend | Al recibir respuesta del LT |
| Tool InterruptHITL | PUT InterruptHITL PROCESADO | Orquestador | Tras aprobación (fin del grafo) |

> **Restricción ACL:** el Grafo 4 solo puede escribir `PRD` e `InterruptHITL` en MCP. No puede escribir `GI_FINAL`, `HISTORIA_USUARIO`, `PLAN_DESARROLLO`, `ADR` ni `NFR`. Las actualizaciones de estado de HU a `CON_PRD` las hace la API Backend directamente en PostgreSQL, no el grafo.
