# Feature Specification: Grafo 0 — Diagnóstico y Comprensión con WebSocket

**Feature Branch**: `002-grafo0-diagnostico-ws`  
**Created**: 2026-04-22  
**Status**: Draft  
**Input**: Implementar el Grafo 0 (Diagnóstico y Comprensión) con LangGraph dentro de `grafo_0_diagnostico/`, incluyendo un WebSocket con FastAPI que retorne toda la comunicación con el grafo en tiempo real, siguiendo las definiciones en `docs/grafos/00-diagnostico/`.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Inicio del diagnóstico de una feature (Priority: P1)

El Product Owner (PO) acaba de registrar una idea de feature en el portal (pantalla S1). El sistema transiciona la feature al estado `DIAGNOSTICANDO` y el grafo arranca automáticamente. El PO accede a la pantalla S2 y recibe en tiempo real el resultado del análisis de diagnóstico: vacíos de información, supuestos implícitos, contradicciones detectadas y evaluación de alcance.

**Why this priority**: Es el punto de entrada del pipeline completo. Sin el inicio correcto del grafo y la entrega en tiempo real del diagnóstico, ningún flujo posterior puede ejecutarse.

**Independent Test**: Se puede probar de forma aislada creando una feature en estado `DIAGNOSTICANDO`, conectando un cliente WebSocket al endpoint del grafo, y verificando que se reciben los eventos de diagnóstico (`SE_DIAG`) antes de cualquier pausa HITL.

**Acceptance Scenarios**:

1. **Given** una feature existe en estado `DIAGNOSTICANDO` con título y descripción válidos de software, **When** el grafo arranca y el cliente WebSocket está conectado, **Then** el cliente recibe eventos de progreso en tiempo real que incluyen el resultado estructurado del diagnóstico (vacíos, supuestos, contradicciones, evaluación de alcance).

2. **Given** el título o descripción de la feature no constituyen una idea reconocible de software (texto vacío, saludo, contenido sin significado), **When** el grafo intenta procesar el payload, **Then** el grafo emite un evento `CONTENIDO_INVALIDO` vía WebSocket sin generar ningún artefacto, y el estado de la feature permanece en `DIAGNOSTICANDO`.

3. **Given** el PO ha enviado 3 reformulaciones consecutivas de una idea inválida, **When** el grafo evalúa la tercera reformulación como inválida, **Then** el grafo termina automáticamente sin escribir artefactos, emite un evento de cierre por límite de intentos, y la feature queda en `DIAGNOSTICANDO` para edición posterior.

---

### User Story 2 — Revisión iterativa del diagnóstico por el PO (Priority: P1)

El PO recibe el diagnóstico inicial en pantalla S2 y puede enviarlo correcciones al grafo. El grafo incorpora esas correcciones y vuelve a presentar el diagnóstico actualizado, en un bucle que continúa hasta que el PO confirme el diagnóstico sin correcciones.

**Why this priority**: El mecanismo HITL (Human-In-The-Loop) de corrección iterativa es central al valor del sistema — garantiza que el diagnóstico refleja fielmente la intención del PO antes de avanzar.

**Independent Test**: Puede probarse simulando un interrupt `DIAGNOSTICO_REVISION`, enviando una respuesta de tipo `CORRECCION` vía el endpoint de respuesta, y verificando que el grafo reanuda, incorpora los cambios, y emite un nuevo evento de diagnóstico actualizado por WebSocket.

**Acceptance Scenarios**:

1. **Given** el grafo pausó en el interrupt `DIAGNOSTICO_REVISION` y el cliente WebSocket está conectado, **When** el PO envía correcciones al diagnóstico, **Then** el grafo reanuda, actualiza el artefacto `SE_DIAG` en MCP con las correcciones incorporadas, y emite el diagnóstico actualizado vía WebSocket.

2. **Given** el grafo está pausado en `DIAGNOSTICO_REVISION`, **When** el PO confirma el diagnóstico sin correcciones, **Then** el grafo avanza automáticamente a la Fase 1 (comprensión) sin volver a emitir el diagnóstico, y el cliente WebSocket recibe un evento indicando el inicio de la Fase 1.

3. **Given** el grafo está pausado en `DIAGNOSTICO_REVISION`, **When** llega un mensaje irrelevante (saludo, pregunta no relacionada), **Then** el grafo no modifica ningún artefacto, no actualiza el estado del interrupt, y responde al cliente recordando la acción pendiente.

---

### User Story 3 — Elaboración y aprobación de la comprensión (Priority: P1)

Tras confirmar el diagnóstico, el grafo elabora automáticamente la comprensión completa de la feature (qué se construye, objetivo de negocio, valor entregado, alcance definitivo, dependencias). El PO la revisa en S2 y puede enviar correcciones o aprobarla. Al aprobarla, el sistema transiciona la feature a `ELICITANDO` y finaliza el grafo.

**Why this priority**: La comprensión aprobada es el contrato de entrada para el Grafo 1. Sin este artefacto validado por el PO, la elicitación no puede comenzar con base sólida.

**Independent Test**: Puede probarse de forma aislada iniciando el grafo con un payload de diagnóstico ya confirmado (usando el checkpointer de LangGraph para saltar Fase 0), y verificando que se emite la comprensión correctamente por WebSocket y que la transición a `ELICITANDO` se señaliza al API backend.

**Acceptance Scenarios**:

1. **Given** el PO confirmó el diagnóstico y el grafo avanzó a Fase 1, **When** el grafo elabora la comprensión, **Then** el cliente WebSocket recibe un artefacto `SE_COMP` estructurado con las cinco dimensiones: qué se construye, objetivo de negocio, valor entregado, alcance definitivo (incluye y excluye), y dependencias conocidas.

2. **Given** el grafo pausó en `COMPRENSION_REVISION`, **When** el PO envía correcciones a la comprensión, **Then** el grafo reanuda, actualiza el artefacto `SE_COMP` en MCP, y emite la comprensión actualizada vía WebSocket.

3. **Given** el grafo pausó en `COMPRENSION_REVISION`, **When** el PO aprueba la comprensión, **Then** el grafo señaliza el cambio de estado a `ELICITANDO` al API backend usando el service token, el Grafo 0 termina, y el cliente WebSocket recibe un evento de cierre indicando que el Grafo 1 puede iniciar.

---

### User Story 4 — Comunicación en tiempo real vía WebSocket (Priority: P2)

El cliente (portal) mantiene una conexión WebSocket activa con el backend del grafo durante toda la ejecución del Grafo 0. Todos los eventos del grafo (inicio, progreso, interrupts HITL, actualizaciones, cierre) se entregan por este canal en tiempo real, sin polling.

**Why this priority**: El WebSocket es el canal de comunicación que hace observable la ejecución del grafo. Sin él, el portal no puede mostrar el diagnóstico ni la comprensión al PO en tiempo real. Es un requisito de arquitectura que habilita los demás flujos.

**Independent Test**: Puede probarse de forma aislada usando un cliente WebSocket de prueba (ej. `websocat` o un script), conectándose al endpoint del grafo, disparando la ejecución y verificando que se reciben todos los tipos de evento definidos en el protocolo.

**Acceptance Scenarios**:

1. **Given** el grafo aún no ha iniciado, **When** un cliente establece una conexión WebSocket al endpoint del grafo para una `featureId` específica, **Then** la conexión se establece correctamente y el servidor acepta la suscripción.

2. **Given** una conexión WebSocket está activa, **When** el grafo emite cualquier evento (progreso, interrupt HITL, cierre), **Then** el evento llega al cliente en menos de 2 segundos desde que fue generado, en formato estructurado con tipo de evento e identificadores.

3. **Given** una conexión WebSocket se interrumpe inesperadamente mientras el grafo está pausado en un interrupt HITL, **When** el cliente reconecta al mismo endpoint con la misma `featureId`, **Then** el servidor acepta la nueva conexión y empuja inmediatamente el interrupt HITL activo (incluyendo su contenido completo) al cliente reconectado, sin necesidad de que el cliente solicite el estado explícitamente.

---

### User Story 5 — Consulta de ADRs globales y de proyecto al iniciar (Priority: P2)

Al arrancar, el grafo consulta la Biblioteca de Decisiones (ADRs) de alcance `GLOBAL` y `PROYECTO` desde MCP (solo lectura), y usa esa información para enriquecer el diagnóstico, detectando si la idea contradice o repite estándares ya documentados.

**Why this priority**: Sin este contexto, el diagnóstico sería ciego a las decisiones técnicas y de arquitectura previas del equipo, generando recomendaciones inconsistentes con los estándares existentes.

**Independent Test**: Puede probarse cargando ADRs de prueba en MCP antes de iniciar el grafo, y verificando que el artefacto `SE_DIAG` resultante referencia o menciona conflictos con esos ADRs cuando los hay.

**Acceptance Scenarios**:

1. **Given** existen ADRs en estado `APROBADO` o `VIGENTE` de alcance `GLOBAL` o del proyecto específico en MCP, **When** el grafo inicia su ejecución, **Then** el grafo consulta esos ADRs antes de generar el diagnóstico, y el diagnóstico identifica explícitamente cualquier conflicto o solapamiento con los estándares existentes.

2. **Given** el grafo ha leído los ADRs al inicio, **When** genera el diagnóstico, **Then** el grafo no escribe ningún ADR nuevo ni modifica los existentes — la operación es estrictamente de lectura.

---

### Edge Cases

- ¿Qué ocurre si la conexión WebSocket cae mientras el grafo está ejecutando análisis (no en pausa HITL)?
- ¿Cómo se comporta el grafo si MCP no responde durante la persistencia de `SE_DIAG` o `SE_COMP`?
- ¿Qué sucede si el grafo recibe simultáneamente dos respuestas de HITL para el mismo interrupt? La primera respuesta recibida marca el interrupt como `RESPONDIDO` y reanuda el grafo; cualquier respuesta posterior para el mismo `interruptId` es descartada y el sistema emite un evento `RESPUESTA_DUPLICADA_IGNORADA` por WebSocket al cliente tardío.
- ¿Qué pasa si el PO corrige la idea original en Fase 0 (cambia título o descripción)? El artefacto `SE_DIAG` debe reflejar el contenido corregido y el API debe actualizar la feature en base de datos.
- ¿Qué ocurre si el PostgreSQL checkpointer no puede persistir el estado del grafo antes de una pausa HITL?
- ¿Qué pasa si el service token es inválido o ha expirado cuando el grafo intenta señalizar `ELICITANDO`?
- ¿Cómo se comporta el sistema si dos clientes WebSocket se conectan simultáneamente para la misma `featureId`?
- Si el modelo de lenguaje falla durante la generación de `SE_DIAG` o `SE_COMP`: el sistema reintenta hasta 3 veces con backoff; si persiste, emite `GRAFO_ERROR` por WebSocket, termina el grafo, y la feature queda en `DIAGNOSTICANDO` para re-trigger manual.

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema DEBE lanzar el Grafo 0 como tarea en segundo plano cuando una feature transiciona al estado `DIAGNOSTICANDO`, usando `featureId` como identificador único de hilo de ejecución.

- **FR-002**: El sistema DEBE exponer un endpoint WebSocket por `featureId` que permita a clientes suscribirse a todos los eventos del Grafo 0 en tiempo real (inicio, progreso, interrupts HITL, actualizaciones de artefactos, cierre). El endpoint no requiere autenticación — el `featureId` en la URL actúa como identificador de acceso. El WebSocket opera dentro del perímetro de red interno del sistema; la seguridad de acceso es responsabilidad de la capa de red y del API gateway que expone el portal.

- **FR-003**: El grafo DEBE leer el payload completo de la idea (`tituloIdea`, `descripcionIdea`, `proyectoId`, `ltResponsableId`) desde MCP Tool Contexto como primera acción al iniciar.

- **FR-004**: El grafo DEBE consultar ADRs de alcance `GLOBAL` y `PROYECTO` con estado `APROBADO` o `VIGENTE` vía MCP Tool ADR (solo lectura) antes de generar el diagnóstico, para informar el análisis con decisiones previas del equipo.

- **FR-005**: El grafo DEBE validar el contenido del payload antes de iniciar la Fase 0. Si el contenido no es una idea reconocible de software, DEBE emitir un interrupt `CONTENIDO_INVALIDO` sin generar artefactos de diagnóstico.

- **FR-006**: Ante 3 reformulaciones consecutivas de contenido inválido por parte del PO, el grafo DEBE terminar automáticamente sin escribir ningún artefacto y sin señalizar transición de estado.

- **FR-007**: En Fase 0, el grafo DEBE producir un artefacto `SE_DIAG` estructurado con cuatro dimensiones: vacíos de información, supuestos implícitos, contradicciones detectadas, y evaluación de alcance (feature / épico / tarea). Este artefacto DEBE persistirse en MCP via Tool Sesión.

- **FR-008**: El grafo DEBE emitir un interrupt `DIAGNOSTICO_REVISION` vía MCP Tool InterruptHITL al completar el análisis de Fase 0, pausando la ejecución en espera de respuesta del PO.

- **FR-009**: El grafo DEBE admitir un bucle de correcciones en Fase 0: si el PO envía tipo `CORRECCION`, el grafo DEBE actualizar `SE_DIAG` con las correcciones incorporadas y emitir un nuevo interrupt `DIAGNOSTICO_REVISION`. El bucle termina cuando el PO envía tipo `CONFIRMACION`.

- **FR-010**: En Fase 1, el grafo DEBE producir un artefacto `SE_COMP` estructurado con cinco dimensiones: qué se construye, objetivo de negocio, valor entregado, alcance definitivo (incluye y excluye explícitamente), y dependencias conocidas. Este artefacto DEBE persistirse en MCP via Tool Sesión.

- **FR-011**: El grafo DEBE emitir un interrupt `COMPRENSION_REVISION` vía MCP Tool InterruptHITL al completar Fase 1, pausando la ejecución en espera de aprobación del PO.

- **FR-012**: El grafo DEBE admitir un bucle de correcciones en Fase 1: si el PO envía tipo `CORRECCION`, el grafo DEBE actualizar `SE_COMP` e emitir un nuevo interrupt `COMPRENSION_REVISION`. El bucle termina cuando el PO envía tipo `APROBACION`.

- **FR-013**: Al recibir `APROBACION` en Fase 1, el grafo DEBE señalizar la transición de estado a `ELICITANDO` al API backend mediante una llamada HTTP interna con `X-Service-Token`, y luego terminar.

- **FR-014**: El grafo DEBE ignorar mensajes irrelevantes durante pausas HITL (saludos, preguntas fuera de contexto) sin modificar artefactos ni estados, respondiendo al cliente con un recordatorio de la acción pendiente.

- **FR-015**: El sistema DEBE proporcionar un endpoint para que el portal entregue las respuestas del PO a los interrupts HITL (`tipo: CORRECCION`, `CONFIRMACION`, `APROBACION`, `ABANDONO`), y al recibirlas, reanudar el grafo usando el mecanismo de reanudación de LangGraph con el identificador de hilo.

- **FR-016**: El grafo DEBE operar exclusivamente con las herramientas MCP autorizadas para Grafo 0: Tool Contexto (lectura), Tool ADR (solo lectura), Tool Sesión (escritura de `SE_DIAG` y `SE_COMP`), Tool InterruptHITL (escritura y lectura de interrupts). Ningún otro tipo de artefacto puede ser escrito.

- **FR-017**: El estado de pausa del grafo entre interrupts HITL DEBE persistirse en PostgreSQL vía checkpointer, de modo que una reanudación posterior recupere exactamente el estado en que el grafo quedó pausado.

- **FR-018**: El sistema DEBE emitir el diagnóstico actualizado (con correcciones del PO incorporadas) por WebSocket cada vez que el artefacto `SE_DIAG` sea actualizado, de modo que el portal siempre muestre la versión más reciente al PO.

- **FR-019**: El sistema DEBE emitir la comprensión actualizada por WebSocket cada vez que el artefacto `SE_COMP` sea actualizado.

- **FR-020**: Si el PO corrige la idea original (título o descripción) en Fase 0, el grafo DEBE almacenar los valores actualizados en el estado del grafo (`titulo_idea_actualizado`, `descripcion_idea_actualizada`). Al terminar la ejecución exitosa (nodo `señalizar_elicitando`), el grafo DEBE llamar a `PATCH /internal/features/{fid}/idea` con `X-Service-Token` para persistir esos cambios en base de datos. Este endpoint es el equivalente interno del `PATCH /features/{fid}` de usuario — el grafo NUNCA llama al endpoint público de usuario. Si ambos campos son `None` (el PO no modificó la idea), no se realiza ninguna llamada PATCH.

- **FR-021**: Si el análisis de la idea (Fase 0) o la elaboración de la comprensión (Fase 1) falla por error del modelo de lenguaje, el sistema DEBE reintentar la operación hasta 3 veces con espera incremental entre intentos. Si el fallo persiste tras los 3 reintentos, el sistema DEBE emitir un evento `GRAFO_ERROR` vía WebSocket indicando la causa, terminar el grafo, y dejar la feature en estado `DIAGNOSTICANDO` para que el PO pueda re-disparar el análisis manualmente desde el portal.

- **FR-022**: El sistema DEBE registrar trazabilidad completa de la ejecución del Grafo 0, incluyendo: (a) logs estructurados por cada evento significativo del grafo (`INICIADO`, `PAUSA_HITL`, `REANUDADO`, `ERROR`, `COMPLETADO`) con `featureId`, `fase`, `tipo_evento` y `timestamp`; (b) métricas de duración por fase, número de iteraciones HITL por feature, conteo de reintentos LLM y tasa de error; (c) trazas distribuidas que cubran cada llamada al modelo de lenguaje, cada operación MCP y cada mensaje WebSocket emitido, desde el inicio hasta el cierre del grafo.

- **FR-023**: Al aceptar cualquier conexión WebSocket para una `featureId` dada, el servidor DEBE empujar inmediatamente el interrupt HITL activo (si existe) para esa feature, incluyendo su contenido completo. Este comportamiento aplica tanto a la conexión inicial como a reconexiones — el cliente no necesita distinguir entre ambos casos ni solicitar el estado explícitamente.

- **FR-024**: Si el sistema recibe más de una respuesta para el mismo `interruptId` HITL, DEBE aplicar política de primera-en-llegar-gana: la primera respuesta recibida marca el interrupt como `RESPONDIDO` y reanuda el grafo. Cualquier respuesta posterior para ese mismo `interruptId` DEBE ser descartada, y el sistema DEBE emitir un evento `RESPUESTA_DUPLICADA_IGNORADA` por WebSocket al cliente que envió la respuesta tardía, sin modificar el estado del interrupt ni del grafo.

### Key Entities

- **Feature**: Registro central del pipeline. Tiene `featureId`, `tituloIdea`, `descripcionIdea`, `proyectoId`, `ltResponsableId`, `estadoFlujoFeature`. El Grafo 0 la recibe en estado `DIAGNOSTICANDO` y la deja en `ELICITANDO` al terminar.

- **ArtefactoMemoriaAgente (SE_DIAG)**: Diagnóstico producido por el Orquestador en Fase 0. Contiene: `vacios_detectados[]`, `supuestos_implicitos[]`, `contradicciones_detectadas[]`, `evaluacion_alcance` (tipo: FEATURE/EPICO/TAREA, justificación, recomendación), `correcciones_po`. Persiste en MCP gobernado.

- **ArtefactoMemoriaAgente (SE_COMP)**: Comprensión completa producida en Fase 1. Contiene: `que_se_va_a_construir`, `objetivo_negocio`, `valor_entregado`, `alcance` (incluye y excluye), `fuera_de_alcance`, `dependencias_conocidas[]`, `correcciones_po`. Persiste en MCP gobernado.

- **InterruptHITL**: Registro de pausa del grafo para interacción humana. Tiene: `tipo` (CONTENIDO_INVALIDO, DIAGNOSTICO_REVISION, COMPRENSION_REVISION), `grafo` (GRAFO_0), `estado` (ESPERANDO_RESPUESTA, RESPONDIDO, PROCESADO), `payload`. Persiste en MCP y emite evento WebSocket al portal (no SSE — ver DEV-G0-01 en `plan.md`).

- **ADR (Registro de Decisión de Arquitectura)**: Documento de decisión técnica o de implementación. El Grafo 0 solo los lee, nunca los escribe. Filtro: `alcance IN (GLOBAL, PROYECTO)` y `estado IN (APROBADO, VIGENTE)`.

- **Evento WebSocket**: Mensaje enviado por el servidor al cliente durante la ejecución del grafo. Tiene al menos: `tipo_evento`, `featureId`, `timestamp`, `payload`. Tipos definidos: `GRAFO_INICIADO`, `ANALIZANDO`, `DIAGNOSTICO_LISTO`, `INTERRUPT_HITL`, `DIAGNOSTICO_ACTUALIZADO`, `COMPRENSION_LISTA`, `COMPRENSION_ACTUALIZADA`, `GRAFO_COMPLETADO`, `GRAFO_TERMINADO_SIN_ARTEFACTOS`, `CONTENIDO_INVALIDO`, `GRAFO_ERROR`, `RESPUESTA_DUPLICADA_IGNORADA`.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: El PO recibe el diagnóstico inicial en pantalla S2 en menos de 30 segundos desde que el sistema transiciona la feature a `DIAGNOSTICANDO`, sin necesidad de recargar la página.

- **SC-002**: El ciclo completo de corrección iterativa del diagnóstico (PO envía corrección → grafo actualiza → PO ve resultado) toma menos de 15 segundos por iteración.

- **SC-003**: El ciclo completo de corrección iterativa de la comprensión (PO envía corrección → grafo actualiza → PO ve resultado) toma menos de 15 segundos por iteración.

- **SC-004**: El 100% de los eventos de progreso del grafo (inicio, análisis, interrupts, actualizaciones, cierre) se entregan al cliente vía WebSocket — no hay pérdida de eventos bajo condiciones normales de red.

- **SC-005**: El grafo soporta al menos 10 features en estado `DIAGNOSTICANDO` simultáneamente, cada una con su propia conexión WebSocket, sin que una feature afecte la ejecución de otra.

- **SC-006**: Tras un corte de conexión WebSocket, el cliente puede reconectar y obtener el estado actual del interrupt HITL activo en menos de 5 segundos, sin necesidad de reiniciar el grafo.

- **SC-007**: El 100% de las transiciones de estado del grafo (inicio, pausas HITL, reanudaciones, fin) quedan registradas en el checkpointer de PostgreSQL, garantizando recuperabilidad ante reinicios del servidor.

- **SC-008**: Ningún artefacto de tipo distinto a `SE_DIAG`, `SE_COMP` e `InterruptHITL` (de los tipos autorizados para Grafo 0) es escrito en MCP durante la ejecución del grafo — el gobierno ACL es verificable al 100%.

- **SC-009**: Cuando el PO aprueba la comprensión, la transición de estado a `ELICITANDO` queda registrada en base de datos en menos de 3 segundos desde el momento de la aprobación.

- **SC-010**: El artefacto `SE_COMP` producido siempre contiene las cinco dimensiones requeridas con contenido no vacío (qué se construye, objetivo, valor, alcance, dependencias), verificable mediante validación de esquema.

- **SC-011**: El 100% de las llamadas al modelo de lenguaje, operaciones MCP y mensajes WebSocket emitidos durante la ejecución del Grafo 0 quedan capturados en trazas distribuidas, permitiendo reconstruir la secuencia completa de eventos de cualquier ejecución pasada a partir del `featureId`.

---

## Assumptions

- Se asume que la feature ya existe en la base de datos con `estadoFlujo=DIAGNOSTICANDO` cuando el Grafo 0 arranca — el grafo no crea ni valida la feature, solo la procesa.

- Se asume que el MCP Server ya está implementado y expone las herramientas Tool Contexto, Tool ADR, Tool Sesión y Tool InterruptHITL con el gobierno ACL definido para Grafo 0.

- Se asume que el PostgreSQL checkpointer de LangGraph está configurado y disponible para persistir el estado del grafo entre pausas HITL.

- Se asume que el canal SSE entre MCP y el API backend ya existe o se implementa como parte de este mismo MVP, dado que es necesario para el relay de interrupts al portal.

- Se asume que el WebSocket documentado en esta especificación es el canal de comunicación del grafo hacia el portal, reemplazando el canal SSE del API backend descrito en `secuencia-hitl.mmd` para este servicio específico (ver DEV-G0-01 en `plan.md`). El canal SSE entre MCP Server y el API Backend (descrito en la arquitectura general de BotSquad Studio) **no es requerido para este MVP** — Grafo 0 emite eventos directamente vía WebSocket y no depende de ese relay. La arquitectura de relay SSE aplica a los Grafos 1–4 que sí pasan por el API Backend. El protocolo de comunicación definitivo se consolida en la fase de definición técnica (Grafo 2).

- Se asume que el Orquestador del Grafo 0 usa un modelo LLM con capacidad suficiente para analizar ideas de software en el dominio de telecomunicaciones (Telefónica), incluyendo gestión de clientes, canales digitales, operaciones, billing y OSS/BSS.

- Se asume que el `featureId` es suficiente como `thread_id` de LangGraph — no se necesitan identificadores adicionales para aislar la ejecución del grafo.

- El grafo opera en español: todos los textos que el PO lee (diagnósticos, comprensiones, mensajes de error) deben estar en español. Los tipos de artefacto y estados del sistema usan MAYÚSCULAS como constantes del sistema.

- Se asume que el service token para las llamadas a `/internal/` está disponible como variable de entorno en el entorno de ejecución del grafo.

- Mobile o acceso desde dispositivos no estándar está fuera del alcance de esta especificación — el WebSocket se implementa para el portal web de escritorio.

---

## Clarifications

### Session 2026-04-22

- Q: ¿Qué mecanismo de autenticación debe usarse al establecer la conexión WebSocket? → A: Sin autenticación — el `featureId` en la URL actúa como identificador de acceso. La seguridad de perímetro es responsabilidad de la capa de red y del API gateway.
- Q: ¿Qué hace el sistema cuando el LLM falla durante la ejecución del grafo? → A: Reintentar hasta 3 veces con backoff; si persiste, emitir evento `GRAFO_ERROR` por WebSocket, terminar el grafo, y dejar la feature en `DIAGNOSTICANDO` para re-trigger manual.
- Q: ¿Qué nivel de observabilidad debe tener el Grafo 0 en v1? → A: Observabilidad completa — logs estructurados por evento, métricas de duración/iteraciones/errores, y trazas distribuidas que cubran cada llamada LLM, operación MCP y mensaje WebSocket.
- Q: ¿Cómo recibe el cliente el estado actual del interrupt HITL activo tras reconectar? → A: El servidor empuja automáticamente el interrupt activo al aceptar cualquier conexión — sin distinción entre conexión inicial y reconexión, sin solicitud explícita del cliente.
- Q: ¿Qué ocurre cuando llegan dos respuestas simultáneas para el mismo interrupt HITL? → A: Primera-en-llegar-gana — la primera respuesta marca el interrupt como `RESPONDIDO` y reanuda el grafo; las respuestas posteriores para el mismo `interruptId` son descartadas con evento `RESPUESTA_DUPLICADA_IGNORADA` al cliente tardío.
