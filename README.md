# Propuesta de Producto — BotSquad Studio

**Versión:** 2.0 (Ampliada)
**Fecha:** Abril 2026
**Destinatario:** Equipo BotSquad (sponsor interno)
**Estado:** Diseño completo — sin código implementado — listo para construir

---

> **Nota sobre este documento:** Esta es la versión ampliada de la propuesta. Cada sección incluye un **agente especializado** declarado con su nombre, rol, expertise e instrucciones de prompt para que cualquier modelo de lenguaje pueda profundizar autónomamente en ese dominio. Las secciones están escritas con profundidad total — no hay resúmenes. Este documento es la fuente ejecutiva y técnica del proyecto.

---

## Tabla de contenidos

1. [¿Qué es BotSquad Studio?](#1-qué-es-botsquad-studio)
2. [El problema que resuelve](#2-el-problema-que-resuelve)
3. [La solución — cinco grafos de agentes](#3-la-solución--cinco-grafos-de-agentes)
4. [Flujo de usuario end-to-end](#4-flujo-de-usuario-end-to-end)
5. [Arquitectura del sistema](#5-arquitectura-del-sistema)
6. [Stack tecnológico](#6-stack-tecnológico)
7. [Entidades de dominio](#7-entidades-de-dominio)
8. [Pantallas y entregables](#8-pantallas-y-entregables)
9. [Roadmap de entrega](#9-roadmap-de-entrega)
10. [Reglas arquitectónicas inviolables](#10-reglas-arquitectónicas-inviolables)
11. [Apéndice técnico](#11-apéndice-técnico)

---

## 1. ¿Qué es BotSquad Studio?

### 1.1 Visión general

BotSquad Studio es una **plataforma de especificación asistida por agentes IA** diseñada para equipos de producto y tecnología que necesitan convertir ideas de features en especificaciones de desarrollo completas, trazables y listas para implementar — sin perder el control humano en ningún punto del proceso.

El sistema orquesta cinco grafos de agentes LangGraph que acompañan al equipo a través de cinco fases secuenciales: diagnóstico de la idea, elicitación funcional colaborativa, definición técnica con ADRs y NFRs, generación de historias de usuario con criterios Gherkin, y generación de PRDs técnicos — con el humano siempre en el loop de aprobación en cada punto de decisión crítico.

> **En una frase:** BotSquad Studio transforma una idea cruda de feature en un conjunto aprobado de PRDs técnicos listos para desarrollo, con trazabilidad completa desde la idea original hasta cada criterio de aceptación Gherkin.

---

### 1.2 ¿Por qué existe este sistema?

Los equipos de ingeniería modernos trabajan bajo una contradicción estructural: se espera que construyan software correcto a la primera, pero el proceso que antecede al desarrollo — la especificación — sigue siendo informal, inconsistente y dependiente de la memoria individual de pocas personas clave.

Cuando el Product Owner escribe una historia de usuario a las 11pm para el planning del día siguiente, el resultado inevitable es una historia ambigua que el equipo de desarrollo va a interpretar de cuatro formas distintas. Cuando el Líder Técnico define la arquitectura de una feature nueva en una llamada de 30 minutos sin documentar las alternativas consideradas ni los tradeoffs aceptados, ese conocimiento desaparece en cuanto alguien nuevo entra al equipo. Cuando los criterios de aceptación son frases vagas como "el usuario puede filtrar los resultados", el equipo de QA no tiene forma de saber qué escenario concreto debe probar.

BotSquad Studio existe para resolver exactamente este cuello de botella — no reemplazando al Product Owner ni al Líder Técnico, sino equipándolos con agentes especializados que hacen las preguntas correctas, desde los ángulos correctos, en el momento correcto del proceso.

---

### 1.3 El posicionamiento del sistema

BotSquad Studio no es un generador automático de documentación. No produce PRDs solos. No toma decisiones de arquitectura. No reemplaza el juicio del Líder Técnico ni la visión del Product Owner.

Lo que hace es **estructurar, asistir y gobernar el proceso de especificación** de forma que:

- Ninguna feature llega a desarrollo con ambigüedades no resueltas
- Cada decisión de arquitectura tiene una ADR con alternativas documentadas
- Cada historia de usuario tiene al menos tres criterios Gherkin verificables
- Cada requisito no funcional tiene un valor numérico comprometido
- Existe trazabilidad bidireccional desde la idea original hasta cada criterio de aceptación

El sistema es un **asistente de proceso**, no un tomador de decisiones autónomo. El humano siempre aprueba, siempre puede corregir, y siempre puede pedir que el agente rehaga el trabajo.

---

### 1.4 Actores del sistema

| Actor | Rol en el proceso | Estados en los que actúa |
|---|---|---|
| **PO** — Product Owner | Dueño de la idea, validador funcional | BORRADOR, DIAGNOSTICANDO, ELICITANDO, ELICITACION_COMPLETADA, REQ_TECNICOS_APROBADOS, GENERANDO_HU |
| **LT** — Líder Técnico | Responsable técnico, aprobador DSR | GI_BORRADOR, DEFINIENDO_REQ_TECNICOS, GI_FINAL_PENDIENTE, HU_APROBADAS, LISTA_PARA_DESARROLLO |
| **Agentes IA** | Asistentes especializados por dominio | Activos en todos los estados mientras hay un grafo ejecutando |

---

### 1.5 El artefacto central — GI (General de Ingeniería)

El artefacto más importante del sistema es la **GI — General de Ingeniería**. Es el equivalente del PRD técnico en BotSquad SDD v1.2. Es el documento que conecta la visión funcional del PO con la especificación técnica del LT.

La GI tiene dos versiones:

**GI Borrador** — producida por el Grafo 1 (Elicitación). Contiene:
- Descripción funcional de la feature
- Casos de uso identificados
- Reglas de negocio relevadas
- Ambigüedades resueltas durante la elicitación
- Contexto de las sesiones de preguntas y respuestas

**GI Final** — producida por el Grafo 2 (Definición Técnica). Extiende el Borrador con:
- Componentes técnicos con responsabilidades definidas
- ADRs con mínimo 2 alternativas y tradeoffs explícitos
- NFRs con valores numéricos: latencia p95, uptime %, TPS, umbrales de seguridad
- Sin TBDs sin responsable ni plazo

Ninguna feature puede avanzar más allá de `GI_FINAL_PENDIENTE` si la GI Final está incompleta. El DSR checklist bloquea la transición hasta que los 6 ítems estén verdes.

---

## 2. El problema que resuelve

### 2.1 El cuello de botella entre la idea y el desarrollo

Existe un gap estructural en la mayoría de los equipos de producto entre el momento en que nace una idea y el momento en que un desarrollador tiene suficiente contexto para implementarla correctamente.

Este gap no es de tiempo — es de **calidad de especificación**. Y su costo no se mide en las horas de los Product Owners escribiendo documentos, sino en las horas de los desarrolladores reinterpretando requisitos ambiguos, en las revisiones de PR que revelan que se implementó "lo que estaba escrito" y no "lo que se necesitaba", y en los sprints que terminan con stories marcadas como "done" que el PO rechaza en la demo.

---

### 2.2 Síntomas, causas raíz e impacto

| Síntoma observable | Causa raíz | Impacto medible |
|---|---|---|
| Features ambiguas llegan a desarrollo | Elicitación incompleta o informal — el PO describe qué quiere pero no los edge cases, los errores, ni las reglas de negocio implícitas | 2-4h por feature en clarificaciones durante el sprint; 15-30% de re-trabajo post-implementación |
| Scope creep durante el sprint | Falta de especificación técnica aprobada antes de codificar — los desarrolladores descubren dependencias no anticipadas | Sprints que se extienden 20-40% más allá de su capacidad estimada |
| Decisiones de arquitectura no documentadas | ADRs inexistentes o informales — las decisiones se toman en Slack o en llamadas y nadie las registra | Cuando alguien nuevo entra al equipo o cuando hay que revisitar la decisión 6 meses después, nadie recuerda el porqué |
| Historias de usuario sin criterios de aceptación claros | Proceso de definición manual y ad hoc — el PO escribe la historia sin estructura formal para los criterios | QA tarda 50-80% más en definir los casos de prueba; los bugs de regresión aumentan porque los criterios implícitos nunca se probaron |
| Conocimiento disperso entre PO y LT | Sin artefacto central de especificación — el conocimiento existe en emails, Jira, Confluence y en la cabeza de 2-3 personas clave | Cuando el PO o el LT se van o están de vacaciones, el equipo pierde acceso al contexto completo de las features en vuelo |
| NFRs negociados verbalmente | No existe un proceso formal para definir y comprometer requisitos no funcionales antes de construir | El sistema se construye sin SLAs claros; los problemas de performance aparecen en producción cuando ya es tarde para rediseñar |
| Inconsistencias entre PRDs de diferentes features | Cada feature se especifica en aislamiento, sin verificar conflictos con otras features existentes | Contratos de API incompatibles, reglas de negocio contradictorias, duplicación de funcionalidad |

---

### 2.3 El costo real de la especificación informal

Para un equipo de 10 desarrolladores con un salario promedio de $5,000/mes, trabajando en sprints de 2 semanas con 4 features por sprint:

- **Clarificaciones durante el sprint:** 2h por feature × 4 features × $52/h = **$416 por sprint** en tiempo de desarrolladores respondiendo preguntas
- **Re-trabajo por ambigüedad:** 15% de las horas de desarrollo × 10 devs × 80h sprint × $52/h = **$6,240 por sprint** en código que se tira o reescribe
- **Onboarding sin documentación:** 40h por desarrollador nuevo para entender el contexto de las features existentes × $52/h = **$2,080 por hire**
- **Deuda técnica por ADRs no documentadas:** no cuantificable directamente, pero cada decisión de arquitectura no documentada se convierte en un constraint invisible que limita futuras opciones

**Total estimado de costo de especificación informal: $6,600+ por sprint, $158,400+ por año para un equipo de 10.**

---

### 2.4 Por qué las soluciones actuales no son suficientes

Los equipos han intentado resolver este problema con herramientas existentes:

**Confluence + Jira:** Requieren que los humanos escriban la especificación desde cero. La calidad depende completamente de quién escribe y de cuánto tiempo tiene. No hay asistencia, no hay preguntas estructuradas, no hay verificación de completitud. El resultado es especificaciones de calidad inconsistente.

**Plantillas de historias de usuario:** Mejoran el formato pero no el contenido. "Como usuario quiero poder filtrar resultados para encontrar lo que busco" está escrita en la plantilla correcta pero no tiene los edge cases, no tiene los estados de error, no tiene la regla de negocio que dice qué pasa cuando no hay resultados.

**Herramientas de IA genéricas (ChatGPT, Copilot):** Pueden ayudar a redactar, pero no tienen contexto del sistema existente, no hacen preguntas estructuradas por dominio, no producen artefactos en el formato correcto, no tienen memoria entre sesiones, y no gobiernan quién puede ver o modificar qué.

**Diseños de agentes ad hoc:** Los equipos que han construido sus propios asistentes de especificación con LangChain enfrentan el problema de la gobernanza: ¿dónde se guarda la memoria? ¿quién puede escribir qué? ¿cómo se evita que los agentes hagan transiciones de estado directamente?

BotSquad Studio resuelve exactamente los problemas que estas soluciones no pueden: **proceso estructurado + asistencia especializada por dominio + gobernanza de memoria + control humano en cada punto de decisión**.

---

### 2.5 El vacío específico que llena BotSquad Studio

El sistema existe precisamente en el espacio entre "tenemos una idea" y "el desarrollador tiene suficiente contexto para implementar correctamente sin preguntar". Ese espacio normalmente dura entre 2 días y 2 semanas en un equipo típico, y es donde más valor se pierde.

BotSquad Studio comprime ese espacio — no eliminándolo, sino estructurándolo con asistentes especializados que hacen que cada hora invertida en especificación produzca un artefacto de calidad consistente y verificable.

---

## 3. La solución — cinco grafos de agentes

### 3.1 El flujo de cinco fases

```
Idea (PO)
  └─► Grafo 0 — Diagnóstico y Comprensión    [PO como HITL]
        └─► Grafo 1 — Elicitación Funcional   [PO como HITL]
              └─► Grafo 2 — Definición Técnica [LT como HITL]
                    └─► Grafo 3 — Generación HU [PO como HITL]
                          └─► Grafo 4 — Generación PRD ×N [LT como HITL]
                                └─► Feature LISTA PARA DESARROLLO
```

Cada grafo es un programa LangGraph independiente con su propio estado interno. Los grafos se comunican exclusivamente a través del MCP Server — nunca directamente entre sí. Cada grafo tiene asignado un único actor humano (PO o LT) que actúa como punto de control en los interrupts.

---

### 3.2 Artefactos producidos por el sistema

| Artefacto | Tipo | Producido por | Consumido por | Almacenado en |
|---|---|---|---|---|
| SE_DIAG — Diagnóstico de idea | ArtefactoMemoriaAgente | Grafo 0 | Grafo 1 (contexto inicial) | MCP (Tool Sesión) |
| SE_COMP — Comprensión de feature | ArtefactoMemoriaAgente | Grafo 0 | Grafo 1 (contexto inicial) | MCP (Tool Sesión) |
| GI Borrador | Documento estructurado | Grafo 1 | Grafo 2 | MCP (Tool GI) |
| GI Final | Documento estructurado | Grafo 2 | Grafo 3, Grafo 4, Portal | MCP (Tool GI) |
| ComponenteTecnico | Entidad | Grafo 2 | Portal (lectura) | PostgreSQL vía MCP |
| ADR | Entidad | Grafo 2 | Portal (lectura) | PostgreSQL vía MCP |
| NFR | Entidad | Grafo 2 | Portal (lectura), DSR | PostgreSQL vía MCP |
| Plan de Desarrollo | Entidad | Grafo 3 | Grafo 3 (workers), Portal | PostgreSQL vía MCP |
| HistoriaUsuario con CriterioGherkin[] | Entidad + hijos | Grafo 3 | Grafo 4, Portal | PostgreSQL vía MCP |
| PRD en Markdown | Documento | Grafo 4 | Portal, Equipo de desarrollo | PostgreSQL vía MCP |

---

### 3.3 Grafo 0 — Diagnóstico y Comprensión

**Estado de la feature:** `DIAGNOSTICANDO`
**Actor HITL:** PO
**Estructura:** Orquestador único — sin workers paralelos
**Interrupts:** 2 (Diagnóstico → PO confirma; Comprensión → PO aprueba)
**Output:** SE_DIAG + SE_COMP en MCP

#### Fase 0 — Diagnóstico

El Orquestador del Grafo 0 recibe la idea (nombre + descripción de la feature) y produce un diagnóstico estructurado que incluye:

- **Vacíos de información:** qué datos necesarios para implementar la feature no están presentes en la descripción
- **Supuestos implícitos:** qué está asumiendo el PO sin haberlo escrito (ej. "el usuario ya está autenticado", "los datos vienen de este sistema existente")
- **Contradicciones:** qué partes de la descripción se contradicen entre sí
- **Alcance ambiguo:** qué partes de la descripción podrían interpretarse como una feature pequeña o como un epic

El Orquestador escribe `InterruptHITL { tipo: DIAGNOSTICO_REVISION, estado: PENDIENTE }` en MCP. MCP emite SSE al portal. El PO ve el diagnóstico y puede: **confirmar** (avanza) o **corregir** (el PO edita la descripción original y el Orquestador rehace el diagnóstico).

#### Fase 1 — Comprensión y validación

Con el diagnóstico confirmado, el Orquestador elabora la comprensión completa de la feature:

- **Qué se está construyendo:** descripción funcional en términos de usuario, no de sistema
- **Objetivo de negocio:** qué problema del usuario o del negocio resuelve esta feature
- **Valor entregado:** qué mejora concreta experimenta el usuario cuando esta feature existe
- **Alcance:** qué está dentro y qué está fuera (explicitamente)
- **Dependencias conocidas:** qué sistemas, features o datos necesita esta feature para funcionar

El Orquestador escribe `InterruptHITL { tipo: COMPRENSION_REVISION, estado: PENDIENTE }` en MCP. El PO puede: **aprobar** (Grafo 0 señaliza `PATCH ELICITANDO` via cola interna con service token → Grafo 1 se dispara) o **solicitar ajustes** (el Orquestador refina la comprensión).

**Regla crítica:** La transición `DIAGNOSTICANDO → ELICITANDO` la hace la cola interna, no el PO directamente. El PO aprueba la comprensión; la cola hace el patch de estado.

---

### 3.4 Grafo 1 — Elicitación Funcional

**Estado de la feature:** `ELICITANDO`
**Actor HITL:** PO
**Estructura:** Orquestador + 7 workers especializados + Sub Crítico
**Interrupts:** N (una tanda por ronda, hasta que Sub Crítico aprueba el cierre)
**Output:** SesionElicitacion + TandaPreguntas[] + GI Borrador

#### Cómo arranca

Grafo 1 **no** repite el diagnóstico ni la comprensión. Arranca directamente en `ELICITANDO` leyendo SE_DIAG y SE_COMP del MCP (Tool Sesión). El contexto acumulado del Grafo 0 está disponible desde el primer round del Grafo 1.

#### Los 7 workers especializados

Cada worker es un nodo del grafo que se ejecuta **en paralelo** con los otros. Cada worker tiene un dominio exclusivo — no duplica el trabajo de otro:

| Worker | Dominio exclusivo | Qué preguntas hace |
|---|---|---|
| **Sub Funcional** | Reglas de negocio, casos de uso, criterios de aceptación funcionales | "¿Qué pasa si el usuario hace X en estado Y?", "¿Cuál es la regla para calcular Z?", "¿Qué debe mostrar el sistema cuando no hay datos?" |
| **Sub UX** | Flujos de pantalla, estados de UI, interacciones, accesibilidad | "¿Qué ve el usuario mientras carga?", "¿Qué mensaje se muestra cuando hay error?", "¿Cómo navega el usuario desde esta pantalla?" |
| **Sub Datos** | Entidades nuevas o modificadas, ownership de datos, ciclo de vida, retención | "¿Qué datos nuevos se crean?", "¿Quién es el dueño de este dato?", "¿Por cuánto tiempo se retiene?" |
| **Sub Impacto** | Features y módulos afectados, superficie de regresión | "¿Qué features existentes pueden romperse?", "¿Qué módulos comparten datos con esta feature?" |
| **Sub Legal** | Privacidad, consentimiento, retención, auditoría, regulaciones aplicables | "¿Se almacenan datos personales?", "¿Se requiere consentimiento explícito?", "¿Qué regulaciones aplican?" |
| **Sub PO** | Coherencia con visión de producto, prioridad, propuesta MVP, scope feature vs epic | "¿Esta feature es un MVP o una versión completa?", "¿Qué es lo mínimo que aporta valor?", "¿Cómo se prioriza respecto a otras features en vuelo?" |
| **Sub Contexto** | Dependencias externas, integraciones, flujos end-to-end, edge cases | "¿Qué sistemas externos intervienen?", "¿Qué pasa si el sistema externo falla?", "¿Cuál es el flujo completo desde que el usuario inicia hasta que termina?" |

#### El Sub Crítico

El Sub Crítico **no es un worker paralelo** — es un nodo de evaluación que se ejecuta **después** de cada ronda de workers. Su función es determinar si hay suficiente información para cerrar la elicitación o si quedan ítems abiertos que bloquean el avance.

El Sub Crítico evalúa:
- ¿Hay preguntas sin respuesta de algún worker?
- ¿Hay contradicciones entre las respuestas del PO y la comprensión inicial?
- ¿Hay edge cases críticos no cubiertos?
- ¿Hay reglas de negocio ambiguas que necesitan más clarificación?

Si el Sub Crítico detecta ítems abiertos, el loop continúa con una nueva ronda de workers (solo los que tienen ítems pendientes). Si el Sub Crítico aprueba el cierre, el interrupt se marca como listo para que el PO confirme el fin de la sesión.

#### El loop de elicitación

```
[ELICITANDO]
    │
    ▼
Leer SE_DIAG + SE_COMP de MCP
    │
    ▼
Ronda 1: 7 workers en paralelo → generan preguntas
    │
    ▼
InterruptHITL TANDA_PREGUNTAS → SSE al portal → PO responde
    │
    ▼
Sub Crítico evalúa completitud
    │
    ├── Ítems abiertos → Ronda N+1 (solo workers con ítems pendientes)
    │
    └── Completitud aprobada → PO cierra sesión → GI Borrador en MCP
```

---

### 3.5 Grafo 2 — Definición Técnica

**Estado de la feature:** `DEFINIENDO_REQ_TECNICOS`
**Actor HITL:** LT (Líder Técnico)
**Estructura:** Orquestador + 8 workers técnicos + Sub Crítico
**Interrupts:** N rondas técnicas + 1 interrupt final (GI Final lista para DSR)
**Output:** GI Final + ComponentesTecnicos + ADRs + NFRs (con valores numéricos)

#### Los 8 workers técnicos

| Worker | Dominio exclusivo | Qué produce |
|---|---|---|
| **Sub Arquitecto** | Componentes, patrones, tecnologías, ADRs con tradeoffs, **NFRs numéricos** | ADR con mínimo 2 alternativas + tradeoffs, NFRs: `{ metrica: "latencia_p95", valor: 200, unidad: "ms", tipo: LATENCIA }` |
| **Sub Funcional** | Verificar que ninguna regla de negocio del GI Borrador quedó sin cobertura técnica | Mapa de AC funcionales → componentes técnicos |
| **Sub Datos** | Cambios de schema, scripts de migración, compatibilidad, índices, patrones de query | Schema SQL propuesto, estrategia de migración, índices requeridos |
| **Sub Integraciones** | Contratos API/evento, esquemas de mensajes, compatibilidad hacia atrás | Especificación de endpoints nuevos o modificados, schemas de eventos |
| **Sub Performance** | Estimaciones de carga, estrategia de caché, queries lentos, cuellos de botella | Análisis de impacto en performance, recomendaciones de caché, queries a optimizar |
| **Sub DevOps** | Impacto en deploy, cambios de infra, env vars, escalabilidad, rollback | Plan de despliegue, variables de entorno nuevas, estrategia de rollback |
| **Sub Riesgos** | Seguridad, modos de fallo, testabilidad, observabilidad, SLOs | Análisis de superficie de ataque, fallos potenciales, métricas de observabilidad |
| **Sub Deuda** | Shortcuts de diseño, refactoring pendiente, urgencia de la deuda introducida | Inventario de deuda técnica introducida, urgencia y owner |

#### NFRs — requisito de valores numéricos

El Sub Arquitecto **debe** producir NFRs con valores numéricos concretos. No se aceptan valores vagos como "rápido" o "disponible". Los tipos de NFR y sus métricas mínimas requeridas:

| Tipo | Métrica | Ejemplo de valor |
|---|---|---|
| LATENCIA | Tiempo de respuesta p95 en ms | `{ metrica: "latencia_p95_api", valor: 200, unidad: "ms" }` |
| DISPONIBILIDAD | Uptime en % mensual | `{ metrica: "uptime_mensual", valor: 99.5, unidad: "%" }` |
| THROUGHPUT | Transacciones por segundo | `{ metrica: "tps_pico", valor: 500, unidad: "tps" }` |
| SEGURIDAD | Umbral de tasa de error de autenticación | `{ metrica: "tasa_error_auth", valor: 0.1, unidad: "%" }` |

#### ADRs — requisito de alternativas explícitas

Cada ADR producido por el Sub Arquitecto **debe** contener:
- Título de la decisión
- Contexto: por qué se necesita tomar esta decisión
- Alternativa 1 con pros y contras concretos
- Alternativa 2 con pros y contras concretos (mínimo)
- Decisión elegida con justificación
- Consecuencias: qué implica esta decisión en términos de deuda, complejidad o constraints futuros

#### La señal interna GI_FINAL_PENDIENTE

Cuando el Grafo 2 completa todos los workers y el Sub Crítico aprueba la GI Final, el grafo **no espera a que un humano haga la transición**. En su lugar, publica `PATCH_ESTADO { estado: GI_FINAL_PENDIENTE }` en la cola interna con un service token. El API Backend procesa este mensaje y hace la transición de estado. El LT recibe un SSE notificando que la GI Final está lista para revisión DSR.

---

### 3.6 Grafo 3 — Generación de Historias de Usuario

**Estado de la feature:** `GENERANDO_HU`
**Actor HITL:** PO
**Estructura:** Sub Planificador (secuencial primero) + 7 workers en paralelo + Sub Crítico
**Interrupts:** 1 (aprobación del plan) + N (iteración de HUs)
**Output:** PlanDesarrollo + HistoriaUsuario[] con CriterioGherkin[]

#### El Sub Planificador — siempre primero

A diferencia de los otros grafos donde todos los workers arrancan en paralelo, **el Sub Planificador se ejecuta de forma secuencial antes que cualquier worker**. Su output — el plan de desarrollo — debe ser aprobado por el PO antes de que los workers comiencen a generar historias.

El Sub Planificador lee la GI Final completa y descompone la feature en:
- Objetivos funcionales (qué capacidades debe tener el usuario al final)
- Componentes de desarrollo (backend, frontend, datos, seguridad, etc.)
- Dependencias entre componentes
- Estimación de número de HUs por componente

El PO aprueba el plan. Si no lo aprueba, el Sub Planificador rehace con los comentarios del PO.

#### Los 7 workers de generación de HU

| Worker | HUs que genera |
|---|---|
| **Sub Dev Backend** | Stories para endpoints API, lógica de negocio, acceso a datos, integraciones |
| **Sub Dev Frontend** | Stories para componentes UI, flujos de navegación, manejo de estado, interacciones |
| **Sub QA** | Stories para escenarios de prueba, edge cases; **genera los criterios Gherkin** (mínimo 3 por HU: happy path + error + regla de negocio) |
| **Sub UX** | Stories para usabilidad, accesibilidad, estados de error/carga/vacío |
| **Sub Seguridad** | Stories para auth, autorización, validaciones de seguridad, cifrado |
| **Sub DevOps** | Stories para CI/CD, configuración de infra, monitoreo, alertas |
| **Sub Datos** | Stories para migraciones de BD, inicialización de schema, validación de datos, seeds |

#### Los criterios Gherkin — obligatorio mínimo 3 por HU

Cada `HistoriaUsuario` debe contener `criteriosAceptacion: CriterioGherkin[]` con **exactamente los tres escenarios mínimos**:

```gherkin
# Escenario 1 — EXITOSO (happy path)
Dado que [contexto inicial]
Cuando [acción del usuario]
Entonces [resultado esperado]

# Escenario 2 — ERROR
Dado que [contexto con condición de error]
Cuando [acción del usuario]
Entonces [mensaje/comportamiento de error esperado]

# Escenario 3 — REGLA_NEGOCIO
Dado que [contexto que activa una regla de negocio]
Cuando [acción que aplica la regla]
Entonces [resultado que demuestra que la regla se cumplió]
```

El Sub Crítico del Grafo 3 verifica que **cada HU tenga exactamente ≥3 criterios Gherkin** con los tres tipos cubiertos. Si alguna HU está incompleta, bloquea el avance y el worker correspondiente regenera.

#### El loop de iteración de HUs

El PO revisa cada HU y la marca como `APROBADA` o `EN_ITERACION` con un comentario. Solo los workers dueños de las HUs marcadas `EN_ITERACION` re-ejecutan. El loop continúa hasta que todas las HUs están `APROBADA`.

---

### 3.7 Grafo 4 — Generación de PRD

**Estado de la feature:** `HU_APROBADAS`
**Actor HITL:** LT
**Estructura:** 7 workers en paralelo + Sub Consistencia (en paralelo con workers) + Sub Crítico + Sub Redactor (secuencial al final)
**Interrupts:** 1 (LT revisa PRD generado)
**Invocaciones:** N veces por feature (LT selecciona 1+ HUs por invocación)
**Output:** PRD en Markdown; HUs cubiertas → estado `CON_PRD`

#### Los 7 workers de generación de PRD

| Worker | Sección del PRD |
|---|---|
| **Sub Arquitecto** | Consistencia arquitectónica, puntos de integración, patrones de diseño aplicables |
| **Sub Backend** | Especificación de API (endpoints, schemas, errores), lógica de negocio detallada, edge cases |
| **Sub Frontend** | Especificación de componentes, flujos de pantalla, manejo de estado, props/eventos |
| **Sub QA** | Criterios de aceptación por HU (Gherkin), escenarios de prueba, Definition of Done verificable |
| **Sub UX** | Flujos de usuario paso a paso, descripciones de wireframes, todos los estados de UI |
| **Sub Datos** | Cambios de schema, scripts de migración, validaciones, constraints de integridad |
| **Sub Seguridad** | Reglas de auth/authz por recurso, validación de inputs, manejo de datos sensibles |

#### El Sub Consistencia — ejecuta en paralelo con los workers

El Sub Consistencia es especial: **mientras los otros workers generan el PRD actual, el Sub Consistencia lee todos los PRDs existentes y todas las HUs de la feature** y produce un mapa de conflictos:
- Duplicaciones de funcionalidad entre el PRD actual y PRDs anteriores
- Contradicciones de contratos de API entre PRDs
- Superposición de responsabilidades entre componentes definidos en distintos PRDs
- Reglas de negocio contradictorias

El Sub Crítico verifica que todos los conflictos detectados por el Sub Consistencia estén resueltos o explícitamente excluidos con justificación.

#### El Sub Redactor — último nodo, siempre secuencial

El Sub Redactor es el último nodo del grafo y se ejecuta **después** de que todos los workers y el Sub Crítico han aprobado. Su función es exclusivamente editorial:
- Coherencia de voz y tono a través de todas las secciones
- Terminología consistente (mismo término para el mismo concepto en todo el documento)
- Estructura Markdown bien formada y navegable
- Eliminación de redundancias entre secciones generadas por distintos workers

#### Las tres rutas del LT

El LT tiene tres caminos cuando recibe el PRD para revisión:

1. **Aprobar:** El PRD se guarda en MCP. Las HUs cubiertas pasan a estado `CON_PRD`. Si quedan HUs sin PRD, el LT puede seleccionar el siguiente batch.

2. **Revisión puntual:** El LT agrega comentarios por sección específica. Solo los workers dueños de esas secciones re-ejecutan. El Sub Redactor re-pasa al final.

3. **Reconstruir:** El LT agrega notas generales. Todos los workers re-ejecutan desde cero con el nuevo contexto.

---

### 3.8 El mecanismo HITL — cómo funciona en detalle

```mermaid
sequenceDiagram
  participant G as Grafo (cualquiera)
  participant MCP as MCP Server
  participant API as API Backend
  participant UI as Portal Angular
  participant H as Humano (PO o LT)

  G->>MCP: Tool InterruptHITL.crear(tipo, payload, featureId)
  MCP->>MCP: INSERT InterruptHITL { estado: PENDIENTE }
  MCP->>UI: SSE: interrupt_activo { tipo, featureId }
  UI->>UI: Muestra pantalla de interacción al actor correcto
  H->>UI: Responde (aprueba / corrige / comenta)
  UI->>API: POST /features/{fid}/hitl/responder { respuesta }
  API->>MCP: Tool InterruptHITL.marcarRespondido(interruptId, respuesta)
  MCP->>MCP: UPDATE InterruptHITL { estado: RESPONDIDO }
  API->>API: Cola Celery/Redis: REANUDAR_GRAFO { graphId, threadId }
  G->>G: Reanuda desde el nodo de interrupt con la respuesta
```

**Puntos críticos de este mecanismo:**
- El grafo **se pausa** en el nodo de interrupt usando el mecanismo nativo de LangGraph (`interrupt()`). No hay polling ni timeouts.
- La respuesta del humano llega al grafo a través de la cola — no directamente.
- Cada interrupt tiene un `threadId` único que identifica la sesión del grafo y permite la reanudación exacta.
- Los interrupts de diferentes grafos no se mezclan — cada uno tiene su tipo y solo el actor correcto los ve.

---

## 4. Flujo de usuario end-to-end

### 4.1 Máquina de estados completa

```mermaid
stateDiagram-v2
  [*] --> BORRADOR: PO registra idea

  BORRADOR --> DIAGNOSTICANDO: PO confirma feature\n(PATCH /estado + disparo Grafo 0)

  state DIAGNOSTICANDO {
    [*] --> AnalizandoIdea
    AnalizandoIdea --> DiagnosticoListo: Grafo 0 produce SE_DIAG
    DiagnosticoListo --> ComprensionEnProceso: PO confirma diagnóstico
    ComprensionEnProceso --> ComprensionLista: Grafo 0 produce SE_COMP
  }

  DIAGNOSTICANDO --> ELICITANDO: PO aprueba comprensión\n(cola interna con service token)

  state ELICITANDO {
    [*] --> RondaElicitacion
    RondaElicitacion --> EsperandoPO: 7 workers + Sub Crítico generan preguntas
    EsperandoPO --> RondaElicitacion: PO responde tanda\nSub Crítico tiene ítems abiertos
    EsperandoPO --> CierreAprobado: Sub Crítico aprueba completitud
  }

  ELICITANDO --> ELICITACION_COMPLETADA: PO cierra sesión
  ELICITACION_COMPLETADA --> GI_BORRADOR: giArtefactoId confirmado (auto)

  GI_BORRADOR --> DEFINIENDO_REQ_TECNICOS: LT inicia definición técnica

  state DEFINIENDO_REQ_TECNICOS {
    [*] --> RondaTecnica
    RondaTecnica --> EsperandoLT: 8 workers + Sub Crítico generan preguntas
    EsperandoLT --> RondaTecnica: LT responde tanda\nSub Crítico tiene ítems abiertos
    EsperandoLT --> GIFinalCompleta: Sub Crítico aprueba GI Final
  }

  DEFINIENDO_REQ_TECNICOS --> GI_FINAL_PENDIENTE: Grafo 2 señaliza vía cola interna

  GI_FINAL_PENDIENTE --> REQ_TECNICOS_APROBADOS: LT aprueba DSR checklist\n(6 ítems todos verdes)

  REQ_TECNICOS_APROBADOS --> GENERANDO_HU: PO solicita generación HUs\n(PATCH /estado + disparo Grafo 3)

  state GENERANDO_HU {
    [*] --> Planificando
    Planificando --> PlanEnRevision: Sub Planificador genera plan
    PlanEnRevision --> GenerandoHistorias: PO aprueba plan
    GenerandoHistorias --> HUsEnRevision: 7 workers generan HUs con Gherkin
    HUsEnRevision --> HUsEnRevision: PO marca EN_ITERACION\nWorkers regeneran HUs marcadas
    HUsEnRevision --> SetAprobado: PO aprueba todas las HUs
  }

  GENERANDO_HU --> HU_APROBADAS: PO aprueba set final

  state HU_APROBADAS {
    [*] --> SeleccionBatch
    SeleccionBatch --> GenerandoPRD: LT selecciona batch + dispara Grafo 4
    GenerandoPRD --> PRDEnRevision: Workers + Sub Consistencia + Sub Redactor
    PRDEnRevision --> PRDAprobado: LT aprueba PRD
    PRDAprobado --> HUsActualizadas: HUs del batch → CON_PRD
    HUsActualizadas --> SeleccionBatch: Quedan HUs sin PRD
  }

  HU_APROBADAS --> LISTA_PARA_DESARROLLO: LT confirma\ntodas las HUs tienen CON_PRD

  LISTA_PARA_DESARROLLO --> [*]
```

---

### 4.2 Ejemplo concreto de un flujo completo

Para hacer el flujo tangible, seguimos una feature real a lo largo de todos los estados.

**Feature:** "Sistema de notificaciones por email para eventos de transacción"
**PO:** Ana — Product Owner del squad de pagos
**LT:** Carlos — Líder Técnico, especialista en integraciones

---

#### Estado: BORRADOR

Ana entra al portal, navega a su proyecto "Plataforma de Pagos", y hace clic en "Nueva feature". Completa el formulario:
- **Título:** Notificaciones por email de transacciones
- **Descripción:** Cuando ocurre una transacción (pago exitoso, pago fallido, reembolso), el usuario debe recibir un email con el detalle. Necesitamos elegir un proveedor de email y definir las plantillas.
- **Proyecto:** Plataforma de Pagos
- **LT Responsable:** Carlos

Ana hace clic en "Crear feature" y luego en "Iniciar diagnóstico". La feature pasa a `DIAGNOSTICANDO`.

---

#### Estado: DIAGNOSTICANDO — Fase 0 (Diagnóstico)

El Grafo 0 analiza la idea de Ana y produce el diagnóstico. Unos segundos después, Ana recibe una notificación SSE y ve en su pantalla:

**Diagnóstico del agente:**
- **Vacíos:** No se especifica quién recibe el email (¿el comprador? ¿el vendedor? ¿ambos?). No se menciona qué datos específicos incluye el detalle de transacción. No se indica si hay límites de frecuencia de emails.
- **Supuestos implícitos:** Se asume que existe un campo de email en el perfil del usuario. Se asume que "transacción" incluye solo los tres eventos mencionados y no otros como "disputa iniciada" o "chargeback".
- **Contradicciones:** La descripción dice "cuando ocurre una transacción" pero luego especifica tres tipos, sugiriendo que no todos los eventos de transacción aplican.
- **Alcance ambiguo:** "Elegir un proveedor de email" podría ser una decisión técnica del LT (ADR), no parte del alcance funcional de esta feature.

Ana lee el diagnóstico y hace clic en "Confirmar diagnóstico". Está de acuerdo — el agente identificó correctamente los vacíos.

---

#### Estado: DIAGNOSTICANDO — Fase 1 (Comprensión)

Con el diagnóstico confirmado, el Grafo 0 elabora la comprensión:

**Comprensión del agente:**
- **Qué se construye:** Sistema de envío de emails transaccionales que notifica a compradores (y opcionalmente vendedores) sobre tres tipos de eventos: pago exitoso, pago fallido, y reembolso.
- **Objetivo de negocio:** Reducir la fricción post-transacción, aumentar la confianza del usuario en la plataforma, y disminuir los tickets de soporte sobre "no sé si mi pago fue procesado".
- **Valor entregado:** El usuario no necesita entrar a la plataforma para saber el estado de su pago — lo recibe proactivamente en su email.
- **Alcance:** Incluye templates de email para 3 eventos, lógica de envío, manejo de errores de entrega. Excluye: notificaciones push, SMS, la elección del proveedor de email (es un ADR del LT).
- **Dependencias conocidas:** Módulo de usuarios (para email), módulo de transacciones (para eventos), proveedor externo de email (a definir).

Ana revisa la comprensión y hace clic en "Aprobar comprensión". Grafo 0 señaliza la cola interna → la feature pasa a `ELICITANDO` → Grafo 1 se dispara.

---

#### Estado: ELICITANDO

Ana recibe la primera tanda de preguntas de los 7 workers. Cada worker contribuye preguntas desde su dominio:

**Sub Funcional:** "¿El email de pago exitoso debe incluir el monto total, la fecha y el número de referencia? ¿Qué campos exactos del detalle de transacción son relevantes?"

**Sub UX:** "¿El email debe tener un botón de 'Ver detalle' que lleve al portal? ¿Qué pasa si el usuario no tiene sesión activa cuando hace clic en ese botón?"

**Sub Datos:** "¿Se almacena un registro de cada email enviado? ¿Por cuánto tiempo? ¿Se permite al usuario optar por no recibir emails de transacción?"

**Sub Legal:** "¿La plataforma opera en Europa? Si es así, los emails transaccionales requieren mención de la política de privacidad. ¿Existe ya un mecanismo de opt-out para emails?"

**Sub Contexto:** "¿Qué pasa si el proveedor de email tiene downtime? ¿Se reintenta el envío? ¿Con qué estrategia de retry?"

Ana responde todas las preguntas. El Sub Crítico evalúa y detecta un ítem abierto: la pregunta de retry quedó respondida vagamente ("sí, se reintenta"). El loop continúa con una segunda ronda donde el Sub Contexto hace preguntas más específicas sobre la estrategia de retry (exponential backoff, número máximo de intentos, qué se registra si falla definitivamente).

Tras dos rondas, el Sub Crítico aprueba el cierre. Ana hace clic en "Cerrar sesión de elicitación". La feature pasa a `ELICITACION_COMPLETADA` y luego auto-avanza a `GI_BORRADOR`.

---

#### Estado: DEFINIENDO_REQ_TECNICOS

Carlos, el LT, recibe una notificación. Abre la feature y ve la GI Borrador completa. Hace clic en "Iniciar definición técnica". Grafo 2 se dispara.

Carlos recibe la primera tanda técnica. El Sub Arquitecto le pregunta sobre la elección del proveedor de email (SendGrid vs SES vs Postmark) y le pide que documente el ADR. El Sub Datos le pregunta sobre el schema de la tabla de email_log. El Sub Performance le pregunta sobre el volumen esperado de transacciones en hora pico.

Carlos responde durante dos rondas. El Sub Crítico verifica que los NFRs tengan valores numéricos — Carlos había escrito "rápido" para la latencia de envío. El Sub Crítico bloquea el cierre y solicita un valor en ms. Carlos actualiza: `{ metrica: "latencia_envio_email_p95", valor: 500, unidad: "ms", tipo: LATENCIA }`.

Con todo completo, el Grafo 2 señaliza `GI_FINAL_PENDIENTE` vía cola interna.

---

#### Estado: GI_FINAL_PENDIENTE (DSR)

Carlos revisa la GI Final. Ve el DSR checklist. Todos los ítems están verdes excepto el ítem 4 (sin TBDs sin owner): hay un TBD en la sección de integración ("TBD: confirmar si SES requiere verificación de dominio en staging"). Carlos agrega el owner (él mismo) y el plazo (fin del sprint). El ítem pasa a verde.

Carlos hace clic en "Aprobar GI Final" con todos los 6 ítems verdes. La feature pasa a `REQ_TECNICOS_APROBADOS`.

---

#### Estado: GENERANDO_HU

Ana ve la notificación de que la GI está aprobada. Hace clic en "Generar Historias de Usuario". Grafo 3 se dispara.

El Sub Planificador genera el plan: 4 componentes (backend-email, frontend-preferencias, qa, devops), estimación de 11 HUs. Ana aprueba el plan.

Los workers generan 11 HUs con criterios Gherkin. Ana revisa cada una. Marca 2 como EN_ITERACION con comentarios: "La HU de opt-out debe ser más específica sobre qué configuración exacta ve el usuario". Los workers de Sub Frontend y Sub UX regeneran esas dos HUs. Ana las aprueba en la segunda iteración. La feature pasa a `HU_APROBADAS`.

---

#### Estado: HU_APROBADAS (PRD por batches)

Carlos selecciona las 5 HUs de backend-email y hace clic en "Generar PRD para batch". Grafo 4 produce el PRD. Carlos lo revisa, agrega una revisión puntual en la sección de API Spec (quiere más detalle en el schema del payload de webhook). Solo el Sub Backend regenera esa sección. Carlos aprueba. Las 5 HUs pasan a `CON_PRD`.

Carlos repite el proceso para las otras 6 HUs en 2 batches más. Cuando todas tienen `CON_PRD`, Carlos hace clic en "Marcar feature lista para desarrollo". La feature pasa a `LISTA_PARA_DESARROLLO`.

---

### 4.3 Descripción detallada de cada estado

| Estado | Actor activo | Qué ocurre técnicamente | Qué ve el actor en el portal |
|---|---|---|---|
| `BORRADOR` | PO | Feature INSERT con estadoFlujo=BORRADOR | Formulario de creación; botón "Iniciar diagnóstico" |
| `DIAGNOSTICANDO` | PO + Grafo 0 | Grafo 0 ejecuta Fase 0 (SE_DIAG) + Fase 1 (SE_COMP); 2 interrupts HITL | Pantalla S2: diagnóstico + comprensión con acciones de confirmación |
| `ELICITANDO` | PO + Grafo 1 | Grafo 1 ejecuta loop de elicitación; InterruptHITL por cada tanda | Pantalla S3: chat de sesión + GI Borrador en construcción |
| `ELICITACION_COMPLETADA` | PO | PATCH estado + giArtefactoId; SesionElicitacion marcada CERRADA | Pantalla S4: resumen + botón de confirmación de cierre |
| `GI_BORRADOR` | — (auto) | Auto-avance al confirmar giArtefactoId | — (transición inmediata) |
| `DEFINIENDO_REQ_TECNICOS` | LT + Grafo 2 | Grafo 2 ejecuta loop técnico con 8 workers; NFRs y ADRs acumulados | Pantalla S5: sesión técnica + tabs Componentes/ADRs/NFRs |
| `GI_FINAL_PENDIENTE` | LT | Cola interna → PATCH estado; Grafo 2 completó | Pantalla S6: GI Final + DSR checklist 6 ítems |
| `REQ_TECNICOS_APROBADOS` | PO | PATCH con dsr_checklist todo true; HTTP 422 si algún ítem falla | Pantalla S7: GI Final read-only + botón "Generar HUs" |
| `GENERANDO_HU` | PO + Grafo 3 | Sub Planificador → plan → workers → HUs con Gherkin → loop iteración | Pantalla S8: cards HU + estado + criterios Gherkin |
| `HU_APROBADAS` | LT + Grafo 4 | LT selecciona batch → Grafo 4 genera PRD → LT revisa → HUs a CON_PRD | Pantalla S9 (batch selector) + S10 (PRD viewer) |
| `LISTA_PARA_DESARROLLO` | LT | PATCH valida todas HUs con CON_PRD; HTTP 422 si no | Pantalla S11: stats + tabla HUs con badges |

---

## 5. Arquitectura del sistema

### 5.1 Vista de contenedores (C4 Nivel 2)

```mermaid
flowchart LR
  subgraph ACTORES["Actores"]
    PO["Product Owner"]
    LT["Líder Técnico"]
  end

  subgraph SISTEMA["BotSquad Studio"]
    UI["Portal Web\nAngular 17+\nLazy loading + SSE"]
    API["API Backend\nFastAPI + SQLAlchemy\n+ Cola Celery/Redis"]
    MCP["MCP Server\nMemoria gobernada\nACL + audit + SSE"]
    G0["Grafo 0\nDiagnóstico\nOrquestador único"]
    G1["Grafo 1\nElicitación\n7 workers + Sub Crítico"]
    G2["Grafo 2\nDef. Técnica\n8 workers + Sub Crítico"]
    G3["Grafo 3\nGen. HU\nPlanif. + 7 workers"]
    G4["Grafo 4\nGen. PRD\n7 workers + Consist. + Red."]
    PG[("PostgreSQL 16\nFuente única de verdad")]
    REDIS[("Redis\nBroker de cola")]
  end

  LLM["Proveedor LLM\n(externo)"]

  PO --> UI
  LT --> UI
  UI -- "HTTPS / JSON\nJWT Auth" --> API
  MCP -- "SSE: interrupt_activo" --> UI
  UI -- "POST /hitl/responder" --> API
  API -- "SQLAlchemy async" --> PG
  API -- "Celery tasks" --> REDIS
  REDIS -- "Dispatch" --> G0
  REDIS -- "Dispatch" --> G1
  REDIS -- "Dispatch" --> G2
  REDIS -- "Dispatch" --> G3
  REDIS -- "Dispatch" --> G4
  G0 -- "MCP tools (ACL)" --> MCP
  G1 -- "MCP tools (ACL)" --> MCP
  G2 -- "MCP tools (ACL)" --> MCP
  G3 -- "MCP tools (ACL)" --> MCP
  G4 -- "MCP tools (ACL)" --> MCP
  MCP -- "SQL gobernado" --> PG
  G0 & G1 & G2 & G3 & G4 -- "LLM API calls" --> LLM
  REDIS -. "REANUDAR_GRAFO" .-> G0
  REDIS -. "REANUDAR_GRAFO" .-> G1
  REDIS -. "REANUDAR_GRAFO" .-> G2
  REDIS -. "REANUDAR_GRAFO" .-> G3
  REDIS -. "REANUDAR_GRAFO" .-> G4
```

---

### 5.2 Los dos canales — regla inviolable

La decisión de diseño más importante del sistema es la **separación estricta de dos canales de acceso a PostgreSQL**. Esta separación existe por razones de gobernanza, trazabilidad y seguridad — no por razones de rendimiento.

```mermaid
flowchart TB
  subgraph CANAL_APP["Canal Aplicación — estados y dominio CRUD"]
    UI2["Portal Angular"] -- "PATCH /features/fid/estado\nCRUD proyectos, features, HUs\nJWT requerido" --> API2["API Backend\nFastAPI"] -- "SQLAlchemy\nORM async" --> PG2[("PostgreSQL\nTablas de dominio")]
  end

  subgraph CANAL_AGENTE["Canal Agente — artefactos de memoria gobernada"]
    AG["LangGraph\n(cualquier grafo)"] -- "Tool calls MCP\nACL verifica tipoArtefacto\npor grafo" --> MCP2["MCP Server\nGobierno centralizado"] -- "SQL directo\nauditado + versionado" --> PG2
  end

  NOTA["REGLA: Los agentes NUNCA llaman la API.\nEl portal NUNCA llama MCP.\nMisma base de datos — dos contratos distintos.\nViolar esto es un bug de arquitectura."]

  CANAL_APP ~~~ NOTA
  CANAL_AGENTE ~~~ NOTA
```

**Por qué esta separación existe:**

El **Canal Aplicación** maneja datos que tienen dueño humano: el estado de una feature (`estadoFlujoFeature`), la aprobación de un DSR checklist, el feedback del LT sobre un PRD. Estos datos requieren autenticación JWT, autorización por rol (PO vs LT), y auditoría a nivel de usuario. El API Backend garantiza estas propiedades.

El **Canal Agente** maneja datos que tienen dueño de grafo: los artefactos producidos por los agentes (SE_DIAG, GI, HUs, PRDs). Estos datos requieren un control de acceso diferente — no por usuario humano sino por grafo. El Grafo 0 no debe poder escribir PRDs. El Grafo 4 no debe poder escribir diagnósticos. El MCP Server garantiza esta ACL por tipo de artefacto × grafo.

---

### 5.3 Componentes del Portal Angular

El portal es una Single Page Application Angular 17+ organizada en módulos por feature de negocio:

| Módulo | Pantallas | Responsabilidad |
|---|---|---|
| `ProyectosModule` | S0, S1 | Dashboard de proyectos, creación de features |
| `DiagnosticoModule` | S2 | Visualización de SE_DIAG + SE_COMP, confirmación HITL |
| `ElicitacionModule` | S3, S4 | Chat de sesión, GI Borrador en tiempo real, cierre de sesión |
| `DefTecnicaModule` | S5, S6, S7 | Sesión técnica LT, GI Final, DSR checklist, aprobación |
| `GeneracionHuModule` | S8 | Cards HU, criterios Gherkin, iteración PO |
| `HuAprobadasModule` | S9 | Tabla HUs, selector de batch, filtros |
| `PrdViewerModule` | S10 | PRD renderizado, chat Grafo 4, rutas LT |
| `VisorModule` | S11, S12 | Stats, tabla HUs con badges, visor de artefactos |

**Servicios core:**

- `AuthService` — JWT, refresh token, guards por rol (PO / LT)
- `HitlService` — Suscripción SSE al MCP, routing de interrupts por tipo al componente correcto
- `ApiService` — Cliente HTTP tipado con Pydantic schemas mapeados a TypeScript interfaces
- `FeatureStateService` — Signal store del estado actual de la feature activa

**Patrón de routing:**
```
/proyectos                    → ProyectosModule (lazy)
/proyectos/:pid/features/:fid → Ruta dinámica según estadoFlujoFeature
  DIAGNOSTICANDO              → DiagnosticoModule (lazy)
  ELICITANDO                  → ElicitacionModule (lazy)
  ...
```

El guard `FeatureStateGuard` redirige automáticamente al módulo correcto según `estadoFlujoFeature` actual — evitando que el PO acceda a la pantalla S5 si la feature está en `ELICITANDO`.

---

### 5.4 Componentes del API Backend

FastAPI organizado en routers por dominio:

| Router | Endpoints clave | Responsabilidad |
|---|---|---|
| `router_proyectos` | GET/POST /proyectos, GET /proyectos/{pid}/features | CRUD de proyectos y features |
| `router_features` | PATCH /features/{fid}/estado, GET /features/{fid}/gi, GET /features/{fid}/resumen | Estado, GI, resumen aggregado |
| `router_historias` | GET/PATCH /features/{fid}/historias, PATCH /historias/{hid} | HUs con Gherkin |
| `router_prd` | POST /features/{fid}/prds/generar, POST /prds/{prid}/feedback, PATCH /prds/{prid}/estado | Generación y aprobación de PRDs |
| `router_hitl` | GET /features/{fid}/hitl/activo, POST /features/{fid}/hitl/responder | Router HITL — interfaz del mecanismo de interrupt |

**Servicios internos:**

- `FeatureService` — Lógica de transición de estados, validaciones de dominio, DSR checklist
- `GrafoDispatcher` — Publica tareas Celery en Redis para disparar y reanudar grafos
- `MCPReader` — Lee artefactos de PostgreSQL escritos por MCP (lectura solamente, nunca escribe artefactos)

**La cola Celery/Redis tiene tres tipos de mensajes:**

| Tipo de mensaje | Cuándo se publica | Qué hace el consumer |
|---|---|---|
| `INICIAR_GRAFO_N` | API hace una transición de estado que dispara un grafo | Celery worker instancia el grafo, pasa el threadId, ejecuta hasta el primer interrupt |
| `REANUDAR_GRAFO` | API procesa `POST /hitl/responder` | Celery worker reanuda el grafo desde el interrupt con la respuesta del humano |
| `PATCH_ESTADO_INTERNO` | Un grafo publica una transición interna (ej. GI_FINAL_PENDIENTE) | Celery worker hace el PATCH de estado en la API usando service token |

---

### 5.5 Componentes del MCP Server

El MCP Server es el único componente que tiene acceso de escritura a los artefactos de agente en PostgreSQL. Expone 6 tools + 1 endpoint SSE:

| Tool | Grafos escritores | Tipos de artefacto que escribe |
|---|---|---|
| `tool_contexto` | Todos (lectura/escritura) | CONTEXTO_SESION |
| `tool_sesion` | Grafo 0 (SE_DIAG, SE_COMP), Grafo 1 (TandaPreguntas) | SE_DIAG, SE_COMP, TandaPreguntas, RespuestaHumano |
| `tool_interrupt_hitl` | Grafos 0-4 | InterruptHITL |
| `tool_gi` | Grafo 1 (GI_BORRADOR), Grafo 2 (GI_FINAL) | GI_BORRADOR, GI_FINAL (con nfrs[]) |
| `tool_plan_hu` | Grafo 3 | PlanDesarrollo, HistoriaUsuario (con CriterioGherkin[]) |
| `tool_prd` | Grafo 4 | PRD Markdown |

**El Gobierno ACL** verifica en cada llamada de escritura que el grafo solicitante tiene permiso para escribir el tipoArtefacto solicitado. Si no lo tiene, retorna error 403 y registra el intento en el log de auditoría.

**El endpoint SSE** (`GET /sse/features/{fid}`) es el canal de notificación al portal. Cuando `tool_interrupt_hitl` crea un nuevo interrupt, el MCP Server emite `{ event: "interrupt_activo", data: { tipo, featureId } }` a todos los clientes suscritos a esa feature.

---

### 5.6 Patrones de diseño aplicados

**Event-Driven State Machine:** El estado de una feature es una máquina de estados explícita. Cada transición tiene un trigger definido (botón del PO, cola interna, PATCH del LT), una validación (DSR checklist, CON_PRD), y un efecto (disparo de grafo, ACK de cola). No hay transiciones implícitas.

**CQRS parcial:** El API Backend tiene separación entre operaciones de escritura (PATCH estado, POST feature, POST PRD) y de lectura (GET gi, GET historias, GET resumen). Las lecturas de artefactos de agente son lectura directa de la tabla que el MCP escribió — no hay capa intermedia.

**Saga de proceso largo:** El flujo completo de una feature es una saga distribuida que puede durar días o semanas. Cada grafo es una transacción compensable. Si el Grafo 2 falla a mitad, el estado de la feature permanece en `DEFINIENDO_REQ_TECNICOS` y el LT puede relanzar el grafo.

**Interrupt-Resume Pattern:** El mecanismo HITL usa el patrón de interrupt nativo de LangGraph. El grafo escribe su estado completo en el checkpointer antes de pausarse. La reanudación restaura exactamente ese estado. No hay pérdida de contexto entre rounds.

---

## 6. Stack tecnológico

### 6.1 Portal — Angular 17+

**Elección:** Angular 17+ con standalone components, signals, y lazy loading por módulo de feature.

**Por qué Angular y no React o Vue:**
- Angular es un framework completo — incluye routing, HTTP client, forms, DI, y testing sin necesidad de elegir 20 librerías externas. Para un portal interno B2B con múltiples módulos de dominio, la estructura opinada de Angular es una ventaja, no una restricción.
- El guard system de Angular permite implementar `FeatureStateGuard` de forma declarativa, controlando qué rutas son accesibles según el rol del usuario y el estado de la feature.
- El soporte nativo de `EventSource` en el browser + la integración de Angular con RxJS hacen que la suscripción a SSE sea idiomática y fácil de manejar con `fromEvent`.
- El ecosistema de Angular Material provee componentes de tabla, sidebar, y formularios que se ajustan al diseño de las 13 pantallas del mockup.

**Alternativas descartadas:**
- *React:* Excelente para UIs dinámicas, pero requiere elegir el stack completo (router, state, forms, HTTP). Para un equipo que ya conoce Angular, el switch cost no justifica los beneficios.
- *Vue:* Más simple para proyectos pequeños, pero el ecosistema empresarial (testing, DI, lazy loading) es menos maduro que Angular para aplicaciones de esta complejidad.

**Desventajas conocidas de Angular:**
- Curva de aprendizaje más alta para desarrolladores nuevos
- Bundle inicial más pesado (mitigado con lazy loading por módulo)
- Los cambios de versión mayor requieren migración explícita (mitigado con la cadencia predecible de Angular)

---

### 6.2 API Backend — FastAPI

**Elección:** FastAPI con Pydantic v2, SQLAlchemy 2.x async, Alembic para migraciones.

**Por qué FastAPI:**
- **Rendimiento:** FastAPI es uno de los frameworks Python más rápidos (comparable a NodeJS Express), basado en Starlette y ASGI. Para un backend que recibe eventos de cola + requests del portal, el modelo async es esencial.
- **Tipado con Pydantic:** Los schemas Pydantic sirven como documentación viva (OpenAPI auto-generado), como validación de inputs, y como contratos entre el frontend TypeScript y el backend Python. El `dsr_checklist` body del PATCH de estado es un Pydantic model con validación automática.
- **Dependencias declarativas:** El sistema de dependencias de FastAPI (`Depends`) permite implementar la autenticación JWT, la verificación de rol (PO vs LT), y la verificación de estado de feature de forma reutilizable y testeable.
- **Soporte SSE nativo:** `StreamingResponse` en FastAPI con `EventSourceResponse` de `sse-starlette` provee el endpoint SSE del MCP Server de forma nativa.

**Alternativas descartadas:**
- *Django + DRF:* Más pesado, ORM síncrono por defecto, no diseñado para async-first. Para este caso de uso con cola Celery y SSE, FastAPI es mejor opción.
- *Flask:* Más simple pero menos opinado. Para una aplicación de esta complejidad, la estructura de FastAPI + routers + Pydantic es más mantenible.
- *Node/Express:* El stack de agentes (LangGraph, LangChain) es Python. Tener el backend en Python elimina la barrera de lenguaje y permite compartir modelos Pydantic entre el API y el MCP Server.

---

### 6.3 Cola de eventos — Celery + Redis

**Elección:** Celery como task queue, Redis como broker.

**Por qué Celery + Redis:**
- Los grafos LangGraph pueden ejecutarse por minutos u horas (depende del LLM y del número de rondas). No se pueden ejecutar en el request-response cycle del API Backend. Celery workers permiten ejecutarlos en background con reintentos automáticos.
- Redis como broker provee baja latencia para los mensajes de `REANUDAR_GRAFO` — cuando el PO responde una tanda, el grafo debe reanudar lo más rápido posible.
- Celery tiene soporte nativo para tareas de larga duración, reintentos con backoff exponencial, y monitoreo con Flower.

**Alternativas descartadas:**
- *RQ (Redis Queue):* Más simple que Celery pero menos features (sin reintentos configurables, sin chaining, sin monitoring integrado).
- *Kafka:* Overkill para este volumen. Kafka brilla con millones de mensajes por segundo y múltiples consumers. Para 10-50 grafos ejecutándose en paralelo, Celery + Redis es suficiente y más simple de operar.
- *asyncio directo:* No persiste las tareas. Si el proceso muere, los grafos en ejecución se pierden.

---

### 6.4 Grafos de agentes — LangGraph

**Elección:** LangGraph (Python) para todos los grafos.

**Por qué LangGraph:**
- **Interrupts nativos:** LangGraph tiene soporte de primera clase para interrupts HITL usando `interrupt()`. El grafo pausa en ese nodo, serializa su estado completo en el checkpointer (PostgreSQL), y puede reanudar exactamente desde ese punto cuando llega la respuesta del humano. Sin esto, implementar el mecanismo HITL requeriría escribir mucho código de estado manual.
- **Workers paralelos:** LangGraph soporta edges condicionales y nodos que ejecutan en paralelo. Los 7 workers del Grafo 1 ejecutan en paralelo y sus resultados se consolidan en el nodo Orquestador.
- **Stateful graphs:** Cada grafo tiene un `State` tipado que se actualiza en cada nodo. El Orquestador puede leer el estado acumulado de todos los workers para generar la tanda consolidada de preguntas.
- **Checkpointing:** LangGraph guarda el estado del grafo en cada paso. Esto permite reruns, debugging, y recuperación ante fallos.

**Alternativas descartadas:**
- *LangChain Agents directos:* No tienen soporte nativo para interrupts HITL ni para grafos con branches paralelos. Para este caso de uso con múltiples workers en paralelo y pausa/reanudación, LangGraph es la herramienta correcta.
- *Autogen:* Framework de Microsoft para multi-agent systems. Potente pero menos control sobre el grafo exacto de ejecución, y la integración con MCP Server custom sería más compleja.
- *CrewAI:* Más enfocado en role-playing agents. Menos control sobre el flujo de ejecución y los interrupts.

---

### 6.5 Capa de memoria — MCP Server (Python)

**Elección:** MCP Server custom en Python con gobierno ACL, auditoría y versionado.

**Por qué un MCP Server custom y no una base de datos genérica:**
- Los agentes no deben tener acceso directo a PostgreSQL. Si un grafo puede hacer SQL arbitrario, puede leer datos de otros proyectos, puede escribir en tablas que no le corresponden, y puede crear inconsistencias en el estado de la feature.
- El MCP Server actúa como API gobernada: define exactamente qué operaciones existen (`leer_gi`, `escribir_gi`, `crear_interrupt`), verifica la ACL antes de cada operación, registra cada escritura en el log de auditoría, y versiona los artefactos para poder recuperar versiones anteriores.
- El protocolo MCP (Model Context Protocol) de Anthropic define una interfaz estándar para que los LLMs llamen tools. Usar MCP como interfaz entre los grafos y la capa de persistencia es la forma idiomática de hacer que los agentes accedan a memoria gobernada.

---

### 6.6 Base de datos — PostgreSQL 16

**Elección:** PostgreSQL 16 como única base de datos para ambos canales.

**Por qué una sola base de datos y no dos:**
- El API Backend lee artefactos escritos por el MCP Server (ej: `GET /features/{fid}/gi` lee la tabla que el MCP escribió). Si hubiera dos bases de datos separadas, este read-cross no sería posible sin duplicación de datos o una capa de sincronización.
- PostgreSQL provee transacciones ACID que garantizan que cuando el MCP Server escribe una GI Final y actualiza el estado de la feature, ambas operaciones son atómicas.
- Un único PostgreSQL simplifica el backup, el monitoreo, y la operación en producción.

**Mitigación del riesgo de canal cruzado:**
- Las tablas de artefactos de agente tienen un role de PostgreSQL exclusivo asignado al MCP Server. El usuario de la API Backend no tiene permisos de escritura sobre esas tablas.
- Las tablas de dominio (features, proyectos, historias) tienen un role exclusivo asignado al API Backend. El usuario del MCP Server tiene permisos de lectura (para leer contexto) pero no de escritura.

---

### 6.7 Transporte real-time — SSE (Server-Sent Events)

**Elección:** SSE unidireccional desde MCP Server al portal.

**Por qué SSE y no WebSocket:**
- El canal de notificaciones es **unidireccional**: el MCP notifica al portal, el portal no envía mensajes al MCP. SSE es exactamente para este caso — WebSocket añade complejidad de bidireccionalidad innecesaria.
- SSE funciona sobre HTTP/1.1 y HTTP/2, no requiere upgrade de protocolo, y es compatible con proxies y load balancers estándar sin configuración especial.
- El browser tiene `EventSource` nativo que reconecta automáticamente si la conexión cae.
- Los eventos SSE son simples strings — no hay overhead de framing binario como en WebSocket.

**Desventaja conocida:**
- SSE no soporta múltiples canales sobre una sola conexión (solo hay un stream por URL). El portal mantiene una conexión SSE por feature activa. Para el caso de uso de este portal (1-2 features activas por usuario a la vez), esto es aceptable.

---

### 6.8 Estilos — CSS con BEM y diseño oscuro

**Elección:** CSS puro con arquitectura BEM, variables CSS para theming, diseño oscuro por defecto.

**Estructura de estilos:**
- Variables CSS globales para colores, tipografía y espaciado (definidas en `:root`)
- Componentes BEM: `.feature-card`, `.feature-card__header`, `.feature-card--aprobada`
- Layout responsivo con CSS Grid para las pantallas de dos paneles (S3, S5, S10)
- El mockup `frontend.pen` define todos los tokens visuales de referencia

---

## 7. Entidades de dominio

### 7.1 Diagrama de entidades completo

```mermaid
erDiagram
  Proyecto ||--o{ Feature : "contiene"
  Feature ||--o| SesionElicitacion : "tiene una"
  SesionElicitacion ||--o{ TandaPreguntas : "genera"
  TandaPreguntas ||--o| RespuestaHumano : "recibe"
  Feature ||--o{ ComponenteTecnico : "define"
  Feature ||--o{ ADR : "documenta"
  Feature ||--o{ NFR : "requiere"
  Feature ||--o| PlanDesarrollo : "produce"
  PlanDesarrollo ||--o{ HistoriaUsuario : "descompone en"
  HistoriaUsuario ||--o{ CriterioGherkin : "valida con"
  Feature ||--o{ PRD : "genera"
  PRD ||--o{ HistoriaUsuario : "cubre (via prd_historia)"
  Feature ||--o{ ArtefactoMemoriaAgente : "tiene (vía MCP)"
  ArtefactoMemoriaAgente ||--o{ VersionArtefacto : "versiona"
  InterruptHITL ||--|| Feature : "pertenece a"

  Proyecto {
    uuid id PK
    string nombre
    string descripcion
    uuid propietarioId FK
    timestamp creadoEn
  }

  Feature {
    uuid id PK
    uuid proyectoId FK
    uuid ltResponsableId FK
    string tituloIdea
    text descripcionIdea
    enum estadoFlujoFeature
    uuid giArtefactoId
    timestamp creadoEn
    timestamp actualizadoEn
  }

  SesionElicitacion {
    uuid id PK
    uuid featureId FK
    enum estado
    int numeroRondas
    timestamp iniciada
    timestamp cerrada
  }

  TandaPreguntas {
    uuid id PK
    uuid sesionId FK
    int numeroRonda
    jsonb preguntasPorWorker
    enum estado
    timestamp creadaEn
  }

  RespuestaHumano {
    uuid id PK
    uuid tandaId FK
    uuid actorid FK
    jsonb respuestas
    timestamp respondidaEn
  }

  ComponenteTecnico {
    uuid id PK
    uuid featureId FK
    string nombre
    text responsabilidad
    string[] tecnologias
    timestamp creadoEn
  }

  ADR {
    uuid id PK
    uuid featureId FK
    string titulo
    text contexto
    jsonb alternativas
    text decisionElegida
    text consecuencias
    enum estado
    timestamp creadoEn
  }

  NFR {
    uuid id PK
    uuid featureId FK
    string metrica
    float valor
    string unidad
    enum tipo
    enum estado
    timestamp creadoEn
  }

  PlanDesarrollo {
    uuid id PK
    uuid featureId FK
    jsonb componentesDesarrollo
    int totalHusEstimadas
    enum estado
    timestamp creadoEn
  }

  HistoriaUsuario {
    uuid id PK
    uuid planDesarrolloId FK
    string titulo
    text descripcion
    string worker
    string componenteDesarrollo
    enum estado
    string comentarioPO
    timestamp creadaEn
  }

  CriterioGherkin {
    uuid id PK
    uuid huId FK
    enum escenario
    text dado
    text cuando
    text entonces
  }

  PRD {
    uuid id PK
    uuid featureId FK
    text contenidoMarkdown
    string[] huIdsNota
    enum estado
    int version
    timestamp creadoEn
    timestamp aprobadoEn
  }

  InterruptHITL {
    uuid id PK
    uuid featureId FK
    string grafoId
    string threadId
    enum tipo
    enum estado
    jsonb payload
    jsonb respuesta
    timestamp creadoEn
    timestamp respondidoEn
  }
```

---

### 7.2 Reglas de negocio por entidad

#### Feature

| Invariante | Descripción |
|---|---|
| `estadoFlujoFeature` sigue la máquina de estados | No se puede saltar estados. La transición `BORRADOR → GI_FINAL_PENDIENTE` directamente no existe. |
| `ltResponsableId` requerido antes de DIAGNOSTICANDO | Una feature sin LT asignado no puede iniciar el diagnóstico. |
| `giArtefactoId` requerido para ELICITACION_COMPLETADA | La feature no puede cerrar la elicitación sin un artefacto GI en MCP. |
| DSR checklist para REQ_TECNICOS_APROBADOS | Los 6 ítems deben ser true. HTTP 422 con `item_fallido` si alguno falla. |
| Todas las HUs con CON_PRD para LISTA_PARA_DESARROLLO | Validado en el PATCH. HTTP 422 si hay HUs sin PRD. |

#### NFR — Non-Functional Requirement

| Campo | Regla |
|---|---|
| `valor` | Número decimal, > 0. No se aceptan strings vacíos ni "TBD". |
| `tipo` | Enum: `LATENCIA`, `DISPONIBILIDAD`, `THROUGHPUT`, `SEGURIDAD` |
| `unidad` | String libre pero el Sub Crítico verifica coherencia (ms para latencia, % para disponibilidad, tps para throughput) |
| `estado` | `BORRADOR` → `CONFIRMADO`. Solo pasa a CONFIRMADO cuando el LT aprueba el DSR ítem 1. |

#### CriterioGherkin

| Campo | Regla |
|---|---|
| `escenario` | Enum: `EXITOSO`, `ERROR`, `REGLA_NEGOCIO`. Los tres deben estar presentes. |
| `dado`, `cuando`, `entonces` | Strings no vacíos. El Sub Crítico del Grafo 3 verifica que cada campo tenga contenido sustantivo (no solo "dado que algo"). |
| Mínimo por HU | Cada `HistoriaUsuario` debe tener ≥ 3 `CriterioGherkin`, uno de cada tipo. Violar esto bloquea el avance del Grafo 3. |

#### InterruptHITL

| Campo | Regla |
|---|---|
| `tipo` | Solo el grafo correspondiente puede crear cada tipo. Grafo 0 solo crea `DIAGNOSTICO_REVISION` y `COMPRENSION_REVISION`. |
| `estado` | `PENDIENTE → RESPONDIDO`. Solo la API Backend (Router HITL) puede marcar como RESPONDIDO. |
| Un interrupt activo por feature | Si ya existe un interrupt PENDIENTE para una feature, el grafo no puede crear otro. El MCP Server retorna 409. |
| `threadId` | Identifica la sesión exacta del grafo. Requerido para la reanudación correcta. |

#### ADR

| Campo | Regla |
|---|---|
| `alternativas` | jsonb con estructura `[{ titulo, pros: [], contras: [] }]`. Mínimo 2 elementos. |
| `estado` | `BORRADOR → APROBADO`. El LT aprueba durante el DSR checklist. |
| Tradeoffs explícitos | El Sub Crítico del Grafo 2 verifica que cada ADR tenga al menos un `pro` y un `contra` documentados por alternativa. |

---

### 7.3 Enumeraciones de dominio

```
EstadoFlujoFeature:
  BORRADOR | DIAGNOSTICANDO | ELICITANDO | ELICITACION_COMPLETADA |
  GI_BORRADOR | DEFINIENDO_REQ_TECNICOS | GI_FINAL_PENDIENTE |
  REQ_TECNICOS_APROBADOS | GENERANDO_HU | HU_APROBADAS | LISTA_PARA_DESARROLLO

TipoInterruptHITL:
  DIAGNOSTICO_REVISION | COMPRENSION_REVISION | TANDA_PREGUNTAS |
  PLAN_REVISION | HU_REVISION | PRD_REVISION

EstadoInterruptHITL:
  PENDIENTE | RESPONDIDO

TipoNFR:
  LATENCIA | DISPONIBILIDAD | THROUGHPUT | SEGURIDAD

EscenarioGherkin:
  EXITOSO | ERROR | REGLA_NEGOCIO

EstadoHistoriaUsuario:
  BORRADOR | EN_REVISION | APROBADA | EN_ITERACION | CON_PRD

EstadoSesionElicitacion:
  ACTIVA | CERRADA

EstadoADR:
  BORRADOR | APROBADO

EstadoNFR:
  BORRADOR | CONFIRMADO

EstadoPRD:
  EN_GENERACION | EN_REVISION | APROBADO
```

---

### 7.4 Schema SQL simplificado

```sql
-- Canal Aplicación (acceso: API Backend con role api_app)
CREATE TABLE proyectos (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  nombre TEXT NOT NULL,
  descripcion TEXT,
  propietario_id UUID NOT NULL REFERENCES usuarios(id),
  creado_en TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE features (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  proyecto_id UUID NOT NULL REFERENCES proyectos(id),
  lt_responsable_id UUID REFERENCES usuarios(id),
  titulo_idea TEXT NOT NULL,
  descripcion_idea TEXT NOT NULL,
  estado_flujo_feature TEXT NOT NULL DEFAULT 'BORRADOR',
  gi_artefacto_id UUID,
  creado_en TIMESTAMPTZ DEFAULT NOW(),
  actualizado_en TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE interrupts_hitl (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  feature_id UUID NOT NULL REFERENCES features(id),
  grafo_id TEXT NOT NULL,
  thread_id TEXT NOT NULL,
  tipo TEXT NOT NULL,
  estado TEXT NOT NULL DEFAULT 'PENDIENTE',
  payload JSONB,
  respuesta JSONB,
  creado_en TIMESTAMPTZ DEFAULT NOW(),
  respondido_en TIMESTAMPTZ
);

-- Canal Agente (acceso: MCP Server con role mcp_agent)
CREATE TABLE artefactos_memoria_agente (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  feature_id UUID NOT NULL REFERENCES features(id),
  grafo_id TEXT NOT NULL,
  tipo_artefacto TEXT NOT NULL,
  contenido JSONB NOT NULL,
  version INTEGER NOT NULL DEFAULT 1,
  creado_en TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE nfrs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  feature_id UUID NOT NULL REFERENCES features(id),
  metrica TEXT NOT NULL,
  valor NUMERIC NOT NULL,
  unidad TEXT NOT NULL,
  tipo TEXT NOT NULL,
  estado TEXT NOT NULL DEFAULT 'BORRADOR',
  creado_en TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE historias_usuario (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plan_desarrollo_id UUID NOT NULL REFERENCES planes_desarrollo(id),
  titulo TEXT NOT NULL,
  descripcion TEXT NOT NULL,
  worker TEXT NOT NULL,
  componente_desarrollo TEXT,
  estado TEXT NOT NULL DEFAULT 'BORRADOR',
  comentario_po TEXT,
  creado_en TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE criterios_gherkin (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  hu_id UUID NOT NULL REFERENCES historias_usuario(id),
  escenario TEXT NOT NULL,
  dado TEXT NOT NULL,
  cuando TEXT NOT NULL,
  entonces TEXT NOT NULL
);
```

---

## 8. Pantallas y entregables

El mockup completo está en `frontend.pen`. Las pantallas principales están en `y=0`; las variantes de pestañas están en `y=1000`, `y=2000`, etc., en el mismo `x` que su pantalla padre.

---

### Entregable 1 — S0: Dashboard de Proyectos

**Frame:** `N91mg` | **Actor:** PO / LT | **x:** 0, **y:** 0

#### Qué muestra y por qué

El dashboard es la pantalla de entrada al sistema. Un usuario que llega por primera vez ve la lista de sus proyectos en el sidebar y un área central con las features activas de cada proyecto. El diseño prioriza el contexto de trabajo actual — el usuario necesita ver de un vistazo en qué estado está cada feature y quién es el actor responsable en este momento.

#### Componentes Angular

- `DashboardComponent` — contenedor principal con layout de dos columnas
- `ProyectoSidebarComponent` — lista de proyectos con contador de features activas por estado
- `FeatureCardComponent` — card individual con título, estado, actor actual, tiempo en estado, barra de progreso del flujo
- `NuevaFeatureButtonComponent` — botón flotante que navega a S1

#### Servicios Angular

- `ProyectosService.listarProyectos()` → `GET /proyectos` — lista proyectos del usuario autenticado
- `FeaturesService.listarFeatures(proyectoId)` → `GET /proyectos/{pid}/features` — features con `estadoFlujo` actual

#### Endpoints backend

| Método | Endpoint | Respuesta |
|---|---|---|
| GET | `/proyectos` | `Proyecto[]` con `id, nombre, descripcion, totalFeatures` |
| GET | `/proyectos/{pid}/features` | `Feature[]` con `id, tituloIdea, estadoFlujoFeature, ltResponsable, creadoEn` |
| POST | `/proyectos` | `Proyecto` creado |

#### Casos de borde

- Sin proyectos: empty state con botón "Crear primer proyecto"
- Sin features en un proyecto: empty state con botón "Nueva feature"
- Feature en estado de error (grafo fallido): badge de alerta en la card con opción de relanzar

---

### Entregable 2 — S1: Crear Feature (BORRADOR)

**Frame:** `Gy4qX` | **Actor:** PO | **x:** 1540, **y:** 0

#### Qué muestra y por qué

Formulario de creación de feature. El PO tiene una idea y necesita registrarla con suficiente contexto para que el Grafo 0 pueda hacer un diagnóstico de calidad. El formulario no pide más de lo necesario — título, descripción, proyecto y LT responsable.

#### Componentes Angular

- `CrearFeatureComponent` — formulario reactivo con validación
- `ProyectoSelectorComponent` — dropdown de proyectos del usuario
- `LtSelectorComponent` — dropdown de LTs disponibles en el proyecto
- `DescripcionIdeaComponent` — textarea expandible con contador de caracteres (mínimo 50, máximo 500)

#### Servicios Angular

- `FeaturesService.crearFeature(proyectoId, dto)` → `POST /proyectos/{pid}/features`
- `FeaturesService.iniciarDiagnostico(featureId)` → `PATCH /features/{fid}/estado { estado: "DIAGNOSTICANDO" }`

#### Endpoints backend

| Método | Endpoint | Body | Respuesta |
|---|---|---|---|
| POST | `/proyectos/{pid}/features` | `{ tituloIdea, descripcionIdea, ltResponsableId }` | `Feature` con `id, estadoFlujoFeature: "BORRADOR"` |
| PATCH | `/features/{fid}/estado` | `{ estado: "DIAGNOSTICANDO" }` | `Feature` actualizada; Grafo 0 disparado |

#### Lógica del backend en la transición BORRADOR → DIAGNOSTICANDO

1. `FeatureService` verifica que el `ltResponsableId` existe y pertenece al proyecto
2. `FeatureService` actualiza `estadoFlujoFeature = DIAGNOSTICANDO`
3. `GrafoDispatcher` publica `INICIAR_GRAFO_0 { featureId, threadId }` en la cola Celery
4. Celery worker instancia el Grafo 0 y ejecuta hasta el primer interrupt

---

### Entregable 3 — S2: Diagnóstico y Comprensión (DIAGNOSTICANDO)

**Frame:** `lfTAM` | **Actor:** PO | **x:** 3080, **y:** 0

#### Qué muestra y por qué

Esta pantalla tiene dos fases secuenciales en la misma vista. Primero el PO ve el diagnóstico (Fase 0); cuando lo confirma, aparece la comprensión (Fase 1). El PO necesita ver claramente qué vacíos detectó el agente y poder corregir antes de que el sistema avance.

#### Componentes Angular

- `DiagnosticoComponent` — contenedor principal
- `DiagnosticoPanelComponent` — muestra SE_DIAG: vacíos, supuestos, contradicciones, alcance ambiguo
- `AccionesDiagnosticoComponent` — botones "Confirmar diagnóstico" / "Solicitar corrección" + textarea de corrección
- `ComprensionPanelComponent` — muestra SE_COMP: qué, objetivo, valor, alcance, dependencias (aparece tras confirmar diagnóstico)
- `AccionesComprensionComponent` — botones "Aprobar comprensión" / "Solicitar ajustes" + textarea de ajustes
- `InterruptStatusComponent` — indicador de qué interrupt HITL está activo (DIAGNOSTICO_REVISION o COMPRENSION_REVISION)

#### Servicios Angular

- `HitlService.getInterruptActivo(featureId)` → `GET /features/{fid}/hitl/activo`
- `DiagnosticoService.getDiagnostico(featureId)` → `GET /features/{fid}/diagnostico` (lee SE_DIAG + SE_COMP)
- `HitlService.responder(featureId, respuesta)` → `POST /features/{fid}/hitl/responder`

#### SSE — cómo llega la notificación

El `HitlService` mantiene una suscripción SSE activa a `/sse/features/{fid}`. Cuando el Grafo 0 completa SE_DIAG y escribe el interrupt, el portal recibe `{ event: "interrupt_activo", data: { tipo: "DIAGNOSTICO_REVISION" } }`. El `HitlService` emite un Observable que el `DiagnosticoComponent` escucha para recargar el panel con el contenido nuevo.

#### Endpoints backend

| Método | Endpoint | Descripción |
|---|---|---|
| GET | `/features/{fid}/hitl/activo` | Interrupt PENDIENTE actual: tipo + payload |
| GET | `/features/{fid}/diagnostico` | SE_DIAG + SE_COMP del Grafo 0 vía MCPReader |
| POST | `/features/{fid}/hitl/responder` | Body: `{ interruptId, respuesta: { accion: "CONFIRMAR" o "CORREGIR", comentario? } }` |

---

### Entregable 4 — S3: Sesión de Elicitación (ELICITANDO)

**Frame:** `O81eT` | **Actor:** PO | **x:** 4620, **y:** 0
**Variantes:** `L9NY7` (y=1000) Sesión completa | `Rq4Qg` (y=2000) Contexto acumulado

#### Qué muestra y por qué

Layout de dos paneles. Panel izquierdo: el chat de la sesión de elicitación — historial de tandas anteriores + la tanda activa con las preguntas de cada worker. Panel derecho: la GI Borrador en construcción, actualizada en tiempo real a medida que el PO responde.

El PO necesita ver simultáneamente las preguntas que debe responder y el artefacto que se está construyendo — esto le da contexto para responder mejor y le permite ver cómo sus respuestas se incorporan al documento.

#### Componentes Angular

- `ElicitacionComponent` — layout de dos columnas (CSS Grid)
- `ChatSesionComponent` — historial scrolleable de tandas previas + tanda activa
- `TandaPreguntasComponent` — lista de preguntas por worker con campo de respuesta por pregunta
- `SubAgenteIndicadorComponent` — badge por worker activo en la ronda actual
- `GiBorradorPanelComponent` — GI Borrador renderizada (secciones dinámicas por disponibilidad)
- `RondaIndicadorComponent` — "Ronda N de elicitación — Sub Crítico: X ítems pendientes"

#### Variante L9NY7 — Sesión de Elicitación completa

Muestra el historial completo de todas las tandas de la sesión con expansión/colapso por ronda. Útil para el PO que quiere revisar qué respondió en rondas anteriores antes de responder la actual.

#### Variante Rq4Qg — Contexto acumulado

Muestra el contexto acumulado de la sesión: SE_DIAG + SE_COMP + resumen de rondas completadas. Útil para el PO que quiere recordar qué acordó con el agente antes de esta sesión.

#### Endpoints backend

| Método | Endpoint | Descripción |
|---|---|---|
| GET | `/features/{fid}/hitl/activo` | Tanda activa con preguntas por worker |
| GET | `/features/{fid}/sesion-elicitacion` | Historial completo de tandas |
| GET | `/features/{fid}/gi` | GI Borrador parcial para panel derecho |
| POST | `/features/{fid}/hitl/responder` | Body: `{ interruptId, respuesta: { respuestasPorWorker: {...} } }` |

---

### Entregable 5 — S4: Cierre de Elicitación (ELICITACION_COMPLETADA)

**Frame:** `1yvU1` | **Actor:** PO | **x:** 6160, **y:** 0

#### Qué muestra y por qué

El Sub Crítico aprobó el cierre. Esta pantalla es una confirmación explícita — el PO ve el resumen de la sesión completa (cuántas rondas, cuántos ítems cubiertos por cada sub-agente) y la GI Borrador final antes de confirmar el cierre definitivo.

La acción de cierre es irreversible — una vez confirmada, la sesión queda `CERRADA` y la feature avanza a `GI_BORRADOR`.

#### Componentes Angular

- `CierreElicitacionComponent`
- `ResumenSesionComponent` — stats: rondas, preguntas por worker, ítems cerrados por Sub Crítico
- `GiBorradorFinalComponent` — GI Borrador completa en modo lectura
- `ConfirmarCierreComponent` — botón prominente con confirmación de dos pasos (click + modal de confirmación)

#### Endpoints backend

| Método | Endpoint | Body | Efecto |
|---|---|---|---|
| PATCH | `/features/{fid}/estado` | `{ estado: "ELICITACION_COMPLETADA", giArtefactoId: "uuid" }` | Cierra sesión + auto-avanza a GI_BORRADOR |

---

### Entregable 6 — S5: Definición de Requisitos Técnicos (DEFINIENDO_REQ_TECNICOS)

**Frame:** `HIyB0` | **Actor:** LT | **x:** 7700, **y:** 0
**Variantes:** `0KMZm` (y=1000) Componentes | `ycr3N` (y=2000) ADRs | `euJ0A` (y=3000) NFRs

#### Qué muestra y por qué

El LT es el actor principal de esta pantalla. A diferencia del PO que respondía preguntas funcionales, el LT responde preguntas técnicas del Grafo 2 y ve cómo se va construyendo la GI Final con componentes técnicos, ADRs y NFRs.

El layout es similar a S3: panel izquierdo para la sesión técnica HITL, panel derecho para la GI Final en construcción con sus tres secciones principales accesibles por pestañas.

#### Componentes Angular

- `DefTecnicaComponent` — layout de dos columnas
- `SesionTecnicaComponent` — chat HITL del LT con Grafo 2
- `GiFinalPanelComponent` — contenedor de la GI Final con pestañas
  - `ComponentesTecnicosTabComponent` — lista de ComponentesTecnicos con responsabilidades
  - `AdrsTabComponent` — lista de ADRs con alternativas y tradeoffs expandibles
  - `NfrsTabComponent` — tabla de NFRs con valor numérico, unidad, tipo y estado

#### Variante euJ0A — NFRs en detalle

Tabla con columnas: Métrica | Valor | Unidad | Tipo | Estado. Cada fila tiene un badge de estado (BORRADOR / CONFIRMADO) y un botón de edición inline para que el LT corrija valores que el Sub Arquitecto propuso.

#### Endpoints backend

| Método | Endpoint | Descripción |
|---|---|---|
| GET | `/features/{fid}/hitl/activo` | Preguntas técnicas activas del Grafo 2 |
| GET | `/features/{fid}/componentes-tecnicos` | `ComponenteTecnico[]` |
| GET | `/features/{fid}/adrs` | `ADR[]` con `alternativas[]` |
| GET | `/features/{fid}/nfrs` | `NFR[]` con valor numérico |
| POST | `/features/{fid}/hitl/responder` | Respuestas técnicas del LT por worker |

---

### Entregable 7 — S6: GI Final Pendiente + DSR (GI_FINAL_PENDIENTE)

**Frame:** `vT7t7` | **Actor:** LT | **x:** 9240, **y:** 0
**Variantes:** `OhdfV` (y=1000) NFRs CONFIRMADO | `bKHEs` (y=2000) Modal DSR

#### Qué muestra y por qué

Esta es la pantalla de revisión final del LT antes de que la feature pase al PO. El LT ve la GI Final completa y el DSR checklist. Ningún ítem del checklist puede ser rojo — el botón "Aprobar" está deshabilitado hasta que todos sean verdes.

El diseño del DSR checklist es deliberadamente visual: cada ítem tiene un icono verde o rojo, una descripción de la condición que debe cumplirse, y un enlace a la sección de la GI donde se verifica. El LT no tiene que recordar los 6 ítems — los ve todos de un vistazo.

#### Componentes Angular

- `GiFinalRevisionComponent`
- `GiFinalDisplayComponent` — GI Final renderizada (solo lectura)
- `DsrChecklistComponent` — 6 ítems con estado verde/rojo, descripción y link a sección
- `AccionesGiFinalComponent` — "Aprobar GI Final" (disabled si DSR incompleto) + "Solicitar ajustes"

#### Variante bKHEs — Modal DSR

Modal que muestra los 6 ítems con su descripción completa, la condición técnica que se verifica, y el estado actual. Para ítems en rojo, muestra exactamente qué falta para que pase a verde.

#### Endpoint backend crítico — el PATCH con dsr_checklist

```
PATCH /features/{fid}/estado
Body:
{
  "estado": "REQ_TECNICOS_APROBADOS",
  "dsr_checklist": {
    "nfrs_con_valores": true,
    "adrs_aprobados": true,
    "componentes_definidos": true,
    "sin_tbds": true,
    "sesion_cerrada": true,
    "sub_critico_aprobado": true
  }
}

Respuesta 422 si algún ítem es false:
{
  "detail": "DSR checklist incompleto",
  "item_fallido": "nfrs_con_valores",
  "descripcion": "Existen 2 NFRs con valor 0 o sin valor numérico"
}
```

---

### Entregable 8 — S7: Requisitos Técnicos Aprobados (REQ_TECNICOS_APROBADOS)

**Frame:** `fwZNY` | **Actor:** PO | **x:** 10780, **y:** 0

#### Qué muestra y por qué

Esta pantalla es la "sala de espera" del PO — el LT aprobó la GI Final y ahora el PO puede ver el resultado técnico aprobado antes de lanzar la generación de HUs.

El botón "Generar Historias de Usuario" es el call-to-action principal y debe ser visualmente prominente. El PO ya hizo su trabajo en la elicitación; este botón es la acción de "ahora que el LT confirmó que esto es técnicamente viable, vamos a descomponerlo en historias".

#### Componentes Angular

- `ReqTecnicosAprobadosComponent`
- `GiFinalReadonlyComponent` — GI Final completa en solo lectura
- `DsrChecklistGreenComponent` — DSR checklist con todos los ítems en verde (visualización de confirmación)
- `GenerarHusButtonComponent` — botón prominente con spinner durante el dispatch

#### Endpoints backend

| Método | Endpoint | Descripción |
|---|---|---|
| GET | `/features/{fid}/gi` | GI Final completa con `nfrs[]` |
| PATCH | `/features/{fid}/estado` | `{ estado: "GENERANDO_HU" }` → dispara Grafo 3 |

---

### Entregable 9 — S8: Generación de Historias de Usuario (GENERANDO_HU)

**Frame:** `8g0b2` | **Actor:** PO | **x:** 12320, **y:** 0
**Variante:** `cDPUp` (y=1000) Plan de Desarrollo

#### Qué muestra y por qué

Esta pantalla tiene dos fases visuales:

**Fase de plan:** El Sub Planificador presenta el plan de desarrollo. El PO ve los componentes propuestos y la estimación de HUs por componente. Puede aprobar o pedir ajustes.

**Fase de HUs:** Una vez aprobado el plan, los workers generan las HUs. El PO ve cards individuales por HU, cada una expandible para ver los criterios Gherkin. Puede marcar cada HU como APROBADA (check verde) o EN_ITERACION (icono de edición + campo de comentario).

#### Componentes Angular

- `GeneracionHuComponent` — contenedor con router de fases (plan / hu-review)
- `PlanDesarrolloComponent` — visualización del plan con componentes y estimaciones
- `HuCardComponent` — card expandible con título, descripción, worker asignado, estado, criterios Gherkin
- `CriterioGherkinComponent` — visualización de dado/cuando/entonces por escenario
- `HuReviewActionsComponent` — "Aprobar HU" / "Marcar para iteración" + campo de comentario
- `SetAprobadoButtonComponent` — aparece cuando todas las HUs están APROBADA

#### Endpoints backend

| Método | Endpoint | Descripción |
|---|---|---|
| GET | `/features/{fid}/hitl/activo` | Interrupt de plan (PLAN_REVISION) o de HU set (HU_REVISION) |
| GET | `/features/{fid}/historias` | `HistoriaUsuario[]` con `criteriosAceptacion: CriterioGherkin[]` |
| PATCH | `/historias/{hid}` | `{ estado: "APROBADA" o "EN_ITERACION", comentarioPO? }` |
| POST | `/features/{fid}/hitl/responder` | Respuesta al interrupt de plan o de set de HUs |
| PATCH | `/features/{fid}/estado` | `{ estado: "HU_APROBADAS" }` cuando todas las HUs están APROBADA |

---

### Entregable 10 — S9: HUs Aprobadas — Selector de Batch (HU_APROBADAS)

**Frame:** `VxzXZ` | **Actor:** LT | **x:** 13860, **y:** 0

#### Qué muestra y por qué

El LT necesita seleccionar qué HUs incluir en el próximo PRD. No necesariamente generará un solo PRD para todas las HUs — puede hacer batches temáticos (ej: todas las HUs de backend primero, luego las de frontend).

La pantalla tiene una tabla con checkboxes, filtros por estado (Sin PRD / Con PRD / Todas) y un panel de instrucciones con el contador de progreso.

#### Componentes Angular

- `HuAprobadasComponent`
- `HuTablaComponent` — tabla con columnas: checkbox, ID, Título, Componente, Worker, Estado (con badge CON_PRD si aplica)
- `FiltrosHuComponent` — filtros por estado
- `BatchSelectorActionsComponent` — contador "X HUs seleccionadas" + botón "Generar PRD para batch"
- `ProgresoStatsComponent` — "N HUs sin PRD / M HUs con PRD"

#### Endpoints backend

| Método | Endpoint | Descripción |
|---|---|---|
| GET | `/features/{fid}/historias` | `HistoriaUsuario[]` con `estado` (incluye CON_PRD) |
| POST | `/features/{fid}/prds/generar` | `{ huIds: ["uuid1", "uuid2", ...] }` → INSERT PRD + dispara Grafo 4 |

---

### Entregable 11 — S10: PRD Viewer (HITL Grafo 4)

**Frame:** `6gdTc` | **Actor:** LT | **x:** 15400, **y:** 0
**Variantes:** `o4TO9` (y=1000) Criterios AC | `0aRRZ` (y=2000) Flujos UX | `aZNOq` (y=3000) Conflictos

#### Qué muestra y por qué

El PRD Viewer es la pantalla más compleja del portal. Tiene tres paneles:
- **Izquierdo:** Chat del Grafo 4 — historial de iteraciones, mensajes del Sub Redactor, estado actual del grafo
- **Central:** PRD en Markdown renderizado — el documento que el LT debe revisar y aprobar
- **Derecho:** API Spec — los endpoints definidos en el PRD, disponibles para revisión técnica rápida

Las tres rutas del LT (Aprobar / Revisión puntual / Reconstruir) están siempre visibles en la zona de acción inferior del panel central.

#### Variante aZNOq — Mapa de conflictos

Muestra el análisis del Sub Consistencia: tabla de conflictos detectados con el PRD actual vs PRDs anteriores. Cada fila tiene: tipo de conflicto (duplicación / contradicción / superposición), descripción, PRD afectado, y estado de resolución (RESUELTO / EXCLUIDO / PENDIENTE).

#### Endpoints backend

| Método | Endpoint | Descripción |
|---|---|---|
| GET | `/features/{fid}/hitl/activo` | Interrupt PRD_REVISION activo |
| GET | `/prds/{prid}` | PRD completo con contenido Markdown |
| POST | `/features/{fid}/hitl/responder` | LT aprueba el PRD |
| POST | `/prds/{prid}/feedback` | `{ tipo: "REVISION_PUNTUAL" o "RECONSTRUIR", notas: {...} }` |
| PATCH | `/prds/{prid}/estado` | `{ estado: "APROBADO" }` → HUs del batch a CON_PRD |

---

### Entregable 12 — S11: Lista para Desarrollo (LISTA_PARA_DESARROLLO)

**Frame:** `0cs8x` | **Actor:** LT | **x:** 16940, **y:** 0

#### Qué muestra y por qué

Esta es la pantalla de cierre de una feature. El LT ve el estado final: todas las HUs tienen PRD aprobado, todos los artefactos están completos. La acción de "Marcar feature lista para desarrollo" es el último paso antes de entregar al equipo de desarrollo.

#### Componentes Angular

- `ListaParaDesarrolloComponent`
- `StatsResumenComponent` — N HUs, M PRDs aprobados, K componentes técnicos, P ADRs
- `GiFinalMiniComponent` — GI Final compacta con NFRs
- `AdrsResumenComponent` — ADRs resumidos (título + decisión elegida)
- `HusTablaFinalComponent` — tabla de HUs con badges CON_PRD + indicador de criterios Gherkin (3/3)
- `MarcarListaButtonComponent` — bloquea si hay HUs sin PRD; muestra error de validación

#### Endpoint backend con validación

```
PATCH /features/{fid}/estado
Body: { "estado": "LISTA_PARA_DESARROLLO" }

Respuesta 422 si hay HUs sin PRD:
{
  "detail": "Feature no puede marcarse lista para desarrollo",
  "motivo": "Existen 3 historias de usuario sin PRD aprobado",
  "husSinPrd": ["uuid1", "uuid2", "uuid3"]
}
```

---

### Entregable 13 — S12: Visor de Artefactos

**Frame:** `np5P0` | **Actor:** PO / LT | **x:** 18480, **y:** 0

#### Qué muestra y por qué

El Visor de Artefactos es el archivo histórico de una feature. Disponible desde el estado `GI_BORRADOR` en adelante. Tanto el PO como el LT pueden navegar por todos los artefactos producidos: GI Final (con NFRs), HUs agrupadas por componente, y PRDs con sus HUs cubiertas y criterios Gherkin.

Es la pantalla a la que llega un desarrollador nuevo que quiere entender el contexto completo de una feature antes de implementarla.

#### Componentes Angular

- `VisorArtefactosComponent`
- `VisorSidebarComponent` — navegación por secciones: GI Final / HUs / PRDs
- `GiFinalVisorComponent` — GI Final con sección de NFRs destacada y ADRs expandibles
- `HusAgrupadasComponent` — HUs agrupadas por componente de desarrollo
- `HuDetalleComponent` — HU individual con criterios Gherkin + enlace al PRD que la cubre
- `PrdsListaComponent` — lista de PRDs con las HUs que cubre cada uno

#### Endpoints backend

| Método | Endpoint | Descripción |
|---|---|---|
| GET | `/features/{fid}/resumen` | Vista agregada: GI, componentes, ADRs, NFRs, HUs, PRDs |
| GET | `/features/{fid}/historias?agrupar=componente` | HUs agrupadas por `componenteDesarrollo` |
| GET | `/features/{fid}/prds?incluir=historias` | PRDs con `historias[]` cubiertas y sus CriterioGherkin[] |

---

## 9. Roadmap de entrega

### 9.1 Estructura del roadmap

**Sprints de 2 semanas — 40 horas de capacidad cada sprint**
**Total: 10 sprints (Sprints 0–9) = 20 semanas = 400 horas**

Cada sprint incluye:
- Capa frontend Angular (pantalla correspondiente)
- Capa backend FastAPI (endpoints correspondientes)
- Capa de grafo LangGraph si aplica
- Criterios de aceptación verificables al final del sprint

---

### Sprint 0 — Infraestructura base (Semanas 1–2, 40h)

**Objetivo:** Tener el entorno local funcional con todos los servicios levantados, el schema de base de datos inicial, y la autenticación JWT operativa.

**Entregables técnicos:**
- Docker Compose con todos los servicios: PostgreSQL 16, Redis, FastAPI, Angular, MCP Server, Celery worker
- Schema PostgreSQL inicial con tablas de dominio + roles separados (api_app vs mcp_agent)
- FastAPI boilerplate: AuthRouter (POST /auth/login, POST /auth/refresh), JWT middleware, estructura de routers
- MCP Server inicial: Tool Contexto operativo, Gobierno ACL mínimo viable, endpoint SSE vacío
- Cola Celery/Redis: worker configurado, tarea de prueba `PING → PONG` funcionando
- CI/CD pipeline: lint + test en cada PR
- Documentación de setup local en README

**Criterios de aceptación:**
- `docker-compose up` levanta todos los servicios sin errores
- `POST /auth/login` con credenciales válidas devuelve JWT válido
- Celery worker consume una tarea de prueba y responde
- MCP Server Tool Contexto lee y escribe un artefacto de prueba en PostgreSQL
- El role `api_app` no puede escribir en tablas de artefactos

**Riesgos:**
- Configuración de certificados SSL en desarrollo (mitigación: usar HTTP en local)
- Compatibilidad de versiones LangGraph + LangChain (mitigación: fijar versiones en requirements.txt)

---

### Sprint 1 — S0 Dashboard + S1 BORRADOR (Semanas 3–4, 40h)

**Objetivo:** El PO puede crear un proyecto, crear una feature y verla en el dashboard.

**Entregables técnicos:**
- Angular: AppModule, AuthService, routing base, lazy loading configurado
- Angular: ProyectosModule con DashboardComponent y CrearFeatureComponent
- API: `GET /proyectos`, `POST /proyectos`, `POST /proyectos/{pid}/features`, `GET /proyectos/{pid}/features`
- PostgreSQL: tablas `proyectos`, `features`, `usuarios` con datos de seed
- Angular: guard `AuthGuard` + `RolGuard` (PO vs LT)

**Criterios de aceptación:**
- Un usuario PO puede hacer login, ver el dashboard con sus proyectos y features
- El PO puede crear un proyecto nuevo y verlo en el sidebar
- El PO puede crear una feature con título, descripción y LT responsable
- La feature aparece en el dashboard con estado `BORRADOR`
- Un usuario LT que no es responsable de un proyecto no ve las features de ese proyecto

**Riesgos:**
- Diseño del sistema de roles (PO vs LT vs Admin) más complejo de lo esperado (mitigación: comenzar con roles fijos sin jerarquías)

---

### Sprint 2 — MCP InterruptHITL + S2 DIAGNOSTICANDO (Semanas 5–6, 40h)

**Objetivo:** El PO puede iniciar el diagnóstico de una feature y ver el resultado del Grafo 0 en la pantalla S2.

**Entregables técnicos:**
- MCP Server: Tool InterruptHITL completo (crear, leer, marcar respondido)
- MCP Server: SSE endpoint `/sse/features/{fid}` que emite `interrupt_activo`
- Angular: HitlService con suscripción SSE + routing de interrupts por tipo
- API: Router HITL (`GET /features/{fid}/hitl/activo`, `POST /features/{fid}/hitl/responder`)
- API: `PATCH /features/{fid}/estado` con dispatch de Grafo 0
- LangGraph: Grafo 0 completo — Fase 0 (SE_DIAG) + Fase 1 (SE_COMP) + 2 interrupts HITL
- Angular: DiagnosticoModule con DiagnosticoComponent, ComprensionPanelComponent
- API: `GET /features/{fid}/diagnostico`

**Criterios de aceptación:**
- El PO hace clic en "Iniciar diagnóstico", la feature pasa a `DIAGNOSTICANDO`
- Unos segundos después, el portal recibe el SSE y muestra el diagnóstico del Grafo 0
- El PO puede confirmar el diagnóstico o solicitar corrección
- Tras confirmar, el portal muestra la comprensión (Fase 1)
- El PO puede aprobar la comprensión; la feature pasa a `ELICITANDO`
- El mecanismo HITL funciona end-to-end: grafo pausa → SSE → portal → responde → grafo reanuda

**Riesgos:**
- Latencia del LLM puede ser alta (10-30s por generación) — UI debe mostrar estado de carga convincente
- El mecanismo de reanudación de LangGraph requiere que el threadId se mantenga correctamente en la cola

---

### Sprint 3 — MCP Tool Sesión + S3 ELICITANDO (Semanas 7–8, 40h)

**Objetivo:** El PO puede participar en una sesión de elicitación completa con los 7 workers y el Sub Crítico.

**Entregables técnicos:**
- MCP Server: Tool Sesión (SE_DIAG, SE_COMP, TandaPreguntas, RespuestaHumano)
- LangGraph: Grafo 1 completo — 7 workers en paralelo + Sub Crítico + loop de elicitación
- Angular: ElicitacionModule con ChatSesionComponent, TandaPreguntasComponent, GiBorradorPanelComponent
- API: `GET /features/{fid}/sesion-elicitacion`, `GET /features/{fid}/gi`
- Angular: variantes L9NY7 (sesión completa) y Rq4Qg (contexto acumulado)

**Criterios de aceptación:**
- El Grafo 1 arranca leyendo SE_DIAG y SE_COMP de MCP (no genera su propio diagnóstico)
- La primera tanda muestra preguntas de los 7 workers
- El PO puede responder todas las preguntas y enviar la tanda
- El Sub Crítico evalúa y si hay ítems abiertos, genera una segunda ronda
- La GI Borrador en el panel derecho se actualiza con el contenido acumulado
- El Sub Crítico puede aprobar el cierre tras suficientes rondas

**Riesgos:**
- Los 7 workers en paralelo pueden generar preguntas duplicadas (mitigación: el Orquestador tiene lógica de deduplicación)
- El PO puede sentirse abrumado con demasiadas preguntas en una sola tanda (mitigación: máximo 3 preguntas por worker por ronda)

---

### Sprint 4 — S4 ELICITACION_COMPLETADA + MCP Tool GI (Semanas 9–10, 40h)

**Objetivo:** Flujo completo BORRADOR → GI_BORRADOR funcional y probado.

**Entregables técnicos:**
- MCP Server: Tool GI (escribir GI_BORRADOR)
- Angular: CierreElicitacionComponent con confirmación de dos pasos
- API: `PATCH /features/{fid}/estado → ELICITACION_COMPLETADA` con giArtefactoId
- API: lógica de auto-avance a GI_BORRADOR tras confirmación
- Tests E2E del flujo completo Grafo 0 → Grafo 1 → GI_BORRADOR
- Carga de prueba: 5 features simultáneas en Grafo 1 sin interferencia de estado

**Criterios de aceptación:**
- El PO puede cerrar la sesión y confirmar el cierre
- La feature auto-avanza a GI_BORRADOR tras el cierre
- La GI Borrador es accesible vía `GET /features/{fid}/gi`
- Dos features diferentes no comparten contexto de sesión
- Los tests E2E del flujo completo pasan

**Hito:** **MVP-1** — BORRADOR → GI_BORRADOR funcional end-to-end

---

### Sprint 5 — S5 DEFINIENDO_REQ_TECNICOS (Semanas 11–12, 40h)

**Objetivo:** El LT puede iniciar y completar la definición técnica con el Grafo 2.

**Entregables técnicos:**
- LangGraph: Grafo 2 completo — 8 workers + Sub Crítico + señal interna GI_FINAL_PENDIENTE
- MCP Server: Tool GI ampliado para GI_FINAL con `nfrs[]`
- API: `PATCH /features/{fid}/estado → DEFINIENDO_REQ_TECNICOS` + dispatch Grafo 2
- API: `GET /features/{fid}/componentes-tecnicos`, `GET /features/{fid}/adrs`, `GET /features/{fid}/nfrs`
- Angular: DefTecnicaModule con SesionTecnicaComponent + pestañas Componentes/ADRs/NFRs
- Cola: mensaje interno `PATCH_ESTADO_INTERNO GI_FINAL_PENDIENTE` desde Grafo 2

**Criterios de aceptación:**
- El LT puede iniciar la definición técnica desde el estado GI_BORRADOR
- Los 8 workers del Grafo 2 generan preguntas técnicas
- El Sub Arquitecto produce ADRs con mínimo 2 alternativas
- El Sub Arquitecto produce NFRs con valores numéricos en cada tipo
- El Sub Crítico bloquea el avance si los NFRs tienen valores "TBD" o vacíos
- Al completar, la feature pasa automáticamente a GI_FINAL_PENDIENTE vía cola interna (no por acción del LT)

---

### Sprint 6 — S6 GI_FINAL_PENDIENTE + DSR (Semanas 13–14, 40h)

**Objetivo:** El LT puede revisar la GI Final y aprobar el DSR checklist.

**Entregables técnicos:**
- Angular: GiFinalRevisionComponent con DsrChecklistComponent
- API: `PATCH /features/{fid}/estado → REQ_TECNICOS_APROBADOS` con `dsr_checklist` + validación HTTP 422
- Angular: variantes OhdfV (NFRs confirmados) y bKHEs (Modal DSR)
- API: lógica de validación de los 6 ítems DSR con mensajes de error específicos

**Criterios de aceptación:**
- El LT ve la GI Final completa y el DSR checklist
- El botón "Aprobar" está deshabilitado si algún ítem DSR es falso
- Al enviar con algún ítem falso, la API devuelve 422 con el `item_fallido` específico
- Al enviar con todos los ítems verdaderos, la feature pasa a REQ_TECNICOS_APROBADOS
- El modal DSR muestra la descripción completa de cada ítem y su condición de cumplimiento

**Hito:** **MVP-2** — GI_BORRADOR → REQ_TECNICOS_APROBADOS funcional end-to-end

---

### Sprint 7 — S7 + S8 GENERANDO_HU (Semanas 15–16, 40h)

**Objetivo:** El PO puede generar y aprobar un set completo de HUs con criterios Gherkin.

**Entregables técnicos:**
- Angular: ReqTecnicosAprobadosComponent con botón "Generar HUs"
- LangGraph: Grafo 3 completo — Sub Planificador + 7 workers + Sub Crítico con verificación Gherkin
- MCP Server: Tool Plan y HU (PlanDesarrollo + HistoriaUsuario con CriterioGherkin[])
- API: `PATCH → GENERANDO_HU` + dispatch Grafo 3
- API: `GET/PATCH /features/{fid}/historias`, `PATCH /historias/{hid}`
- Angular: GeneracionHuModule con HuCardComponent + CriterioGherkinComponent
- API: `PATCH → HU_APROBADAS` cuando todas las HUs están APROBADA

**Criterios de aceptación:**
- El PO puede solicitar la generación de HUs
- El Sub Planificador presenta el plan y el PO puede aprobarlo o pedir ajustes
- Cada HU generada tiene al menos 3 criterios Gherkin (EXITOSO + ERROR + REGLA_NEGOCIO)
- El Sub Crítico bloquea si alguna HU tiene menos de 3 criterios o criterios vacíos
- El PO puede marcar HUs como EN_ITERACION con comentario
- Solo los workers dueños de las HUs marcadas re-ejecutan
- Cuando todas las HUs están APROBADA, el PO puede avanzar a HU_APROBADAS

**Hito:** **MVP-3** — HUs con Gherkin generadas y aprobadas

---

### Sprint 8 — S9 + S10 HU_APROBADAS + PRD VIEWER (Semanas 17–18, 40h)

**Objetivo:** El LT puede generar y aprobar PRDs por batches de HUs.

**Entregables técnicos:**
- Angular: HuAprobadasModule con tabla HUs + checkboxes + filtros
- LangGraph: Grafo 4 completo — 7 workers + Sub Consistencia + Sub Crítico + Sub Redactor
- MCP Server: Tool PRD (escritura de PRD Markdown)
- API: `POST /features/{fid}/prds/generar` + dispatch Grafo 4
- Angular: PrdViewerModule con 3 paneles + 3 rutas LT
- API: `POST /prds/{prid}/feedback`, `PATCH /prds/{prid}/estado → APROBADO`
- Angular: variantes o4TO9 (criterios AC), 0aRRZ (flujos UX), aZNOq (conflictos)

**Criterios de aceptación:**
- El LT puede seleccionar un batch de HUs y disparar el Grafo 4
- El PRD se genera y se muestra renderizado en el viewer
- El Sub Consistencia detecta conflictos con PRDs anteriores (si existen)
- El LT puede aprobar, pedir revisión puntual o reconstruir el PRD
- Las HUs del batch pasan a CON_PRD cuando el PRD es aprobado

**Hito:** **MVP-4** — PRDs aprobados con trazabilidad HU→PRD

---

### Sprint 9 — S11 + S12 + Hardening (Semanas 19–20, 40h)

**Objetivo:** Flujo completo S0→S12 funcional y probado en producción.

**Entregables técnicos:**
- Angular: ListaParaDesarrolloComponent con validación CON_PRD
- Angular: VisorArtefactosModule con navegación sidebar + GI + HUs agrupadas + PRDs
- API: `GET /features/{fid}/resumen`, `GET /historias?agrupar=componente`, `GET /prds?incluir=historias`
- Tests E2E del flujo completo S0 → S12 con una feature real de ejemplo
- Performance: profiling de endpoints lentos, índices de PostgreSQL para queries de resumen
- Observabilidad: logs estructurados en todos los grafos, métricas de duración por grafo
- Documentación de operación: runbooks para fallos comunes

**Criterios de aceptación:**
- El flujo completo S0 → S12 funciona end-to-end sin intervención manual
- Una feature con 11 HUs y 3 PRDs se procesa sin errores
- Los tests E2E pasan en CI/CD
- Los endpoints de resumen responden en < 500ms con 10 features en la base de datos
- Los logs permiten rastrear el estado de cualquier grafo activo

**Hito:** **v1.0** — Sistema completo funcional

---

### 9.2 Vista gantt

```
Sprint     0    1    2    3    4    5    6    7    8    9
──────────────────────────────────────────────────────────
Infra      ███
Portal          ███
HITL MCP             ███
Grafo 0              ███
Grafo 1                   ███
Elicit.                   ███  ███
MCP Tool GI                         ███
Grafo 2                                  ███
DSR                                           ███
Grafo 3                                           ███
Grafo 4                                                ███
Visor                                                  ███
E2E Test        ▒▒▒       ▒▒▒  ███                     ███
```

---

### 9.3 Hitos de entrega y demos al sponsor

| Hito | Sprint | Horas acumuladas | Qué se demuestra |
|---|---|---|---|
| **MVP-0** Infra levantada | Sprint 0 | 40h | Docker Compose funcional, auth JWT, cola Celery, MCP Server básico |
| **MVP-1** Primer flujo agente | Sprint 4 | 200h | BORRADOR → GI_BORRADOR con Grafo 0 + Grafo 1 end-to-end |
| **MVP-2** Especificación técnica | Sprint 6 | 280h | GI_BORRADOR → REQ_TECNICOS_APROBADOS con Grafo 2 + DSR |
| **MVP-3** Historias de usuario | Sprint 7 | 320h | HUs con Gherkin generadas y aprobadas por PO |
| **MVP-4** PRDs completos | Sprint 8 | 360h | PRDs aprobados con trazabilidad HU→PRD, detección de conflictos |
| **v1.0** Sistema completo | Sprint 9 | 400h | Flujo S0→S12 end-to-end con feature real, observabilidad, tests E2E |

---

## 10. Reglas arquitectónicas inviolables

### Regla 1 — Dos canales, nunca cruzarlos

**La regla:** El API Backend es el único canal que escribe `estadoFlujoFeature` en PostgreSQL. El MCP Server es el único canal que escribe artefactos de agente (GI, HUs, PRDs, NFRs, ADRs). Estas fronteras son absolutas.

**Qué pasa si se viola:**
- Si un agente hace `PATCH /features/{fid}/estado` directamente, elude la validación de transición de estado, el DSR checklist, y el dispatch de grafo correspondiente. La feature puede quedar en un estado inconsistente (ej: en `HU_APROBADAS` sin haber generado HUs).
- Si el portal llama MCP directamente para leer un artefacto, expone la capa de memoria del agente al browser, donde cualquier usuario puede manipular los tokens y leer o escribir artefactos de otras features.

**Cómo detectar en code review:**
- Ningún archivo en `agents/` debe importar `httpx` o `requests` para llamar endpoints del API Backend.
- Ningún archivo en `frontend/` debe tener calls a endpoints que no sean del API Backend (`/api/*`).
- Los grafos LangGraph solo pueden tener como dependencies: MCP tools, LLM, y cola (para señales internas).

**Test automatizado:**
```python
# En tests/architecture/test_canal_separation.py
def test_agentes_no_importan_http_client():
    """Ningún archivo en agents/ debe importar httpx ni requests"""
    import ast, glob
    for filepath in glob.glob("agents/**/*.py", recursive=True):
        with open(filepath) as f:
            tree = ast.parse(f.read())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name not in ("httpx", "requests"), \
                        f"{filepath} importa {alias.name} — los agentes no pueden llamar la API"
```

---

### Regla 2 — Los agentes no hacen transiciones de estado directamente

**La regla:** Los únicos grafos que publican señales de cambio de estado son Grafo 0 (señaliza `ELICITANDO`) y Grafo 2 (señaliza `GI_FINAL_PENDIENTE`). Lo hacen vía cola interna con service token — nunca llamando la API directamente. Ningún otro grafo publica señales de cambio de estado.

**Qué pasa si se viola:**
- Si Grafo 1 decide unilateralmente que la elicitación está completa y hace `PATCH ELICITACION_COMPLETADA`, el PO nunca confirmó el cierre. La feature avanza sin consentimiento humano.
- Si Grafo 3 avanza la feature a `HU_APROBADAS` sin que el PO apruebe las HUs, se puede generar PRDs sobre HUs que el PO nunca revisó.

**Cómo detectar en code review:**
- Los mensajes que los grafos publican en la cola deben ser solo de tipo `PATCH_ESTADO_INTERNO` y solo los grafos 0 y 2 pueden hacerlo.
- El `PATCH_ESTADO_INTERNO` debe incluir el service token — sin token, el consumer lo rechaza.

**Service token pattern:**
```python
# En agents/grafo_0_diagnostico/nodes.py
# CORRECTO: señal interna vía cola con service token
from cola.dispatcher import publicar_patch_estado_interno

async def aprobar_comprension_node(state: GrafoState) -> GrafoState:
    # ... lógica del grafo ...
    await publicar_patch_estado_interno(
        feature_id=state.feature_id,
        nuevo_estado="ELICITANDO",
        service_token=settings.INTERNAL_SERVICE_TOKEN
    )
    return state

# INCORRECTO: llamada HTTP directa
# import httpx
# await httpx.AsyncClient().patch(f"/features/{feature_id}/estado", json={"estado": "ELICITANDO"})
```

---

### Regla 3 — El portal no llama MCP

**La regla:** El portal Angular solo hace requests al API Backend (`/api/*`). Los artefactos de agente que el portal muestra (GI, diagnóstico, NFRs, ADRs, HUs) son leídos del API Backend, que a su vez los lee de PostgreSQL (donde el MCP los escribió).

**Qué pasa si se viola:**
- Si el portal llama directamente al MCP para leer la GI, expone el endpoint del MCP Server al browser. El MCP Server no tiene autenticación por usuario humano (tiene ACL por grafo) — no puede distinguir si la petición viene de un PO o de un LT.
- Si el portal llama al MCP para escribir, elude toda la gobernanza ACL del MCP.

**Cómo detectar en code review:**
- Ningún servicio Angular debe tener una URL base que apunte al MCP Server.
- El `ApiService` Angular es el único punto de salida HTTP del portal. Ningún componente debe inyectar `HttpClient` directamente.

**Angular environment check:**
```typescript
// En frontend/src/environments/environment.ts
export const environment = {
  apiUrl: 'http://localhost:8000',  // Solo API Backend
  // mcpUrl: NO EXISTE — el portal no sabe la URL del MCP
};
```

---

### Regla 4 — Todo el dominio en español

**La regla:** Todos los nombres de entidades, campos, estados, endpoints, variables de negocio, y mensajes de la cola están en español. Las excepciones son: nombres de librerías, frameworks, herramientas, y nombres de archivos de configuración.

**Por qué esta regla existe:**
- El equipo de BotSquad opera en español. El lenguaje del negocio es español. Cuando el código y el lenguaje del negocio comparten el mismo idioma, la fricción de traducción desaparece y los bugs de mapeo semántico son imposibles.
- Los actores del sistema (PO, LT) hablan español. Los estados de la máquina de estados están en español. Si el código también está en español, leer el código y entender el negocio es la misma operación.

**Ejemplos correctos vs incorrectos:**

```python
# CORRECTO
class EstadoFlujoFeature(str, Enum):
    BORRADOR = "BORRADOR"
    DIAGNOSTICANDO = "DIAGNOSTICANDO"

class Feature(Base):
    titulo_idea: str
    descripcion_idea: str
    estado_flujo_feature: EstadoFlujoFeature

# INCORRECTO
class FeatureStatus(str, Enum):
    DRAFT = "DRAFT"
    DIAGNOSING = "DIAGNOSING"

class Feature(Base):
    title: str
    description: str
    status: FeatureStatus
```

**Cómo detectar en code review:**
- Los reviewers deben rechazar nombres de entidades en inglés que correspondan a conceptos del dominio (Feature, Project = OK porque son términos técnicos comunes; FeatureStatus = NO porque el dominio usa EstadoFlujoFeature).

---

### Regla 5 — Sin TBDs sin owner en artefactos aprobados

**La regla:** Ningún artefacto que pase por DSR checklist o por aprobación del LT/PO puede contener "TBD" sin un responsable y un plazo asignados. Esta regla se verifica programáticamente en el ítem 4 del DSR checklist.

**Qué pasa si se viola:**
- Un TBD sin owner en una ADR significa que hay una decisión de arquitectura sin tomar. El equipo de desarrollo va a encontrar ese TBD y va a tomar la decisión ad hoc durante la implementación — exactamente lo que el sistema intenta evitar.
- Un TBD sin plazo es un TBD permanente. La historia muestra que los TBDs sin fecha de resolución no se resuelven.

**Cómo detectar:**
- El Sub Crítico del Grafo 2 escanea el contenido de cada artefacto buscando el patrón `TBD` sin el patrón `responsable:` o `plazo:` adyacente.
- El ítem 4 del DSR checklist llama `COUNT(tbds_sin_owner)` en la tabla de artefactos de la feature.

**Formato correcto de TBD:**
```
TBD: Confirmar si SES requiere verificación de dominio en staging
Responsable: Carlos (LT)
Plazo: Fin del sprint 5 (semana 12)
```

---

### Regla 6 — La GI Final debe tener NFRs con valores numéricos

**La regla:** Ninguna feature puede pasar de `GI_FINAL_PENDIENTE` a `REQ_TECNICOS_APROBADOS` si algún NFR tiene valor 0, null, o un string no numérico.

**Por qué esta regla existe:**
- Los NFRs son compromisos de rendimiento y disponibilidad. Un NFR que dice "el sistema debe ser rápido" no es un NFR — es una intención. Un NFR que dice "latencia p95 < 200ms" es un contrato verificable.
- Si el equipo de desarrollo no conoce el SLA de latencia antes de implementar, va a construir la solución más simple posible. Cuando llegue a producción y resulte que el SLA era 100ms, es una reescritura.

**Cómo verificar:**
```python
# En backend/app/services/dsr_service.py
async def verificar_nfrs_con_valores(feature_id: uuid.UUID) -> bool:
    nfrs = await NfrRepository.listar_por_feature(feature_id)
    if not nfrs:
        return False  # Debe haber al menos un NFR
    return all(
        nfr.valor is not None and nfr.valor > 0
        for nfr in nfrs
    )
```

---

## 11. Apéndice técnico

### 11.1 Estructura de carpetas completa

```
botsquad-studio/
├── frontend/                          # Angular 17+ portal
│   ├── src/
│   │   ├── app/
│   │   │   ├── core/
│   │   │   │   ├── auth/
│   │   │   │   │   ├── auth.service.ts
│   │   │   │   │   ├── auth.guard.ts
│   │   │   │   │   └── rol.guard.ts
│   │   │   │   ├── api/
│   │   │   │   │   └── api.service.ts
│   │   │   │   ├── hitl/
│   │   │   │   │   └── hitl.service.ts        # SSE + routing de interrupts
│   │   │   │   └── feature-state/
│   │   │   │       └── feature-state.service.ts  # Signal store del estado actual
│   │   │   ├── shared/
│   │   │   │   ├── components/
│   │   │   │   │   ├── feature-card/
│   │   │   │   │   ├── criterio-gherkin/
│   │   │   │   │   └── interrupt-status/
│   │   │   │   └── pipes/
│   │   │   └── features/
│   │   │       ├── proyectos/             # S0, S1
│   │   │       ├── diagnostico/           # S2
│   │   │       ├── elicitacion/           # S3, S4
│   │   │       ├── def-tecnica/           # S5, S6, S7
│   │   │       ├── generacion-hu/         # S8
│   │   │       ├── hu-aprobadas/          # S9
│   │   │       ├── prd-viewer/            # S10
│   │   │       └── visor/                 # S11, S12
│   │   └── environments/
│   └── angular.json
│
├── backend/                           # FastAPI + SQLAlchemy
│   ├── app/
│   │   ├── routers/
│   │   │   ├── proyectos.py
│   │   │   ├── features.py
│   │   │   ├── historias.py
│   │   │   ├── prds.py
│   │   │   └── hitl.py
│   │   ├── services/
│   │   │   ├── feature_service.py
│   │   │   ├── grafo_dispatcher.py
│   │   │   ├── dsr_service.py
│   │   │   └── mcp_reader.py
│   │   ├── models/                    # SQLAlchemy models
│   │   ├── schemas/                   # Pydantic v2 schemas
│   │   ├── repositories/              # Async repository pattern
│   │   └── core/
│   │       ├── auth.py
│   │       ├── config.py
│   │       └── database.py
│   ├── alembic/
│   └── tests/
│
├── agents/                            # LangGraph grafos
│   ├── shared/
│   │   ├── mcp_client.py              # Cliente MCP reutilizable
│   │   ├── base_state.py              # BaseGrafoState con campos comunes
│   │   └── cola.py                    # Publicar señales internas
│   ├── grafo_0_diagnostico/
│   │   ├── graph.py                   # Definición del grafo LangGraph
│   │   ├── nodes.py                   # Nodos del orquestador
│   │   ├── state.py                   # GrafoDiagnosticoState
│   │   └── prompts.py
│   ├── grafo_1_elicitacion/
│   │   ├── graph.py
│   │   ├── nodes/
│   │   │   ├── orquestador.py
│   │   │   ├── sub_funcional.py
│   │   │   ├── sub_ux.py
│   │   │   ├── sub_datos.py
│   │   │   ├── sub_impacto.py
│   │   │   ├── sub_legal.py
│   │   │   ├── sub_po.py
│   │   │   ├── sub_contexto.py
│   │   │   └── sub_critico.py
│   │   ├── state.py
│   │   └── prompts/
│   ├── grafo_2_def_tecnica/
│   ├── grafo_3_gen_hu/
│   └── grafo_4_gen_prd/
│
├── mcp_server/                        # MCP Server Python
│   ├── server.py                      # FastAPI + SSE + tool definitions
│   ├── tools/
│   │   ├── tool_contexto.py
│   │   ├── tool_sesion.py
│   │   ├── tool_interrupt_hitl.py
│   │   ├── tool_gi.py
│   │   ├── tool_plan_hu.py
│   │   └── tool_prd.py
│   ├── gobierno/
│   │   ├── acl.py                     # ACL matrix: grafo → tipos permitidos
│   │   ├── auditoria.py
│   │   └── versionado.py
│   ├── repository/
│   │   └── mcp_repository.py
│   └── sse/
│       └── sse_manager.py             # Gestión de conexiones SSE activas
│
├── docs/                              # Diagramas Mermaid
├── structurizr/
│   └── workspace.dsl
├── frontend.pen                       # Mockup completo 13 pantallas
├── docker-compose.yml
└── AGENTS.md
```

---

### 11.2 Código de referencia — FastAPI router con transición de estado

```python
# backend/app/routers/features.py
from fastapi import APIRouter, Depends, HTTPException, status
from app.schemas.features import (
    PatchEstadoRequest, PatchEstadoResponse, DsrChecklistSchema
)
from app.services.feature_service import FeatureService
from app.services.grafo_dispatcher import GrafoDispatcher
from app.core.auth import get_current_user, require_rol
from app.models.usuario import Usuario

router = APIRouter(prefix="/features", tags=["features"])

@router.patch("/{feature_id}/estado", response_model=PatchEstadoResponse)
async def patch_estado(
    feature_id: uuid.UUID,
    body: PatchEstadoRequest,
    current_user: Usuario = Depends(get_current_user),
    feature_service: FeatureService = Depends(),
    dispatcher: GrafoDispatcher = Depends(),
):
    # 1. Verificar que la transición es válida para el estado actual
    feature = await feature_service.get_or_404(feature_id)
    await feature_service.verificar_transicion(feature, body.estado, current_user)

    # 2. Si es REQ_TECNICOS_APROBADOS, verificar DSR checklist
    if body.estado == "REQ_TECNICOS_APROBADOS":
        if not body.dsr_checklist:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="dsr_checklist requerido para esta transición"
            )
        item_fallido = await feature_service.verificar_dsr_checklist(
            feature_id, body.dsr_checklist
        )
        if item_fallido:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "mensaje": "DSR checklist incompleto",
                    "item_fallido": item_fallido
                }
            )

    # 3. Actualizar estado
    feature_actualizada = await feature_service.actualizar_estado(
        feature_id, body.estado
    )

    # 4. Disparar grafo si la transición lo requiere
    await dispatcher.dispatch_si_corresponde(feature_actualizada, body)

    return PatchEstadoResponse.model_validate(feature_actualizada)
```

---

### 11.3 Código de referencia — Grafo 0 con interrupts HITL

```python
# agents/grafo_0_diagnostico/graph.py
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.types import interrupt
from agents.grafo_0_diagnostico.state import GrafoDiagnosticoState
from agents.grafo_0_diagnostico.nodes import (
    generar_diagnostico,
    esperar_confirmacion_diagnostico,
    generar_comprension,
    esperar_aprobacion_comprension,
    senalizar_elicitando,
)

def construir_grafo() -> StateGraph:
    builder = StateGraph(GrafoDiagnosticoState)

    builder.add_node("generar_diagnostico", generar_diagnostico)
    builder.add_node("interrupt_diagnostico", esperar_confirmacion_diagnostico)
    builder.add_node("generar_comprension", generar_comprension)
    builder.add_node("interrupt_comprension", esperar_aprobacion_comprension)
    builder.add_node("senalizar_elicitando", senalizar_elicitando)

    builder.set_entry_point("generar_diagnostico")
    builder.add_edge("generar_diagnostico", "interrupt_diagnostico")
    builder.add_conditional_edges(
        "interrupt_diagnostico",
        lambda state: "generar_diagnostico" if state.diagnostico_rechazado else "generar_comprension"
    )
    builder.add_edge("generar_comprension", "interrupt_comprension")
    builder.add_conditional_edges(
        "interrupt_comprension",
        lambda state: "generar_comprension" if state.comprension_rechazada else "senalizar_elicitando"
    )
    builder.add_edge("senalizar_elicitando", END)

    return builder


# agents/grafo_0_diagnostico/nodes.py
async def esperar_confirmacion_diagnostico(state: GrafoDiagnosticoState):
    """Nodo de interrupt — pausa el grafo y escribe InterruptHITL en MCP"""
    from agents.shared.mcp_client import mcp_client

    # Escribir interrupt en MCP
    await mcp_client.tool_interrupt_hitl.crear(
        feature_id=state.feature_id,
        tipo="DIAGNOSTICO_REVISION",
        payload={"se_diag_id": state.se_diag_id}
    )

    # Pausar el grafo — LangGraph serializa el estado y espera
    respuesta = interrupt("Esperando confirmación del PO para el diagnóstico")

    # Cuando se reanuda, respuesta contiene la respuesta del PO
    state.diagnostico_rechazado = respuesta.get("accion") == "CORREGIR"
    state.comentario_correccion = respuesta.get("comentario")
    return state
```

---

### 11.4 Código de referencia — HitlService Angular con SSE

```typescript
// frontend/src/app/core/hitl/hitl.service.ts
import { Injectable, inject } from '@angular/core';
import { Observable, Subject, fromEvent } from 'rxjs';
import { filter, map, shareReplay } from 'rxjs/operators';
import { Router } from '@angular/router';

export interface InterruptActivoEvent {
  tipo: string;
  featureId: string;
  payload?: Record<string, unknown>;
}

@Injectable({ providedIn: 'root' })
export class HitlService {
  private router = inject(Router);
  private eventSources = new Map<string, EventSource>();
  private interrupts$ = new Subject<InterruptActivoEvent>();

  suscribir(featureId: string): void {
    if (this.eventSources.has(featureId)) return;

    const url = `/api/sse/features/${featureId}`;
    const es = new EventSource(url);

    es.addEventListener('interrupt_activo', (event: MessageEvent) => {
      const data: InterruptActivoEvent = JSON.parse(event.data);
      this.interrupts$.next(data);
      this.enrutarALaPantallaCorrecta(data);
    });

    es.onerror = () => {
      // EventSource reconecta automáticamente
      console.warn(`SSE error para feature ${featureId}, reconectando...`);
    };

    this.eventSources.set(featureId, es);
  }

  desuscribir(featureId: string): void {
    this.eventSources.get(featureId)?.close();
    this.eventSources.delete(featureId);
  }

  onInterrupt(featureId: string): Observable<InterruptActivoEvent> {
    return this.interrupts$.asObservable().pipe(
      filter(event => event.featureId === featureId),
      shareReplay(1)
    );
  }

  private enrutarALaPantallaCorrecta(event: InterruptActivoEvent): void {
    const rutas: Record<string, string> = {
      'DIAGNOSTICO_REVISION': `/features/${event.featureId}/diagnostico`,
      'COMPRENSION_REVISION': `/features/${event.featureId}/diagnostico`,
      'TANDA_PREGUNTAS':      `/features/${event.featureId}/elicitacion`,
      'PLAN_REVISION':        `/features/${event.featureId}/generacion-hu`,
      'HU_REVISION':          `/features/${event.featureId}/generacion-hu`,
      'PRD_REVISION':         `/features/${event.featureId}/prd-viewer`,
    };
    const ruta = rutas[event.tipo];
    if (ruta) this.router.navigateByUrl(ruta);
  }
}
```

---

### 11.5 Gobierno ACL del MCP Server

```python
# mcp_server/gobierno/acl.py
from typing import FrozenSet

# Matrix de permisos: grafo_id → tipos de artefacto que puede escribir
ACL_MATRIX: dict[str, FrozenSet[str]] = {
    "grafo_0": frozenset({"SE_DIAG", "SE_COMP", "InterruptHITL_DIAGNOSTICO_REVISION", "InterruptHITL_COMPRENSION_REVISION"}),
    "grafo_1": frozenset({"GI_BORRADOR", "TandaPreguntas", "RespuestaHumano", "InterruptHITL_TANDA_PREGUNTAS"}),
    "grafo_2": frozenset({"GI_FINAL", "ComponenteTecnico", "ADR", "NFR", "InterruptHITL"}),
    "grafo_3": frozenset({"PlanDesarrollo", "HistoriaUsuario", "CriterioGherkin", "InterruptHITL"}),
    "grafo_4": frozenset({"PRD", "InterruptHITL"}),
}

class GobiernoACL:
    @staticmethod
    def verificar_permiso(grafo_id: str, tipo_artefacto: str) -> None:
        """Lanza PermisoDenegadoError si el grafo no puede escribir ese tipo."""
        permisos = ACL_MATRIX.get(grafo_id, frozenset())
        # Verificación exacta o por prefijo para InterruptHITL con tipo específico
        puede = (
            tipo_artefacto in permisos or
            any(tipo_artefacto.startswith(p) for p in permisos if p.startswith("InterruptHITL"))
        )
        if not puede:
            raise PermisoDenegadoError(
                f"Grafo '{grafo_id}' no tiene permiso para escribir '{tipo_artefacto}'"
            )
```

---

### 11.6 Endpoints principales del API Backend (referencia completa)

| Método | Endpoint | Actor | Body | Respuesta | Efecto |
|---|---|---|---|---|---|
| POST | `/auth/login` | PO/LT | `{ email, password }` | `{ access_token, refresh_token }` | — |
| GET | `/proyectos` | PO/LT | — | `Proyecto[]` | — |
| POST | `/proyectos` | PO/LT | `{ nombre, descripcion }` | `Proyecto` | INSERT |
| GET | `/proyectos/{pid}/features` | PO/LT | — | `Feature[]` con estadoFlujo | — |
| POST | `/proyectos/{pid}/features` | PO | `{ tituloIdea, descripcionIdea, ltResponsableId }` | `Feature` BORRADOR | INSERT |
| PATCH | `/features/{fid}/estado` | PO/LT | `{ estado, dsr_checklist? }` | `Feature` actualizada | UPDATE + dispatch |
| GET | `/features/{fid}/diagnostico` | PO | — | `{ se_diag, se_comp }` | Lectura MCP |
| GET | `/features/{fid}/sesion-elicitacion` | PO | — | `SesionElicitacion` con tandas | — |
| GET | `/features/{fid}/gi` | PO/LT | — | `GI` con `nfrs[]` | Lectura MCP |
| GET | `/features/{fid}/componentes-tecnicos` | LT | — | `ComponenteTecnico[]` | — |
| GET | `/features/{fid}/adrs` | LT | — | `ADR[]` con `alternativas[]` | — |
| GET | `/features/{fid}/nfrs` | LT | — | `NFR[]` | — |
| GET | `/features/{fid}/historias` | PO/LT | `?estado=&agrupar=` | `HistoriaUsuario[]` con `criteriosAceptacion[]` | — |
| PATCH | `/historias/{hid}` | PO | `{ estado, comentarioPO? }` | `HistoriaUsuario` actualizada | UPDATE |
| GET | `/features/{fid}/hitl/activo` | PO/LT | — | `InterruptHITL` PENDIENTE | Lectura |
| POST | `/features/{fid}/hitl/responder` | PO/LT | `{ interruptId, respuesta }` | `{ ok: true }` | UPDATE + REANUDAR_GRAFO |
| POST | `/features/{fid}/prds/generar` | LT | `{ huIds: [] }` | `PRD` en generación | INSERT + dispatch Grafo 4 |
| GET | `/prds/{prid}` | LT | — | `PRD` con Markdown | — |
| POST | `/prds/{prid}/feedback` | LT | `{ tipo, notas }` | `{ ok: true }` | Publish REANUDAR con feedback |
| PATCH | `/prds/{prid}/estado` | LT | `{ estado: "APROBADO" }` | `PRD` aprobado | UPDATE HUs a CON_PRD |
| GET | `/features/{fid}/resumen` | PO/LT | — | Vista agregada completa | JOIN múltiple |

---

### 11.7 Componentes del MCP Server — tabla de tools

| Tool | Operaciones | Tipos de artefacto | Grafos con acceso de escritura |
|---|---|---|---|
| `tool_contexto` | leer, escribir, actualizar contexto acumulado | CONTEXTO_SESION | Todos |
| `tool_sesion` | crear_sesion, escribir_tanda, leer_sesion, cerrar_sesion | SE_DIAG, SE_COMP, TandaPreguntas, RespuestaHumano | Grafo 0 (SE_DIAG, SE_COMP), Grafo 1 (TandaPreguntas) |
| `tool_interrupt_hitl` | crear, leer_activo, marcar_respondido | InterruptHITL | Grafos 0-4 |
| `tool_gi` | escribir_borrador, escribir_final, leer | GI_BORRADOR, GI_FINAL (con nfrs[]) | Grafo 1 (borrador), Grafo 2 (final) |
| `tool_plan_hu` | crear_plan, escribir_hu, leer_plan, leer_hus, marcar_con_prd | PlanDesarrollo, HistoriaUsuario, CriterioGherkin | Grafo 3 (escribir), Grafo 4 (marcar_con_prd) |
| `tool_prd` | crear_prd, actualizar_prd, aprobar_prd, leer_prd | PRD Markdown | Grafo 4 |

---

*Este documento es la fuente de verdad ejecutiva y técnica del proyecto BotSquad Studio.*
*Para la fuente de verdad arquitectónica interactiva con C4 model, ver `structurizr/workspace.dsl`.*
*Para el mockup visual completo con 13 pantallas, ver `frontend.pen`.*
*Para los diagramas de actividad y secuencia de cada grafo, ver `docs/grafos/`.*
