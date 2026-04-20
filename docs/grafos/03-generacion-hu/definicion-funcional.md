# Grafo 3 — Generación de Historias de Usuario

## Resumen

El Grafo 3 es el **cuarto grafo del pipeline de especificación**. Su propósito es transformar el GI Final aprobado en un conjunto de **Historias de Usuario (HU)** estructuradas en JSON, con criterios de aceptación en formato Gherkin, listas para guiar el desarrollo.

**Diferencia clave respecto a los grafos anteriores:** el **Sub Planificador** corre primero de forma **secuencial** y el PO aprueba el plan antes de que los workers generen historias. Los workers no arrancan hasta que el plan está aprobado — garantizando que las HU generadas son coherentes con los objetivos funcionales y los componentes técnicos acordados.

**Actor HITL:** PO (Product Owner). El PO tiene dos momentos de interacción: aprobar el plan de desarrollo y revisar iterativamente las HU generadas, marcando cada una como `APROBADA` o `EN_ITERACION` con comentario. Solo los workers propietarios de HU marcadas vuelven a correr — el resto no se re-ejecuta.

**Responsabilidad crítica de Sub QA:** cada HU producida por cualquier worker **debe tener mínimo 3 criterios Gherkin** verificables: un escenario `EXITOSO` (flujo feliz), un escenario `ERROR` (fallo relevante) y un escenario `REGLA_NEGOCIO` (validación de una regla de dominio). Sin los 3 criterios completos, la HU no puede aprobarse.

---

## Contexto en el flujo

```
Grafo 2 completo — LT completó DSR checklist
GI Final disponible en MCP (GI_FINAL) con NFRs, ADRs y ComponentesTécnicos
Feature en estado REQ_TECNICOS_APROBADOS
   │
   │  PO pulsa botón "Generar Historias de Usuario" en portal S7
   │  Portal → PATCH /features/{fid}/estado { GENERANDO_HU }
   │  API lanza Grafo 3 via BackgroundTasks con thread_id=featureId
   ▼
Grafo 3 — Generación de HU
   │
   │  Orquestador lee GI Final via MCP
   │  Sub Planificador descompone GI en plan de desarrollo (secuencial)
   │
   ├─── interrupt HITL 1 (PLAN_REVISION) → PO revisa y aprueba plan
   │    ↩ PO solicita ajuste → Sub Planificador refina → nuevo interrupt
   │
   └─── Plan aprobado → workers en paralelo generan HU por dominio
        │
        │  Sub Crítico verifica cobertura y Gherkin tras cada ronda
        │
        ├── Sub Crítico: brechas detectadas → workers relevantes completan
        │
        └── Sub Crítico: cobertura completa → JSON de HU generado
             │
             ├─── interrupt HITL 2 (HU_REVISION) → PO marca APROBADA / EN_ITERACION
             │    ↩ hay EN_ITERACION → workers propietarios refinan → nuevo interrupt
             │
             └─── todas APROBADAS → PO aprueba set final
                    PATCH /features/{fid}/estado { HU_APROBADAS }
                    ▼
             HU_APROBADAS ◄──── Grafo 4 puede iniciar (por lotes de HU que decide el LT)
```

---

## Datos de operación

| Concepto | Valor |
|---|---|
| **Estado de trigger** | `REQ_TECNICOS_APROBADOS` — GI Final aprobado; DSR checklist completo |
| **Disparo de estado** | PO hace `PATCH /features/{fid}/estado { GENERANDO_HU }` desde portal S7 |
| **Estado de salida** | `HU_APROBADAS` — todas las HU con estado `APROBADA` |
| **Actor HITL** | PO (Product Owner) |
| **Pantallas del portal** | S7 · REQ_TECNICOS_APROBADOS (Frame `fwZNY`) — S8 · GENERANDO_HU (Frame `8g0b2`) |
| **Agentes activos** | Orquestador + Sub Planificador + workers activados + Sub Crítico |
| **Workers disponibles** | 7 (Sub Dev Backend, Sub QA, Sub Dev Frontend, Sub UX, Sub Seguridad, Sub DevOps, Sub Datos) |
| **Workers activados** | Subconjunto determinado por el Orquestador según el plan aprobado (mínimo 2: Sub Dev Backend + Sub QA siempre activos) |
| **`thread_id`** | `= featureId` |
| **Lanzamiento** | `FastAPI BackgroundTasks` → `add_task(lanzar_grafo_3, thread_id=featureId)` |
| **Reanudación tras HITL** | `LangGraph ainvoke(Command(resume=...))` con `config={thread_id: featureId}` |
| **Persistencia de pausa** | PostgreSQL checkpointer |
| **Tipos de interrupt HITL** | `PLAN_REVISION` (aprobación del plan) · `HU_REVISION` (revisión iterativa de HU) |

---

## Agentes

### Orquestador generación HU

Coordinador del proceso de generación. No genera HU propias — gestiona el orden de ejecución, la activación de workers, el Sub Crítico y los dos interrupts HITL.

**Responsabilidades:**
- Leer el GI Final completo desde MCP (`Tool GI { tipoArtefacto: GI_FINAL }`)
- Delegar al **Sub Planificador** (secuencial) la descomposición del GI en plan de desarrollo
- Persistir el plan en MCP (`Tool Plan y HU { tipoArtefacto: PLAN_DESARROLLO }`)
- Gestionar el interrupt HITL tipo `PLAN_REVISION`: presentar plan al PO, pausar, reanudar con `Command(resume=...)`
- Tras aprobación del plan: **evaluar qué workers son relevantes** según los componentes del plan y producir el plan de activación
- Persistir el plan de activación en MCP (`Tool Contexto — CONTEXTO_SESION`) para trazabilidad
- Despachar en paralelo **solo los workers activos** en cada ronda con el GI Final + plan aprobado + contexto acumulado
- Invocar el Sub Crítico tras cada ronda, pasándole el plan de activación para que sus criterios se ajusten al alcance real
- Gestionar el interrupt HITL tipo `HU_REVISION`: presentar JSON de HU al PO, pausar, reanudar con respuestas
- Despachar solo los workers cuyos `workerResponsable` coincidan con HU marcadas `EN_ITERACION`
- Persistir HU refinadas via MCP y lanzar nuevo `HU_REVISION` hasta que todas estén `APROBADA`
- Terminar cuando el PO aprueba el set final; API hace `PATCH HU_APROBADAS`

---

## Sub Planificador

**Ejecución:** secuencial, antes de los workers. Nunca corre en paralelo con otros agentes.

El Sub Planificador es el único agente del grafo que produce el **plan de desarrollo**: la estructura que define qué construir, en qué componentes y en qué orden lógico. Sin un plan aprobado por el PO, ningún worker genera HU.

**Acciones exclusivas:**
- Leer el GI Final completo (descripción funcional, componentes técnicos, ADRs, NFRs, ACs) desde MCP
- Descomponer el GI Final en **objetivos funcionales** — qué capacidades entrega la feature al usuario
- Descomponer los objetivos en **componentes de desarrollo** agrupados por dominio (backend, frontend, datos, seguridad, infra)
- Para cada componente: nombre, descripción, dominio (BACKEND | FRONTEND | DATOS | SEGURIDAD | DEVOPS | UX), relación con los componentes técnicos del GI Final, dependencias entre componentes
- Estimar la **secuencia de desarrollo** basada en dependencias: qué debe construirse primero
- Producir el plan en formato estructurado para presentación al PO: lista de objetivos + árbol de componentes por dominio
- **Si el PO solicita ajuste:** incorporar las indicaciones, reescribir el plan y volver a presentarlo
- **No genera HU** — solo produce el plan que los workers usarán para generarlas

---

## Evaluación de relevancia de workers

Tras la aprobación del plan, el Orquestador analiza el plan aprobado y produce un **plan de activación** que indica, para cada worker, si está `ACTIVO` o `EXCLUIDO` con la justificación. Este plan se persiste en MCP como parte del `CONTEXTO_SESION`.

**Sub Dev Backend** y **Sub QA** son siempre activos — toda feature necesita lógica de negocio y todas las HU necesitan criterios Gherkin.

Los restantes 5 workers se activan según las condiciones de la tabla:

| Worker | Condición de activación |
|---|---|
| **Sub Dev Frontend** | El plan incluye componentes de interfaz de usuario: pantallas, formularios, navegación, estados de componentes, interacciones, gestión de estado en el cliente |
| **Sub UX** | El plan incluye flujos de usuario con múltiples pasos, pantallas con estados de error/carga/vacío, requisitos de accesibilidad, o el GI Final tiene criterios de usabilidad explícitos |
| **Sub Seguridad** | El plan incluye endpoints de autenticación o autorización, el GI Final maneja datos sensibles (PII, credenciales, pagos), o hay requisitos de validación de seguridad explícitos |
| **Sub DevOps** | El plan introduce nuevos servicios, cambia la configuración de infraestructura, requiere nuevos pipelines CI/CD, variables de entorno nuevas, o hay requisitos de monitoreo y alertas |
| **Sub Datos** | El plan incluye cambios de esquema de BD, migraciones, seeds de datos de prueba, o el GI Final define entidades nuevas o modificadas que requieren inicialización |

> **Ejemplo:** una feature de ajuste de etiquetas visuales activa Sub Dev Backend (lógica de actualización de estado) y Sub QA (Gherkin para cada cambio de estado). Sub Dev Frontend, Sub UX, Sub Seguridad, Sub DevOps y Sub Datos quedan `EXCLUIDO` con justificación explícita en el plan de activación.

> **Reclasificación durante el loop:** si durante la generación de HU el Sub Crítico o un worker detectan que el alcance real del plan requiere una perspectiva inicialmente excluida, el Orquestador **reactiva** al worker correspondiente, actualiza el plan de activación en MCP y lo incorpora en la siguiente ronda.

---

## Workers IA — ejecución paralela

Solo los workers con estado `ACTIVO` en el plan de activación corren en cada ronda. Cada worker lee el **GI Final, el plan aprobado y el contexto acumulado** desde MCP antes de generar historias.

**Principio de exclusividad:** ningún worker genera HU del dominio de otro. Si el Sub Crítico detecta brechas, solo los workers propietarios de esas brechas vuelven a correr.

**Principio de iteración selectiva:** cuando el PO marca HU como `EN_ITERACION`, solo los workers cuyo `workerResponsable` coincide con esas HU son despachados. Los demás no se re-ejecutan.

**Workers excluidos:** sus criterios de completitud correspondientes se marcan automáticamente como `N/A` en el Sub Crítico. No bloquean el cierre.

---

#### Sub Dev Backend

**Activación:** siempre activo.

Perspectiva: lógica de servidor, endpoints, acceso a datos e integraciones.

**Acciones exclusivas:**
- Generar HU para cada **endpoint de API** que la feature expone: método, contrato de entrada/salida, lógica de negocio, casos de error
- Generar HU para la **lógica de negocio** que no está directamente en un endpoint: cálculos, transformaciones, validaciones de dominio, reglas del GI Final
- Generar HU para la **capa de acceso a datos**: queries, repositorios, transacciones, manejo de concurrencia
- Generar HU para las **integraciones con sistemas externos** que la feature consume o expone: contratos de API third-party, manejo de fallos de integración
- Cada HU incluye `workerResponsable: "Sub Dev Backend"` y los campos estructurados del formato HU
- No genera criterios Gherkin propios — los que incluye son marcadores para que Sub QA los complete

---

#### Sub Dev Frontend

**Activación:** el plan incluye componentes de interfaz de usuario.

Perspectiva: componentes UI, navegación, gestión de estado en cliente e interacciones de usuario.

**Acciones exclusivas:**
- Generar HU para cada **componente de UI** nuevo o modificado: estructura visual, props/inputs, outputs/eventos
- Generar HU para **flujos de navegación**: rutas nuevas, guards de ruta, navegación condicional
- Generar HU para la **gestión de estado en el cliente**: store, signals, servicios de estado — qué se almacena, cuándo se actualiza, cómo se comparte entre componentes
- Generar HU para los **estados de UI**: loading, error, vacío, success — cómo los muestra el componente al usuario
- Generar HU para **interacciones específicas del usuario**: validaciones de formulario en cliente, feedback inmediato, manejo de respuestas de API
- Cada HU incluye `workerResponsable: "Sub Dev Frontend"`

---

#### Sub QA

**Activación:** siempre activo.

Perspectiva: verificabilidad, cobertura de escenarios y criterios de aceptación Gherkin.

**Responsabilidad crítica:** Sub QA es el **propietario exclusivo de los criterios Gherkin**. Todos los criterios de aceptación de todas las HU del grafo son generados o completados por Sub QA, independientemente de qué worker haya generado la HU.

**Acciones exclusivas:**
- Revisar cada HU producida por los otros workers e **incorporar o completar los criterios Gherkin**:
  - `EXITOSO`: flujo feliz — `Dado` (precondición), `Cuando` (acción), `Entonces` (resultado esperado)
  - `ERROR`: escenario de fallo relevante — dato inválido, servicio caído, permiso insuficiente
  - `REGLA_NEGOCIO`: validación de una regla de dominio específica del GI Final
- **Mínimo 3 criterios Gherkin por HU** — si la HU tiene casos borde adicionales relevantes, agregarlos como criterios `ERROR` o `REGLA_NEGOCIO` adicionales
- Verificar que cada criterio Gherkin es **verificable**: el `Entonces` describe un resultado observable y no ambiguo
- Generar HU **propias de QA** para escenarios de prueba que no están cubiertos por las HU de otros workers: casos borde, flujos negativos complejos, escenarios de regresión de reglas del GI Final
- Marcar como `criterioPendiente` cualquier HU que llegue sin criterios Gherkin — nunca aprueba HU incompletas

> **Invariante Gherkin:** toda HU en estado `PENDIENTE_REVISION` que llegue al interrupt HU_REVISION **debe tener exactamente 3 o más criterios Gherkin verificables**. Si Sub QA no puede producirlos porque la HU es ambigua, la marca como `EN_ITERACION` con el comentario al worker propietario.

---

#### Sub UX

**Activación:** el plan incluye flujos de usuario con múltiples pasos, requisitos de accesibilidad, o el GI Final tiene criterios de usabilidad explícitos.

Perspectiva: experiencia de usuario, accesibilidad y estados de interacción.

**Acciones exclusivas:**
- Generar HU para **flujos de usuario completos** paso a paso: qué ve el usuario en cada punto, cómo avanza, cómo retrocede
- Generar HU para **accesibilidad**: navegación por teclado, etiquetas ARIA, contraste de color, lectores de pantalla — vinculadas a los requisitos de WCAG relevantes
- Generar HU para **estados de interacción** específicos de la experiencia: confirmaciones visuales, tooltips, mensajes de ayuda contextual, transiciones
- Generar HU para **manejo de errores desde la perspectiva del usuario**: mensajes de error legibles, sugerencias de corrección, recuperación del flujo
- Validar que las HU de Sub Dev Frontend cubren todos los estados de UI descritos en el GI Final y los flujos del Sub Planificador — señalar huecos
- Cada HU incluye `workerResponsable: "Sub UX"`

---

#### Sub Seguridad

**Activación:** el plan incluye endpoints de autenticación/autorización, manejo de datos sensibles, o el GI Final tiene requisitos de seguridad explícitos.

Perspectiva: autenticación, autorización, validaciones de entrada y manejo de datos sensibles.

**Acciones exclusivas:**
- Generar HU para **autenticación**: flujos de login, logout, refresh de token, expiración de sesión
- Generar HU para **autorización por recurso**: qué roles pueden acceder a qué endpoint o pantalla — incluyendo la HU de rechazo (403)
- Generar HU para **validaciones de entrada de seguridad**: sanitización, longitudes máximas, caracteres prohibidos, injection prevention
- Generar HU para el **manejo seguro de datos sensibles**: cifrado en tránsito, almacenamiento de PII, logs sin credenciales
- Generar HU para **casos de ataque conocidos** relevantes a la feature: CSRF, XSS, replay attacks — con el escenario Gherkin correspondiente
- Verificar que las HU de Sub Dev Backend incluyen los checks de autorización correctos en los endpoints relevantes
- Cada HU incluye `workerResponsable: "Sub Seguridad"`

---

#### Sub DevOps

**Activación:** el plan introduce nuevos servicios, cambios de infra, nuevos pipelines CI/CD, o el GI Final tiene requisitos de monitoreo.

Perspectiva: integración continua, entrega continua, infraestructura y observabilidad.

**Acciones exclusivas:**
- Generar HU para **pipelines CI/CD**: nuevos stages, build steps, tests de integración en pipeline, gates de calidad
- Generar HU para **configuración de infraestructura**: nuevas variables de entorno, secrets, configuración de servicios, ajustes de red
- Generar HU para **monitoreo y alertas**: nuevas métricas, dashboards, umbrales de alerta, SLOs definidos en NFRs del GI Final
- Generar HU para **estrategia de despliegue**: canary, blue-green, rollback automatizado — según lo especificado en el GI Final
- Generar HU para **health checks y readiness probes** de los nuevos componentes
- Cada HU incluye `workerResponsable: "Sub DevOps"`

---

#### Sub Datos

**Activación:** el plan incluye cambios de esquema de BD, migraciones, o el GI Final define entidades nuevas o modificadas.

Perspectiva: modelo de datos, migraciones, integridad y datos de inicialización.

**Acciones exclusivas:**
- Generar HU para **scripts de migración de BD**: creación de tablas, columnas, relaciones, índices — cada migración como una HU propia
- Generar HU para **compatibilidad hacia atrás**: cambios en columnas existentes con datos en producción, estrategia de migración sin downtime
- Generar HU para **seeds y datos de inicialización**: datos de referencia necesarios para que la feature funcione al desplegarse
- Generar HU para **validación de integridad de datos**: constraints, checks, triggers — cómo la BD garantiza la consistencia
- Generar HU para **backups y recuperación** si la feature introduce datos críticos que requieren estrategia de respaldo diferenciada
- Cada HU incluye `workerResponsable: "Sub Datos"`

---

### Sub Crítico

Actor de control de calidad del loop. **No genera HU** — su único rol es verificar que la cobertura del GI Final es completa y que el formato de cada HU es correcto antes de presentarlas al PO.

**Responsabilidades:**
- Revisar el conjunto **total** de HU acumuladas tras cada ronda (no solo las nuevas)
- Verificar que **cada requisito del GI Final** está cubierto por al menos una HU
- Verificar que **cada HU tiene mínimo 3 criterios Gherkin** completos y verificables (EXITOSO + ERROR + REGLA_NEGOCIO)
- Detectar **HU duplicadas** entre workers y señalar cuál eliminar o fusionar
- Verificar el **formato HU**: todos los campos requeridos presentes (`titulo`, `como`, `quiero`, `para`, `criteriosAceptacion`, `componente`, `dependencias`, `workerResponsable`)
- Señalar HU cuyo `Entonces` Gherkin sea ambiguo o no verificable
- **Bloquear el cierre** mientras exista al menos una brecha de cobertura o un criterio Gherkin incompleto

**Criterios de completitud del conjunto de HU** — todos los criterios de workers **activos** deben estar cerrados. Los criterios de workers `EXCLUIDO` se marcan automáticamente como `N/A`:

| # | Criterio | Propietario | Estado si excluido |
|---|---|---|---|
| 1 | Plan aprobado por PO con objetivos y componentes definidos persistido en MCP | Sub Planificador | — (siempre activo) |
| 2 | Cada requisito funcional del GI Final cubierto por al menos una HU de backend | Sub Dev Backend | — (siempre activo) |
| 3 | Cada HU tiene mínimo 3 criterios Gherkin verificables (EXITOSO + ERROR + REGLA_NEGOCIO) | Sub QA | — (siempre activo) |
| 4 | Todos los criterios Gherkin son verificables: ningún `Entonces` ambiguo o subjetivo | Sub QA | — (siempre activo) |
| 5 | HUs de componentes UI cubren estados de carga, error y vacío | Sub Dev Frontend | `N/A` |
| 6 | Flujos de usuario completos, accesibilidad y estados de interacción cubiertos por HU de UX | Sub UX | `N/A` |
| 7 | HUs de autenticación, autorización y validaciones de seguridad incluidas | Sub Seguridad | `N/A` |
| 8 | HUs de pipelines CI/CD, configuración de infra y monitoreo incluidas | Sub DevOps | `N/A` |
| 9 | HUs de migraciones de BD, seeds e integridad de datos incluidas | Sub Datos | `N/A` |
| 10 | Sin HUs duplicadas entre workers — cada HU tiene trazabilidad clara a un componente del plan | — (siempre obligatorio) | — |
| 11 | Formato HU completo: título, como, quiero, para, criteriosAceptacion[], componente, dependencias, workerResponsable | — (siempre obligatorio) | — |

---

## Loop de generación de HU — flujo detallado

```
Orquestador lee GI Final completo via MCP Tool GI
  │
  ▼
Sub Planificador descompone GI en plan de desarrollo (secuencial)
  — objetivos funcionales
  — componentes por dominio con dependencias
  Orquestador persiste plan via MCP Tool Plan y HU { PLAN_DESARROLLO }
  │
  ▼
⏸ PAUSA — interrupt HITL tipo PLAN_REVISION
  Portal S8 muestra plan de desarrollo al PO
  │
  ├── PO solicita ajuste al plan
  │     POST /features/{fid}/hitl/responder { ajustes }
  │     API reanuda Grafo 3 via ainvoke(Command(resume=ajustes))
  │     Sub Planificador refina plan con indicaciones del PO
  │     Orquestador actualiza plan en MCP
  │     └──► nuevo interrupt PLAN_REVISION
  │
  └── PO aprueba plan
        API marca plan como aprobadoPor=PO en MCP
        API reanuda Grafo 3 via ainvoke(Command(resume=plan_aprobado))
        │
        ▼
      Orquestador evalúa plan aprobado → produce plan de activación de workers
      Persiste plan de activación en MCP (CONTEXTO_SESION)
        │
        ▼
[RONDA N — generación de HU]
  Orquestador despacha en paralelo solo los workers ACTIVOS
  Cada worker lee GI Final + plan aprobado + contexto acumulado via MCP
  Genera HU para su dominio sin límite de cantidad
  Sub QA incorpora y completa criterios Gherkin en cada HU
        │
        ▼
  Sub Crítico verifica cobertura total y completitud Gherkin
  (solo criterios de workers ACTIVOS; criterios de EXCLUIDOS son N/A)
        │
        ├── brechas de cobertura o Gherkin incompletos
        │     Sub Crítico señala qué requisitos y qué HU
        │     Orquestador despacha solo los workers propietarios de esas brechas
        │     └──► nueva ronda parcial
        │
        └── cobertura completa y Gherkin completos
              Orquestador persiste JSON completo de HU via MCP Tool Plan y HU
              (payload incluye criteriosAceptacion: CriterioGherkin[] por HU)
                │
                ▼
⏸ PAUSA — interrupt HITL tipo HU_REVISION
  Portal S8 muestra lista interactiva de HU al PO
        │
  PO marca cada HU: APROBADA o EN_ITERACION con comentario
  (comentario es el input que recibe el worker propietario)
  Portal → POST /features/{fid}/hitl/responder { revisiones[] }
  API persiste comentarios del PO por HU en MCP
  API reanuda Grafo 3 via ainvoke(Command(resume=revisiones))
        │
        ├── hay HU marcadas EN_ITERACION
        │     Orquestador despacha solo los workers con workerResponsable = HU marcada
        │     Worker refina HU usando comentario del PO como guía
        │     Sub QA re-genera o actualiza Gherkin de HU refinadas
        │     Orquestador persiste versión actualizada en MCP
        │     └──► nuevo interrupt HU_REVISION con todas las HU (aprobadas + refinadas)
        │
        └── todas las HU aprobadas
              Orquestador escribe InterruptHITL tipo HU_SET_LISTO via MCP
              SSE notifica portal → PO aprueba set final
              PO → POST /hitl/responder { set_aprobado: true }
              API → PATCH /features/{fid}/estado { HU_APROBADAS }
              API → UPDATE estadoFlujo=HU_APROBADAS en BD
```

---

## Interrupt HITL — canal completo de mensajes

### Tipo 1: PLAN_REVISION (aprobación del plan)

```
Sub Planificador produce plan → Orquestador persiste en MCP
    │
    ▼
Orquestador escribe InterruptHITL en MCP:
{ tipo: PLAN_REVISION, grafo: GRAFO_3, estado: ESPERANDO_RESPUESTA,
  payloadPregunta: { planId, objetivos[], componentes[] } }
    │
    ▼
MCP persiste InterruptHITL + emite SSE → /mcp/sse/interrupts
    │
    ▼
API Backend hace relay → SSE /features/{fid}/hitl/stream
    │
    ▼
Portal S8 muestra plan de desarrollo al PO
    │
    ▼  (PO revisa)
Ruta A — PO solicita ajuste:
  Portal → POST /features/{fid}/hitl/responder { interruptId, ajuste: "..." }
  API marca InterruptHITL RESPONDIDO en MCP
  API add_task(reanudar_grafo_3, thread_id=featureId, interruptId, ajuste)
  LangGraph ainvoke(Command(resume={ajuste}), config={thread_id: featureId})
  → Sub Planificador refina plan → nuevo PLAN_REVISION interrupt

Ruta B — PO aprueba plan:
  Portal → POST /features/{fid}/hitl/responder { interruptId, plan_aprobado: true }
  API marca InterruptHITL RESPONDIDO en MCP
  API Tool PLAN_HU — marcar PlanDesarrollo.aprobadoPor = PO
  API add_task(reanudar_grafo_3, thread_id=featureId, interruptId, plan_aprobado)
  LangGraph ainvoke(Command(resume={plan_aprobado: true}), config={thread_id: featureId})
  → Orquestador activa workers → comienza generación de HU
```

### Tipo 2: HU_REVISION (revisión iterativa de HU)

```
Workers generan HU + Sub QA completa Gherkin + Sub Crítico confirma cobertura
    │
    ▼
Orquestador persiste JSON de HU via MCP Tool Plan y HU
Orquestador escribe InterruptHITL en MCP:
{ tipo: HU_REVISION, grafo: GRAFO_3, estado: ESPERANDO_RESPUESTA,
  payloadPregunta: { huIds: [...], totalPendientes: N } }
    │
    ▼
MCP persiste InterruptHITL + emite SSE → /mcp/sse/interrupts
    │
    ▼
API Backend hace relay → SSE /features/{fid}/hitl/stream
    │
    ▼
Portal S8 muestra lista interactiva de HU al PO con estado PENDIENTE_REVISION
PO marca cada HU: APROBADA o EN_ITERACION con comentario
  (via PATCH /historias/{hid} en la API REST — no en MCP directamente)
    │
    ▼  (PO termina revisión)
Portal → POST /features/{fid}/hitl/responder { interruptId, revisiones[]{huId, estado, comentario} }
    │
    ▼
API marca InterruptHITL RESPONDIDO en MCP
API add_task(reanudar_grafo_3, thread_id=featureId, interruptId, revisiones)
LangGraph ainvoke(Command(resume={revisiones}), config={thread_id: featureId})
    │
    ├── hay EN_ITERACION → workers propietarios refinan → nuevo HU_REVISION
    │
    └── todas APROBADAS:
          Orquestador escribe InterruptHITL tipo HU_SET_LISTO
          SSE notifica → PO aprueba set final
          Portal → POST /hitl/responder { set_aprobado: true }
          API PATCH estadoFlujo = HU_APROBADAS
```

---

## Operaciones MCP por grafo

| Tool MCP | Operación | Quién la invoca | Momento |
|---|---|---|---|
| Tool GI | GET GI_FINAL | Orquestador | Inicio del grafo |
| Tool GI | GET GI_FINAL | Sub Planificador | Antes de descomponer el plan |
| Tool GI | GET GI_FINAL | Cada worker | Antes de cada ronda |
| Tool GI | GET GI_FINAL | Sub Crítico | Para verificar cobertura |
| Tool Plan y HU | POST PLAN_DESARROLLO | Orquestador | Tras plan del Sub Planificador |
| Tool Plan y HU | PUT PLAN_DESARROLLO | Orquestador | Tras ajuste del Sub Planificador |
| Tool Plan y HU | PUT PLAN_DESARROLLO | Orquestador | Tras aprobación del PO (aprobadoPor=PO) |
| Tool Plan y HU | POST HISTORIA_USUARIO (batch) | Orquestador | Tras cobertura completa validada por Sub Crítico |
| Tool Plan y HU | PUT HISTORIA_USUARIO (batch refinado) | Orquestador | Tras refinamiento de HU en iteración |
| Tool Plan y HU | GET HISTORIA_USUARIO | Orquestador | Para saber qué HU están EN_ITERACION |
| Tool Contexto | UPSERT CONTEXTO_SESION | Orquestador | Tras plan de activación de workers |
| Tool Contexto | UPSERT CONTEXTO_SESION | Orquestador | Tras síntesis de cada ronda |
| Tool Contexto | GET CONTEXTO_SESION | Cada worker | Antes de cada ronda |
| Tool Contexto | GET CONTEXTO_SESION | Sub Crítico | Para verificar cobertura acumulada |
| Tool InterruptHITL | POST InterruptHITL PLAN_REVISION | Orquestador | Antes de cada pausa de plan |
| Tool InterruptHITL | POST InterruptHITL HU_REVISION | Orquestador | Antes de cada pausa de revisión de HU |
| Tool InterruptHITL | POST InterruptHITL HU_SET_LISTO | Orquestador | Cuando todas las HU están APROBADA |
| Tool InterruptHITL | PUT InterruptHITL RESPONDIDO | API Backend | Al recibir respuesta del PO |

> **Restricción ACL:** el Grafo 3 solo puede escribir `PLAN_DESARROLLO`, `HISTORIA_USUARIO` e `InterruptHITL` en MCP. Cualquier intento de escribir `GI_FINAL`, `ADR`, `NFR` u otros tipos es rechazado por el Gobierno MCP con error 403.

> **Escritura de HU:** la API REST puede hacer `PATCH /historias/{hid}` directamente en PostgreSQL (para estado `APROBADA`/`EN_ITERACION` y comentario del PO). Esta es la única operación del canal de aplicación sobre entidades HU. La lectura por el grafo para saber qué HU refinar siempre es via MCP Tool Plan y HU.
