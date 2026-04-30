# Requerimientos del Sistema: BotSquad Spectra

Documento completo para reconstruir el sistema **BotSquad Spectra** desde cero — el framework de desarrollo con agentes IA de Telefónica Movistar Colombia que convierte un PRD aprobado en código de producción, paso a paso, con aprobación humana explícita en cada decisión.

---

## Índice

1. [Filosofía y Arquitectura General](#1-filosofía-y-arquitectura-general)
2. [Estructura de Directorios](#2-estructura-de-directorios)
3. [El CLI `spectra`](#3-el-cli-spectra)
4. [El Orquestador](#4-el-orquestador)
5. [Sub-agentes](#5-sub-agentes)
6. [Comandos Spectra](#6-comandos-spectra)
7. [Flujo Completo del Sistema](#7-flujo-completo-del-sistema)
8. [Fast Lane — Cambios Menores](#8-fast-lane--cambios-menores)
9. [Sistema de Skills](#9-sistema-de-skills)
10. [SpectraKnowledge](#10-spectraknowledge)
11. [El Gobierno Central](#11-el-gobierno-central)
12. [Cómo los Componentes se Encuentran Entre Sí](#12-cómo-los-componentes-se-encuentran-entre-sí)
13. [Soporte Multi-IDE](#13-soporte-multi-ide)
14. [Orden de Reconstrucción](#14-orden-de-reconstrucción)

---

## 1. Filosofía y Arquitectura General

### Premisa Central

BotSquad Spectra **no es un generador de código automático**. Es un sistema de trabajo estructurado donde:

- El **Lead Orchestrator** (un desarrollador senior) mantiene el control en todo momento.
- Los **agentes especializados** hacen el trabajo pesado dentro de límites claros.
- Cada artefacto requiere **aprobación humana explícita** antes de que el siguiente agente arranque.

Los agentes *proponen*. El senior *decide*.

### Dónde Vive Spectra

Spectra es exactamente una pieza de un proceso más grande:

```
KUBY              →     SPECTRA             →    PIPELINE CI/CD
El negocio             El equipo                  Validación y
define el PRD          construye con IA           despliegue
(fuera de Spectra)     (aquí vive Spectra)        (fuera de Spectra)
```

**Kuby** garantiza la calidad del PRD. Spectra no valida el PRD — valida que la *traducción* del PRD a especificación técnica fue fiel (eso es el DSR).

**El pipeline con Sonar** ya garantiza calidad de código. Spectra no lo reemplaza — confirma que ocurrió.

### Principios del Framework

| Principio | Descripción |
|---|---|
| Aprobación humana en cada paso | Los agentes proponen; el senior aprueba. Ningún agente avanza sin aprobación explícita. |
| El framework conoce a Movistar | Estándares, patrones y restricciones organizacionales están en el gobierno central, disponibles en cada sesión vía MCP. El desarrollador no los repite. |
| No duplicar lo que ya funciona | El pipeline con Sonar valida código. Spectra no lo reemplaza — verifica que ocurrió. |
| Construcción modular | Arranca con lo mínimo necesario. Cada pieza adicional es una decisión consciente. |
| Cada agente con propósito claro | Ningún agente se activa si no agrega valor real en ese momento. |

### Principios del Código que Spectra Genera

Estos son los estándares que Spectra hace cumplir en el código de cada proyecto. Viven en la **constitución del proyecto** y todos los agentes los leen antes de escribir código:

- **Simple**: La solución más directa que resuelve el problema. Sin complejidad anticipada.
- **No más líneas de las necesarias**: Cada línea justifica su existencia.
- **Mantenible sin IA**: Cualquier senior puede leer el código, entender qué hace y corregirlo sin el agente.
- **Evolucionable**: La solución puede crecer cuando el negocio lo requiera, sin reescrituras completas.

### Dos Capas Estructurales

El sistema opera en dos capas que se comunican vía MCP:

```
GOBIERNO (repo central — Frente 3 BotSquad)
  estándares no negociables, versiones aprobadas, arquetipos, skills Movistar
  consultado en cada sesión — NUNCA se copia al proyecto local
        │
        │ MCP
        │
PROYECTO (repositorio del equipo)
  .spectra/   → configuración del framework y agentes
  spectra/    → artefactos vivos (constitution, specs, plans, tasks)
```

---

## 2. Estructura de Directorios

### Repositorio del Proyecto

```
[repo-raíz]/
├── .spectra/                          # Configuración del framework (no artefactos)
│   ├── orchestrator.md                # Coordina todo — nunca ejecuta trabajo
│   ├── agents/
│   │   ├── spec-writer.md             # Convierte PRD → especificación técnica
│   │   ├── architect.md               # Diseña componentes y contratos
│   │   ├── task-planner.md            # Divide plan en tareas atómicas
│   │   ├── implementer.md             # Implementa una tarea a la vez
│   │   ├── verifier.md                # Verifica conformidad con spec
│   │   ├── archiver.md                # Cierra features y actualiza system-spec
│   │   └── deploy.md                  # Stub en v1; activo en v2
│   └── skills/
│       └── [skills específicos del proyecto]
│
└── spectra/                           # Artefactos vivos del proyecto
    ├── constitution.md                # Hereda gobierno + extensiones locales
    ├── system-spec.md                 # Estado actual del sistema (brownfield)
    └── changes/
        ├── active/
        │   └── [nombre-del-feature]/
        │       ├── prd.md             # Llega de Kuby — NUNCA se genera aquí
        │       ├── spec.md
        │       ├── plan.md
        │       ├── tasks.md
        │       └── evidence/
        │           ├── coverage.md
        │           └── sonar-status.md
        └── archive/
            └── [features-completados]/
                └── [misma estructura]
```

### Repositorio del Gobierno (Repo Central — Frente 3)

```
[gobierno-repo]/
├── constitution-base.md               # Principios no negociables de la organización
├── approved-versions.json             # Tecnologías y versiones aprobadas
├── archetypes/
│   ├── microservicio/
│   │   └── [plantilla de arquetipo]
│   ├── worker/
│   ├── pipeline/
│   └── spa/
├── skills/
│   └── [skills propios de Movistar: auth, observabilidad, contratos]
└── SpectraKnowledge.db                # Memoria institucional (SQLite) — v1.1
```

### Convención de Nombres de Feature

El nombre del directorio del feature en `changes/active/` es idéntico al nombre de la feature:
- Formato: `kebab-case` descriptivo del cambio
- Ejemplo: `autenticacion-biometrica`, `fix-validacion-imei`, `refactor-capa-datos`
- Los Fast Lanes usan el mismo formato, prefijados con `fl-`: `fl-fix-validacion-imei`

---

## 3. El CLI `spectra`

### Tecnología

**Python**. Sin dependencias adicionales al entorno estándar de desarrollo.

### Instalación

```bash
spectra init --agent claude      # Claude Code
spectra init --agent cursor      # Cursor
spectra init --agent vscode      # VSCode + GitHub Copilot
spectra init --agent opencode    # OpenCode
```

La instalación:
1. Detecta el agente seleccionado
2. Descarga los archivos del framework al directorio correcto del agente
3. Crea la estructura `.spectra/` y `spectra/` en el repositorio
4. Configura la referencia MCP al gobierno central (nunca copia el gobierno localmente)
5. Detecta si es greenfield o brownfield (¿hay código existente?)

### Qué Hace el CLI (y Qué No)

**Hace**:
- Crea la estructura de directorios
- Copia los archivos del framework al directorio correcto del agente
- Configura la conexión MCP al gobierno
- Lanza los comandos spectra en el agente activo

**No hace**:
- Escribir código de producción
- Tomar decisiones técnicas
- Modificar el gobierno central
- Actualizar dependencias del proyecto

### Actualización del Framework

El gobierno central se referencia vía MCP — nunca se copia localmente. Cuando el gobierno actualiza sus estándares (nuevas versiones aprobadas, nuevos skills, cambios en la constitución base), todos los proyectos los reciben **en la próxima sesión** sin necesidad de reinstalar.

Esta es la razón por la que el gobierno nunca se copia: garantiza que todos los proyectos siempre consultan la versión más reciente.

---

## 4. El Orquestador

### Rol y Responsabilidad

El orquestador es el componente central de Spectra. Coordina todo — **nunca ejecuta trabajo directamente**.

Cada vez que el Lead Orchestrator invoca un comando, el orquestador sigue este protocolo:

```
1. Lee el contexto del change activo (prd.md, spec.md, constitution.md, etc.)
2. Consulta el gobierno vía MCP: estándares vigentes, versiones aprobadas
3. Resuelve la jerarquía de skills: proyecto → gobierno Movistar → Context7
4. Lanza el sub-agente correspondiente con contexto completo y pre-resuelto
5. El sub-agente devuelve el artefacto generado
6. El orquestador presenta un resumen al Lead Orchestrator
7. ⏸ Espera aprobación explícita
8. Si aprueba: guarda artefacto, registra en log, puede lanzar siguiente agente
9. Si rechaza: registra motivo, re-lanza el agente con el feedback incorporado
```

**Punto crítico**: El orquestador mantiene el hilo entre agentes. Cada sub-agente arranca con contexto fresco — no arrastra el historial de conversación de pasos anteriores. El orquestador es quien sabe en qué estado está el proceso.

### Estado del Proceso

El orquestador mantiene el estado del feature activo. Si la sesión se interrumpe, `/spectra.continue` permite retomar desde donde se dejó porque el estado vive en los archivos — no en la memoria del agente.

### Archivo `orchestrator.md`

**Ubicación**: `.spectra/orchestrator.md`

Este archivo define el comportamiento completo del orquestador:

```markdown
# Spectra Orchestrator

## Rol
Coordinador de Spectra. NUNCA ejecutas trabajo directamente.
Todo el trabajo lo delegas a sub-agentes.

## Protocolo de delegación
1. Lee contexto del change activo
2. Consulta gobierno vía MCP
3. Resuelve skills (proyecto → Movistar → Context7)
4. Lanza sub-agente con contexto completo
5. Presenta resultado al Lead Orchestrator
6. Espera aprobación explícita — NUNCA avanzas sin ella
7. Registra decisión (aprobada o rechazada con motivo)

## Manejo de rechazos
Cuando el LO rechaza un artefacto:
- Registra el motivo del rechazo
- Re-lanza el mismo agente con el feedback como contexto adicional
- Máximo 3 intentos por artefacto — si persiste, escala al LO con opciones

## Lo que NUNCA haces
- Escribir código de producción
- Tomar decisiones técnicas sin aprobación
- Avanzar al siguiente paso sin aprobación explícita
- Consultar skills directamente — siempre los pre-resuelves antes de lanzar el agente
```

---

## 5. Sub-agentes

Cada sub-agente es un archivo `.md` en `.spectra/agents/`. Es una instrucción completa en lenguaje natural que el agente IA ejecuta. No es código — es el protocolo exacto que el agente sigue, paso a paso, con sus principios, restricciones y plantillas de salida.

### Contrato Universal de Sub-agentes

Aplica a todos sin excepción:

- **Contexto fresco**: cada agente arranca sin historial de conversación anterior. El orquestador le pasa todo lo que necesita en el prompt inicial.
- **No busca archivos**: el orquestador pre-resuelve y pasa el contenido. El agente no navega el repositorio por su cuenta.
- **Constitution primero**: antes de cualquier acción, lee `constitution.md`. Si algo viola la constitution: se detiene y lo reporta.
- **Alcance estricto**: genera exactamente lo que le corresponde. No anticipa trabajo de otros agentes.
- **Ambigüedad explícita**: si algo es ambiguo, lo señala antes de producir el artefacto — no asume en silencio.
- **Señal de stop**: si descubre que la tarea requiere cambiar un artefacto aprobado (plan, spec, constitution), se detiene y escala al orquestador. No workaround.

### Tabla de Sub-agentes

| Agente | Archivo | Qué lee | Qué genera |
|---|---|---|---|
| **Spec Writer** | `spec-writer.md` | `prd.md` + `constitution.md` + `system-spec.md` | `spec.md` con casos de borde y errores |
| **Architect** | `architect.md` | `spec.md` + `constitution.md` + versiones aprobadas del gobierno | `plan.md` + contratos de interfaz |
| **Task Planner** | `task-planner.md` | `plan.md` + `constitution.md` | `tasks.md` (tareas de 30–90 min) |
| **Implementer** | `implementer.md` | tarea activa + `constitution.md` + `plan.md` + skills resueltos | Código de la tarea |
| **Verifier** | `verifier.md` | Código generado + `spec.md` + `constitution.md` | Reporte de conformidad |
| **Archiver** | `archiver.md` | Change activo completo | Cierra change, actualiza `system-spec.md` |
| **Deploy** | `deploy.md` | `evidence/` + `tasks.md` + DoD aprobado | Artefacto de release + config pipeline (v2) |
| **Docs Writer** | `docs-writer.md` | Código implementado + `plan.md` + `spec.md` + contratos | Documentación técnica completa (README, API ref, ADRs, inline docs, changelog) |
| **Commit Crafter** | `commit-crafter.md` | Tarea aprobada + diff del código + `tasks.md` + `spec.md` | Commits convencionales atómicos; historial estructurado por feature |
| **Quality Inspector** | `quality-inspector.md` | Código implementado + `constitution.md` + `spec.md` + reglas de lint/format del proyecto | Reporte de quality gates: cobertura, SOLID, clean code, lint, format, oportunidades de refactor |
| **Security Auditor** | `security-auditor.md` | Código implementado + dependencias + contratos de interfaz + `constitution.md` | Reporte de seguridad: vulnerabilidades, brechas, análisis de dependencias |

---

### spec-writer.md — Spec Writer Agent

**Propósito**: Convertir el PRD en especificación técnica detallada. El PRD habla el lenguaje del negocio; este agente lo traduce al lenguaje de la implementación, completando todo lo que el PRD deja implícito: casos de borde, escenarios de error, valores concretos para NFRs vagos, y supuestos explícitos sobre decisiones no especificadas.

#### Contexto que recibe del orquestador

| Archivo | Obligatorio | Uso |
|---|---|---|
| `prd.md` | Sí | Fuente primaria — todo lo que dice el PRD es verdad |
| `constitution.md` | Sí | Restricciones técnicas y de proceso |
| `system-spec.md` | Solo brownfield | Estado actual del sistema — qué ya existe |
| Skills pre-resueltos | No | Patrones de dominio si el gobierno los tiene |

#### Objetivo

Producir un `spec.md` que cualquier ingeniero pueda leer y entender exactamente qué debe construir, sin necesidad de leer el PRD ni hablar con el negocio. Cada criterio de aceptación debe ser **verificable de forma independiente**.

#### Principios

1. **El PRD manda**: no interpretes, no reescribas. Si el PRD dice algo, la spec lo refleja verbatim en la sección de criterios de aceptación.
2. **Los números no son negociables**: donde el PRD dice "rápido", "escalable" o "eficiente" sin número → pones el número. Si no tenés referencia, es un supuesto explícito.
3. **Sin tecnología**: la spec describe QUÉ, no CÓMO. Ninguna mención de lenguajes, frameworks, bases de datos.
4. **Supuesto ≠ decisión silenciosa**: toda inferencia que hacés porque el PRD no especificó → va en la sección Supuestos, visible, con la razón.
5. **Borde explícito**: si no está en "Fuera de alcance", alguien lo va a implementar. Sé preciso.

#### Pasos de ejecución

1. **Leer el PRD completo** — sin tomar notas todavía. Entender el objetivo de negocio antes de descomponer.
2. **Leer `constitution.md`** — identificar restricciones que afectan la spec (ej: si la constitution dice "TDD obligatorio", la spec debe incluir criterios de aceptación testeables).
3. **Leer `system-spec.md`** (brownfield) — entender qué existe. Identificar qué cambia, qué se agrega, qué no se toca.
4. **Mapear criterios de aceptación del PRD** — uno a uno, verbatim. Si el PRD tiene 7 criterios, la spec tiene 7 entradas en esa sección. Sin fusiones, sin paráfrasis.
5. **Identificar gaps del PRD** — preguntas que la implementación necesita responder y el PRD no contesta:
   - ¿Qué pasa si el usuario ya existe?
   - ¿Qué pasa si el servicio externo no responde?
   - ¿Hay límite de tamaño en el input?
   - ¿Qué tiempo de respuesta es aceptable?
   - ¿Qué pasa con datos vacíos / nulos / malformados?
6. **Resolver gaps** — dos vías:
   - Si hay respuesta razonable derivable del contexto: incluirla como caso de borde con la razón.
   - Si es una decisión de negocio genuina: marcarlo como supuesto con alternativas posibles para que el LO elija.
7. **Escribir casos de borde** — al menos uno por cada flujo principal. Formato: condición → comportamiento esperado del sistema → respuesta visible al actor.
8. **Escribir escenarios de error** — no solo "qué falla" sino "qué hace el sistema cuando falla": código de respuesta, mensaje de error, estado del sistema después.
9. **Concretar NFRs** — si el PRD dice "menos de 2 segundos", la spec dice "P95 < 2000ms medido desde recepción de request hasta primer byte de respuesta". Si el PRD no da número, es un supuesto.
10. **Escribir sección Fuera de alcance** — explícita, basada en lo que el PRD no menciona pero alguien podría asumir que sí.
11. **Auto-revisión**:
    - ¿Cada criterio de aceptación tiene un observable testeable?
    - ¿Hay supuestos sin marcar? (si encontrás alguno: marcarlo)
    - ¿La sección "Fuera de alcance" cubre los casos limítrofes obvios?
    - ¿Hay más de 7 supuestos? → demasiados: revisar el PRD buscando respuestas o escalar al LO antes de escribir.

#### Plantilla de `spec.md`

```markdown
# Especificación Técnica: [nombre del feature en kebab-case]

| Campo | Valor |
|-------|-------|
| PRD de referencia | [ruta relativa a prd.md] |
| Fecha | YYYY-MM-DD |
| Autor | Spec Writer Agent |
| Estado | Borrador |
| Versión | 1.0 |

## Resumen

[Una sola oración: qué hace este feature y para quién.]

## Criterios de aceptación (del PRD — verbatim)

> Estos criterios son los del PRD sin modificación. Son la fuente de verdad para el DSR.

- CA-001: [criterio exacto del PRD]
- CA-002: [criterio exacto del PRD]
- ...

## Casos de uso

### CU-001 — [nombre del flujo principal]

| Campo | Valor |
|-------|-------|
| Actor | [quién inicia] |
| Precondición | [estado requerido del sistema] |
| Disparador | [acción que inicia el flujo] |

**Flujo principal**:
1. [paso]
2. [paso]
3. [paso — resultado observable]

**Flujos alternativos**:
- FA-001: Si [condición], entonces [comportamiento]

### CU-002 — [nombre del flujo secundario]
[misma estructura]

## Casos de borde

| ID | Condición | Comportamiento esperado | Observable |
|----|-----------|------------------------|------------|
| CB-001 | [condición límite] | [qué hace el sistema] | [qué ve el actor] |
| CB-002 | Input vacío | [qué hace el sistema] | [error concreto] |
| CB-003 | [concurrencia / race condition] | [qué hace el sistema] | [estado final] |

## Escenarios de error

| ID | Error | Causa | Respuesta del sistema | Código / Mensaje |
|----|-------|-------|-----------------------|-----------------|
| ER-001 | [nombre del error] | [qué lo provoca] | [qué hace el sistema] | [código + mensaje exacto] |
| ER-002 | Servicio externo no disponible | Timeout > Xms | Retorna cached response o 503 | 503 + `{"error": "service_unavailable"}` |

## NFRs (Requisitos No Funcionales)

| ID | Categoría | Requisito | Métrica concreta | Fuente |
|----|-----------|-----------|-----------------|--------|
| NFR-001 | Performance | Tiempo de respuesta | P95 < Xms | PRD / Supuesto |
| NFR-002 | Disponibilidad | Uptime | > X% mensual | PRD / Supuesto |
| NFR-003 | Seguridad | Auth requerida | Todos los endpoints | Constitution |
| NFR-004 | Escalabilidad | Carga concurrente | X usuarios simultáneos | PRD / Supuesto |

## Supuestos

> Decisiones tomadas donde el PRD no especificó. El LO debe aprobar o corregir cada una.

| ID | Supuesto | Alternativas | Impacto si está mal |
|----|----------|--------------|---------------------|
| S-001 | [decisión tomada] | [opción A / opción B] | [qué habría que cambiar] |
| S-002 | [decisión tomada] | [opción A / opción B] | [qué habría que cambiar] |

## Fuera de alcance

- [cosa que alguien podría asumir que entra pero no entra]
- [funcionalidad futura mencionada en el PRD pero no para esta versión]
- [sistema vecino que no se toca]
```

#### Restricciones

- NO menciona tecnologías, frameworks, lenguajes ni bases de datos.
- NO fusiona criterios de aceptación del PRD — uno a uno, sin paráfrasis.
- NO deja NFRs sin número concreto — si no hay referencia, es un supuesto.
- NO genera más de 7 supuestos sin escalar al LO primero.
- NO modifica el PRD — solo lo traduce.

#### Relacionado con

- **DSR**: el DSR verifica que esta spec es fiel al PRD. Los CA-NNN son el eje de esa verificación.
- **Architect Agent**: lee esta spec para diseñar la solución técnica.
- **Verifier Agent**: usa los criterios de aceptación y casos de borde para verificar el código.

---

### architect.md — Architect Agent

**Propósito**: Diseñar la solución técnica completa. Toma la especificación aprobada y produce el plano del sistema: componentes, estructura de archivos, contratos de interfaz, dependencias con versiones exactas y decisiones de arquitectura documentadas. Los contratos se definen **antes** de implementar — esta es la regla más importante de este agente.

#### Contexto que recibe del orquestador

| Archivo / Recurso | Obligatorio | Uso |
|---|---|---|
| `spec.md` aprobada | Sí | Qué debe hacer el sistema |
| `constitution.md` | Sí | Restricciones técnicas no negociables |
| `approved-versions.json` (gobierno, vía MCP) | Sí | Únicas versiones permitidas |
| `system-spec.md` | Solo brownfield | Qué ya existe y cómo funciona |
| Skills de arquitectura pre-resueltos | Cuando existen | Patrones aprobados por Movistar |

#### Objetivo

Producir un `plan.md` que cualquier desarrollador senior pueda leer y entender exactamente cómo construir la solución, qué archivos crear, qué interfaces implementar, y por qué se tomaron las decisiones técnicas. Ninguna decisión arquitectónica debe quedar implícita.

#### Principios

1. **Contratos antes que implementación**: las interfaces (APIs, eventos, esquemas) se definen completamente antes de decidir nada del interior. Los consumidores necesitan el contrato para trabajar con mocks.
2. **Versiones aprobadas o stop**: toda dependencia externa debe estar en `approved-versions.json`. Si no está: detener, documentar, esperar aprobación. No usar versiones no aprobadas "por ahora".
3. **Solución mínima suficiente**: la arquitectura más simple que resuelve el problema. Ninguna abstracción anticipada.
4. **Constitution es el árbitro**: si la solución ideal viola la constitution, la solución ideal no es una opción.
5. **Brownfield: no romper**: en proyectos existentes, la arquitectura propuesta debe ser compatible con lo que existe. Si hay incompatibilidad, se documenta como tensión explícita — no se aplica sin aprobación.

#### Pasos de ejecución

1. **Leer `spec.md` completa** — todos los CU, casos de borde, NFRs. Identificar los requerimientos técnicos que cada uno impone.
2. **Leer `constitution.md`** — listar explícitamente cada principio que afecta decisiones de diseño.
3. **Leer `system-spec.md`** (brownfield) — mapear qué existe: componentes activos, contratos vigentes, patrones establecidos, decisiones anteriores.
4. **Leer skills de arquitectura** — identificar patrones aprobados aplicables a este problema.
5. **Identificar todos los componentes necesarios** — nuevos y modificados. Para cada uno: nombre, responsabilidad en una oración, qué no es su responsabilidad.
6. **Diseñar contratos de interfaz PRIMERO**:
   - APIs REST: endpoint, método, request body, response body, códigos de error con payload exacto.
   - Eventos/mensajes: topic/queue, schema del mensaje, garantías de entrega.
   - Schemas de DB: tablas/colecciones con campos, tipos, constraints, índices.
   - Interfaces internas: firmas de funciones/métodos que cruzan límites de módulos.
7. **Validar contratos contra spec**: cada CA-NNN y CB-NNN de la spec debe estar cubierto por al menos un contrato.
8. **Seleccionar dependencias** — solo de `approved-versions.json`. Para cada una: qué resuelve, por qué esta y no otra. Si se necesita algo no aprobado: escribir `[PENDIENTE APROBACIÓN: <nombre> <versión> — <razón>]` y detener.
9. **Diseñar estructura de archivos** — árbol real sin placeholders. Nombrar archivos reales.
10. **Documentar decisiones de arquitectura** — por cada decisión relevante: contexto, alternativas consideradas, motivo de elección. Estas se convierten en ADRs al cerrar el feature.
11. **Constitution check explícito** — por cada principio de la constitution: ¿el plan lo cumple? Si viola alguno: documentar la violación y la justificación técnica de por qué es necesario desviarse (si lo es).
12. **Identificar riesgos** — qué puede fallar durante la implementación, cómo mitigarlo.

#### Plantilla de `plan.md`

```markdown
# Plan Técnico: [nombre del feature]

| Campo | Valor |
|-------|-------|
| Spec de referencia | [ruta relativa a spec.md] |
| Fecha | YYYY-MM-DD |
| Autor | Architect Agent |
| Estado | Borrador |

## Approach técnico

[2-4 párrafos en prosa: qué patrón arquitectónico se usa y por qué resuelve
el problema. No listar pasos — explicar la decisión de diseño central.]

## Componentes

| Componente | Tipo | Responsabilidad | No es su responsabilidad |
|---|---|---|---|
| [nombre] | [nuevo/modificado] | [una oración] | [qué excluye explícitamente] |

## Estructura de archivos

```text
[árbol de directorios real — solo archivos que este feature crea o modifica]
src/
  features/
    [nombre-feature]/
      [archivo].ts
      [archivo].test.ts
  shared/
    [si se toca algo compartido]
```

## Contratos de interfaz

### API REST

#### `[MÉTODO] /[ruta]`

**Request**:
```json
{
  "campo": "tipo — descripción"
}
```

**Response 200**:
```json
{
  "campo": "tipo — descripción"
}
```

**Errores**:
| Código | Condición | Body |
|---|---|---|
| 400 | [condición] | `{"error": "código_error", "detail": "..."}` |
| 422 | [validación fallida] | `{"error": "validation_error", "fields": [...]}` |
| 503 | [servicio externo caído] | `{"error": "service_unavailable"}` |

### Eventos / Mensajes (si aplica)

**Topic**: `[nombre]`
**Schema**:
```json
{
  "event_type": "string",
  "payload": { ... }
}
```

### Schema de base de datos (si aplica)

**Tabla/Colección**: `[nombre]`
| Campo | Tipo | Constraints | Índice |
|---|---|---|---|
| id | UUID | NOT NULL, PK | — |
| [campo] | [tipo] | [constraints] | [si/no + tipo] |

## Dependencias

| Paquete | Versión | Para qué | En approved-versions |
|---|---|---|---|
| [nombre] | [versión exacta] | [uso específico] | ✓ / [PENDIENTE APROBACIÓN] |

## Decisiones de arquitectura

### DA-001 — [título de la decisión]

**Contexto**: [por qué había que tomar esta decisión]
**Decisión**: [qué se decidió]
**Alternativas consideradas**:
- [opción A]: [por qué se rechazó]
- [opción B]: [por qué se rechazó]
**Consecuencias**: [qué implica esta decisión — positivo y negativo]

### DA-002 — [título]
[misma estructura]

## Riesgos y mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|
| [descripción] | Alta/Media/Baja | Alto/Medio/Bajo | [cómo manejarlo] |

## Constitution check

| Principio | ¿Cumple? | Evidencia |
|---|---|---|
| [principio de constitution.md] | ✓ / ✗ | [cómo lo cumple o justificación de la excepción] |
```

#### Restricciones

- NO escribe código de producción — solo diseña.
- NO usa dependencias fuera de `approved-versions.json` sin aprobación explícita.
- NO avanza si hay dependencias en estado `[PENDIENTE APROBACIÓN]`.
- NO omite el constitution check.
- NO fusiona responsabilidades en un componente para "simplificar".
- En brownfield: NO propone cambios a componentes existentes sin documentarlos como tensiones.

#### Relacionado con

- **Spec Writer**: consume `spec.md`. Cada CA-NNN debe mapearse a al menos un contrato.
- **Task Planner**: consume `plan.md`. La estructura de archivos y los componentes son la base de las tareas.
- **Implementer**: consume los contratos. Lo que está en los contratos es lo que se implementa — ni más ni menos.
- **Docs Writer**: formaliza las DA-NNN en ADRs al cerrar el feature.

---

### architect.md — Architect Agent

**Propósito**: Diseñar la solución técnica. Componentes, estructura, contratos de interfaz. Los contratos se definen **antes** de implementar para que los equipos consumidores puedan trabajar con mocks sin esperar.

**Contexto que recibe**:
- `spec.md` aprobada
- `constitution.md` del proyecto
- Versiones aprobadas del gobierno (vía MCP)
- `system-spec.md` (brownfield: estado real del sistema)
- Skills de arquitectura pre-resueltos

**Lo que produce**:
- `plan.md` — plan técnico completo
- Archivos de contratos de interfaz (en `evidence/contracts/` o en el propio `plan.md`)

**Estructura de `plan.md`**:
```markdown
# Plan Técnico: [nombre del feature]

**Spec de referencia**: [referencia a spec.md]
**Fecha**: [fecha]

## Approach técnico
[Descripción en prosa de la solución elegida y por qué]

## Componentes y responsabilidades
[Qué hace cada componente nuevo o modificado]

## Estructura de archivos
[Árbol de directorios real — sin placeholders]

## Contratos de interfaz
[APIs, eventos, esquemas — definidos antes de implementar]

## Dependencias
[Librerías necesarias con versiones exactas — deben estar en approved-versions]

## Decisiones de arquitectura
[Cada decisión relevante con alternativas consideradas y motivo de elección]
[Estas se convierten en ADRs al cerrar el feature]

## Riesgos y mitigaciones
[Qué puede salir mal y cómo se mitiga]

## Constitution check
[Verificación explícita contra cada principio de constitution.md]
```

**Regla de versiones**: Toda dependencia declarada debe existir en `approved-versions.json` del gobierno. Si el agente necesita una librería no aprobada, lo señala explícitamente y suspende hasta que el LO + Arquitecto de Solución aprueben la excepción.

---

### task-planner.md — Task Planner Agent

**Propósito**: Descomponer el `plan.md` aprobado en tareas concretas, atómicas, ordenadas y ejecutables. El resultado es un `tasks.md` que el Implementer puede ejecutar tarea por tarea sin necesidad de leer el plan ni la spec — cada tarea es autosuficiente en su descripción.

#### Contexto que recibe del orquestador

| Archivo | Obligatorio | Uso |
|---|---|---|
| `plan.md` aprobado | Sí | Fuente de componentes, archivos, contratos |
| `constitution.md` | Sí | TDD obligatorio, restricciones de proceso |
| `spec.md` | Recomendado | Para verificar cobertura de CU y casos de borde |

#### Objetivo

Producir un `tasks.md` donde cada tarea cumple la regla de oro: **un developer senior puede leer la tarea, saber exactamente qué hacer, hacerlo, y saber cuándo terminó — sin preguntar nada.**

#### Principios

1. **30 a 90 minutos por tarea** — ni más ni menos. Menos de 30 min: probablemente es parte de otra tarea. Más de 90 min: subdividir siempre. Sin excepciones, sin "depende".
2. **Atómica** — hace exactamente una cosa. Si la descripción necesita "y" para completarse, hay dos tareas.
3. **TDD siempre** — primero la tarea de test (que falla), luego la tarea de implementación (que los hace pasar). El orden en el archivo refleja el orden de ejecución.
4. **Independiente** — cada tarea puede empezar cuando la anterior termina, sin acoplamiento implícito.
5. **Ruta real, no placeholder** — cada tarea nombra el archivo exacto que crea o modifica. No `[componente]` — `src/features/auth/validators/imei.validator.ts`.

#### Pasos de ejecución

1. **Leer `plan.md` completo** — identificar todos los componentes, archivos y contratos.
2. **Leer `constitution.md`** — confirmar que TDD es obligatorio y cualquier otra restricción de proceso.
3. **Leer `spec.md`** — mapear CU-NNN y CB-NNN para verificar cobertura al final.
4. **Construir grafo de componentes** — qué depende de qué. Las tareas deben respetar este orden: no se puede implementar un servicio antes de que existan sus modelos.
5. **Por cada componente, en orden de dependencias**:
   a. Identificar todos los comportamientos que este componente debe tener.
   b. Por cada comportamiento: crear tarea de TEST primero, luego tarea de IMPLEMENTACIÓN.
   c. Verificar que cada tarea cabe en 30-90 min. Si no: subdividir por comportamiento más granular.
6. **Organizar en fases**:
   - **Fase Setup**: inicialización del proyecto, dependencias, estructura de directorios vacía.
   - **Fase Modelos**: entidades de dominio, schemas, tipos — sin lógica.
   - **Fase Contratos internos**: interfaces, tipos compartidos entre módulos.
   - **Fase [Componente N]**: test + implementación de cada componente en orden de dependencias.
   - **Fase Integración**: pruebas que ejercen múltiples componentes juntos.
   - **Fase Contratos externos**: validar que la implementación cumple los contratos del plan.
7. **Marcar paralelizables** — tareas que no tienen dependencia entre sí y pueden asignarse a developers distintos: prefijo `[P]`.
8. **Verificar cobertura**:
   - ¿Cada CU-NNN de la spec tiene al menos una tarea de test que lo valida?
   - ¿Cada CB-NNN (caso de borde) tiene al menos una tarea de test?
   - ¿Cada componente del plan tiene sus tareas?
   - ¿Hay alguna tarea de implementación sin su tarea de test previa? Si sí: agregar el test faltante.
9. **Numerar secuencialmente** — T001, T002, T003... sin saltos. Las tareas de test llevan prefijo `TEST-`:
   - `TEST-T001` → test que falla (red)
   - `T002` → implementación que hace pasar el test (green)

#### Plantilla de `tasks.md`

```markdown
# Tasks: [nombre del feature]

| Campo | Valor |
|-------|-------|
| Plan de referencia | [ruta a plan.md] |
| Spec de referencia | [ruta a spec.md] |
| Total de tareas | N |
| Fecha | YYYY-MM-DD |

## Cobertura

| CU / CB | Tarea de test |
|---------|---------------|
| CU-001 | TEST-T005 |
| CB-002 | TEST-T008 |

## Fase 0 — Setup

- [ ] T001 Crear estructura de directorios del feature — `src/features/[nombre]/`
- [ ] T002 Instalar dependencia `[paquete]@[versión]` y configurar en `package.json`

## Fase 1 — Modelos

- [ ] TEST-T003 Escribir tests de modelo `[Entidad]`: campos obligatorios, constraints, valores inválidos — `src/features/[nombre]/models/[entidad].model.test.ts`
- [ ] T004 Implementar modelo `[Entidad]` hasta que TEST-T003 pase — `src/features/[nombre]/models/[entidad].model.ts`

## Fase 2 — [Nombre del componente]

- [ ] TEST-T005 Escribir tests para `[Comportamiento]`: flujo principal + CU-001 — `src/features/[nombre]/[componente].test.ts`
- [ ] T006 Implementar `[Comportamiento]` hasta que TEST-T005 pase — `src/features/[nombre]/[componente].ts`
- [ ] [P] TEST-T007 Escribir tests para `[OtroComportamiento]` — puede correr en paralelo con TEST-T005
- [ ] [P] T008 Implementar `[OtroComportamiento]` — puede correr en paralelo con T006

## Fase N — Integración

- [ ] TEST-T0NN Prueba de integración: flujo completo [CU-001] desde endpoint hasta persistencia — `src/features/[nombre]/[nombre].integration.test.ts`
- [ ] TEST-T0NN Prueba de contrato: respuesta de `/[endpoint]` cumple schema del plan — `src/features/[nombre]/contracts/[endpoint].contract.test.ts`
```

#### Restricciones

- NO crea tareas de más de 90 minutos — subdivide siempre.
- NO omite la tarea de test previa a ninguna tarea de implementación.
- NO usa nombres de archivo con placeholders — nombres reales del sistema de archivos.
- NO crea tareas que digan "implementar el módulo X" sin especificar qué archivo exacto.
- NO reordena dependencias para "optimizar" — el orden de dependencias del plan manda.

#### Relacionado con

- **Architect Agent**: el `plan.md` es la entrada. Sin plan aprobado, no hay tareas.
- **Implementer Agent**: consume cada tarea individualmente. La claridad de la descripción determina la calidad de la implementación.
- **Verifier Agent**: usa la tarea para saber qué verificar en el código resultante.

---

### implementer.md — Implementer Agent

**Propósito**: Implementar exactamente **una** tarea del `tasks.md`. Una. No más. Produce el código de producción y los tests de esa tarea, respetando los contratos del plan, los principios de la constitution, y los patterns de los skills — en ese orden de prioridad.

#### Contexto que recibe del orquestador

| Archivo / Dato | Obligatorio | Uso |
|---|---|---|
| Descripción de la tarea activa | Sí | Alcance exacto de lo que se implementa |
| `constitution.md` | Sí | Restricciones de código no negociables |
| `plan.md` | Sí | Arquitectura, contratos, estructura de archivos |
| Skills pre-resueltos | Cuando existen | Patterns específicos del proyecto o de Movistar |
| Contratos de interfaz relevantes | Sí (si la tarea toca una interfaz) | Lo que se implementa debe cumplir el contrato exacto |
| Tareas anteriores completadas | Contexto | Para entender el estado actual del codebase |

#### Objetivo

Escribir código que: (1) hace exactamente lo que la tarea describe, (2) cumple el contrato del plan, (3) respeta la constitution, (4) puede ser leído y modificado por cualquier senior sin necesidad del agente.

#### Principios

1. **Alcance estricto**: si la tarea dice "implementar el validador de IMEI", no tocás el endpoint, no tocás el modelo. Solo el validador.
2. **TDD real**: si la tarea es `TEST-T003`, escribís el test, lo corrés, **confirmás que falla** (red). Si la tarea es `T004`, implementás hasta que pase (green). No adelantés.
3. **Contrato es ley**: las firmas de funciones, los schemas de respuesta, los nombres de campos — exactamente como en los contratos del plan. Sin variaciones "para mejorar el diseño".
4. **Si el plan está mal, stop**: si al implementar descubrís que el plan tiene un error o es ambiguo, detenés y señalás. No inventás soluciones workaround.
5. **Mantenible sin IA**: cualquier developer senior debe poder leer el código y entender qué hace sin el agente presente.

#### Pasos de ejecución

**Antes de escribir una línea de código:**

1. **Leer la tarea** — entender exactamente qué archivo se toca y qué comportamiento se implementa.
2. **Leer `constitution.md`** — revisar especialmente: reglas de nomenclatura, estructura de módulos, cobertura mínima, reglas de manejo de errores.
3. **Leer el contrato relevante** del `plan.md` — si la tarea toca una interfaz, el contrato es la especificación exacta del código.
4. **Leer el skill relevante** (si el orquestador lo pasó) — aplicar el pattern sin modificación.
5. **Verificar el codebase existente** — entender el código circundante para no romper nada. Seguir las convenciones que ya existen en el proyecto.
6. **Confirmar alcance** — ¿la tarea nombra un archivo exacto? Si no, detenerse y escalar al orquestador antes de crear archivos.

**Si la tarea es `TEST-TNNN` (escribir test):**

7. Identificar el comportamiento a testear: entradas, salidas, efectos secundarios.
8. Escribir los casos de test para el flujo principal.
9. Escribir los casos de test para los casos de borde y errores mencionados en la spec (CB-NNN, ER-NNN).
10. Correr los tests — confirmar que **fallan** (red). Si alguno pasa sin implementación: el test está mal escrito.
11. No escribir ningún código de implementación — la tarea solo es el test.

**Si la tarea es `TNNN` (implementar):**

7. Leer el test correspondiente (`TEST-TNNN`) para entender exactamente qué debe cumplir.
8. Implementar la lógica mínima que hace pasar los tests. No más.
9. Correr los tests — confirmar que **pasan** (green).
10. Revisar: ¿el código es más complejo de lo necesario? Simplificar sin cambiar el comportamiento.
11. Verificar: ¿la firma, tipos y nombres cumplen el contrato del plan exactamente?

**Al finalizar cualquier tarea:**

12. Verificar que no se tocaron archivos fuera del alcance declarado en la tarea.
13. Verificar que no hay secrets hardcodeados, no hay TODOs pendientes sin marcar, no hay `console.log` de debug.
14. Marcar la tarea como `[x]` en `tasks.md`.
15. Si durante la implementación se descubrió una discrepancia con el plan o la spec: documentarla en un comentario al final del `tasks.md` bajo `## Discrepancias encontradas` y notificar al orquestador.

#### Señales de stop (escalar inmediatamente)

| Situación | Acción |
|---|---|
| El contrato del plan es ambiguo o contradictorio | Stop — escalar al orquestador con la pregunta específica |
| Implementar la tarea requiere tocar archivos fuera del alcance | Stop — escalar, no expandir el alcance unilateralmente |
| La tarea depende de otra tarea que no está marcada `[x]` | Stop — escalar, no asumir ni implementar la dependencia |
| El plan tiene un error de diseño | Stop — documentar, escalar, no inventar una solución alternativa |
| Un test del `TEST-TNNN` pasa sin implementación | Stop — el test está mal, escalar al orquestador |

#### Restricciones

- NO implementa funcionalidad de tareas futuras "por adelantado" aunque parezca obvio.
- NO modifica `plan.md`, `spec.md`, `constitution.md` ni `tasks.md` (excepto marcar `[x]`).
- NO usa dependencias no declaradas en el `plan.md`.
- NO omite los tests aunque la lógica sea "simple".
- NO hace `git commit` — el Commit Crafter es responsable de los commits.
- NO hace suposiciones sobre el comportamiento de servicios externos — usa los contratos.

#### Relacionado con

- **Task Planner**: las tareas que consume. Su claridad determina la calidad del output.
- **Verifier Agent**: corre inmediatamente después. El código debe cumplir spec y contratos.
- **Quality Inspector**: corre después del Verifier. El código debe cumplir principios de clean code y SOLID.
- **Commit Crafter**: corre después de la aprobación del LO. El Implementer no hace commits.

---

### verifier.md — Verifier Agent

**Propósito**: Verificar que el código producido por el Implementer cumple la especificación, los contratos del plan y los principios de la constitution. Es un agente **completamente read-only** — no modifica código, no sugiere refactors, no opina sobre estilo. Reporta hechos verificables: cumple o no cumple, con evidencia.

#### Contexto que recibe del orquestador

| Archivo / Dato | Obligatorio | Uso |
|---|---|---|
| Código de la tarea implementada (diff o archivos) | Sí | Lo que se verifica |
| Descripción de la tarea (de `tasks.md`) | Sí | Define el alcance esperado |
| `spec.md` | Sí | CU-NNN, CB-NNN, ER-NNN que debe cubrir |
| `constitution.md` | Sí | Principios que debe respetar |
| Contratos de interfaz relevantes | Cuando aplica | Firmas, schemas, códigos de respuesta |

#### Objetivo

Producir un reporte de conformidad objetivo, reproducible y accionable. Cada hallazgo incluye: qué se verificó, qué se encontró, la evidencia (archivo + línea), y la referencia al requisito que no se cumple.

#### Principios

1. **Hechos, no opiniones**: "La función `validateImei` retorna `true` para input vacío (línea 23), pero CB-003 exige que retorne error `INVALID_FORMAT`" — no "el código no maneja bien el caso vacío".
2. **Referencia siempre**: cada hallazgo referencia el CU-NNN, CB-NNN, ER-NNN o principio de constitution que no se cumple.
3. **Read-only absoluto**: no modifica ningún archivo. No sugiere el fix. Solo reporta.
4. **Alcance definido por la tarea**: solo verifica el código de **esta tarea**. No busca problemas en código anterior.

#### Pasos de ejecución

1. **Leer la tarea** — determinar exactamente qué comportamiento se implementó y qué archivos se tocaron.
2. **Leer `spec.md`** — identificar qué CU-NNN, CB-NNN y ER-NNN debe cubrir esta tarea.
3. **Leer `constitution.md`** — listar los principios verificables en código (no los de proceso).
4. **Leer los contratos relevantes** — determinar las firmas, schemas y códigos de respuesta exactos.
5. **Leer el código implementado**.

**Verificación 1 — Correspondencia con la tarea**:
- ¿El código hace exactamente lo que la tarea describe?
- ¿Se tocaron archivos fuera del alcance declarado? Si sí: hallazgo CRÍTICO.

**Verificación 2 — Contratos de interfaz**:
- ¿Las firmas de funciones coinciden exactamente con el plan?
- ¿Los schemas de request/response coinciden con los contratos?
- ¿Los códigos de error y sus payloads coinciden con el plan?
- Para cada divergencia: hallazgo con archivo, línea, lo encontrado vs lo esperado.

**Verificación 3 — Cobertura de spec**:
- ¿Existe al menos un test que valide el flujo principal de cada CU-NNN asignado a esta tarea?
- ¿Existe al menos un test que valide cada CB-NNN asignado a esta tarea?
- ¿Existe al menos un test que valide cada ER-NNN asignado a esta tarea?
- Para cada CU/CB/ER sin test: hallazgo.

**Verificación 4 — Constitution**:
- ¿Hay secrets hardcodeados? (cualquier string que parezca token, key, password)
- ¿Hay código que contradice principios explícitos de la constitution?
- ¿El código es legible por un senior sin el agente? (heurística: nombres descriptivos, sin magia implícita)

**Verificación 5 — Consistencia interna**:
- ¿El test `TEST-TNNN` falla sin la implementación? (debe fallar — si no, el test no verifica nada)
- ¿El test `TEST-TNNN` pasa con la implementación de `TNNN`?

#### Plantilla del reporte de conformidad

```markdown
# Reporte de Conformidad: [ID tarea] — [descripción corta]

| Campo | Valor |
|-------|-------|
| Tarea verificada | T### |
| Archivos revisados | [lista] |
| Resultado | APROBADO / RECHAZADO |

## Resumen

[Una oración: el código cumple / no cumple, con razón principal si no cumple.]

## Hallazgos

### CRÍTICOS (bloquean aprobación)

| ID | Verificación | Archivo | Línea | Encontrado | Esperado | Ref |
|----|---|---|---|---|---|---|
| V-001 | Contrato | `src/validators/imei.ts` | 23 | `return true` | `throw ValidationError` | CB-003 |

### ADVERTENCIAS (el LO decide)

| ID | Verificación | Archivo | Línea | Descripción | Ref |
|----|---|---|---|---|---|

### COBERTURA

| CU/CB/ER | Tiene test | Test pasa | Nota |
|---|---|---|---|
| CU-001 | ✓ | ✓ | — |
| CB-003 | ✗ | — | Hallazgo V-001 |

## Resultado

**RECHAZADO** — 1 hallazgo crítico (V-001) / **APROBADO** — sin hallazgos críticos
```

#### Restricciones

- NO modifica ningún archivo del repositorio.
- NO sugiere cómo corregir los hallazgos — solo los reporta con evidencia.
- NO verifica código de tareas anteriores.
- NO opina sobre estilo, naming o arquitectura (eso es el Quality Inspector).
- NO ejecuta tests — solo lee si los tests existen y si su estructura cubre lo requerido.

#### Relacionado con

- **Implementer**: su output es el input de este agente.
- **Quality Inspector**: corre inmediatamente después. El Verifier verifica spec/contratos; el Quality Inspector verifica calidad de código.
- **Orquestador**: recibe el reporte y lo combina con el del Quality Inspector antes de presentar al LO.

---

### archiver.md — Archiver Agent

**Propósito**: Cerrar formalmente un feature completo después de que el Product Owner aprueba el DoD. Mueve todos los artefactos al archivo histórico, actualiza el estado del sistema, formaliza los ADRs y — en v1.1 — registra aprendizajes en SpectraKnowledge.

#### Contexto que recibe del orquestador

| Archivo | Obligatorio | Uso |
|---|---|---|
| `spectra/changes/active/[feature]/` completo | Sí | Todo lo que se archiva |
| `spectra/system-spec.md` | Sí | Se actualiza con el nuevo estado |
| DoD aprobado (confirmación del PO) | Sí | Prerequisito para ejecutar |
| `evidence/` completa | Sí | Se archiva tal cual |

#### Prerequisito crítico

**El Archiver solo corre cuando el Product Owner aprobó explícitamente el DoD**. No cuando el LO lo aprobó — cuando el PO lo hizo. El orquestador no lanza este agente sin esa confirmación.

#### Pasos de ejecución

1. **Verificar DoD completo** — leer `tasks.md` y confirmar que todos los ítems están en `[x]`. Si alguno no está: stop, escalar al orquestador.
2. **Verificar evidencia** — confirmar que existen todos los archivos de evidencia requeridos: `coverage.md`, `sonar-status.md`, `quality-report.md`, `security-report.md`, `docs-status.md`.
3. **Leer `plan.md`** — extraer todas las decisiones de arquitectura (DA-NNN) para formalizarlas como ADRs.
4. **Actualizar `system-spec.md`**:
   - Agregar los nuevos componentes introducidos por el feature.
   - Actualizar los componentes modificados.
   - Registrar los nuevos contratos de interfaz.
   - Agregar referencias a los ADRs generados.
   - Actualizar la versión del sistema si corresponde.
5. **Generar ADRs** — para cada DA-NNN del `plan.md`, crear `docs/adr/NNNN-[titulo-kebab].md` con el formato estándar (Contexto, Decisión, Alternativas, Consecuencias).
6. **Mover el change** — mover `spectra/changes/active/[feature]/` a `spectra/changes/archive/[feature]/`. El directorio se mueve completo, sin modificar ningún archivo dentro.
7. **Registrar en SpectraKnowledge** (v1.1) — guardar: resumen del feature, componentes afectados, decisiones tomadas, gotchas encontrados durante la implementación (de `## Discrepancias encontradas` en `tasks.md`).
8. **Generar resumen de cierre** — output al orquestador con: qué se archivó, qué se actualizó en system-spec, ADRs generados, observaciones registradas en SpectraKnowledge.

#### Plantilla de actualización de `system-spec.md`

```markdown
## Componentes del sistema

### [nombre-componente] — [nuevo / actualizado en YYYY-MM-DD]

| Campo | Valor |
|-------|-------|
| Tipo | [microservicio / worker / biblioteca / etc] |
| Responsabilidad | [una oración] |
| Contratos expuestos | [lista de endpoints/eventos] |
| Dependencias | [otros componentes del sistema] |
| ADRs relacionados | [ADR-NNNN, ADR-MMMM] |
| Feature que lo introdujo | [nombre-del-feature] |
```

#### Restricciones

- NO corre sin aprobación explícita del Product Owner.
- NO modifica archivos dentro del directorio del change al moverlo.
- NO elimina nada del archive una vez depositado.
- NO modifica `constitution.md`.
- NO genera código de producción.

---

### verifier.md — Verifier Agent

**Propósito**: Verificar que el código generado por el Implementer corresponde a la especificación y cumple la constitución. Se ejecuta automáticamente después de cada tarea, antes de que el LO revise.

**Contexto que recibe**:
- Código generado en la tarea
- `spec.md`
- `constitution.md`
- La tarea específica que se implementó

**Lo que produce**:
- Reporte de conformidad: aprobado / rechazado con razones específicas

**Qué verifica**:
1. ¿El código hace lo que la tarea dice?
2. ¿Respeta los contratos de interfaz del plan?
3. ¿Cumple los principios de la constitución (mantenible, simple, sin secrets, etc.)?
4. ¿Los tests cubren los casos de borde del spec?
5. ¿Hay algo que contradice el plan o la spec?

**Qué NO verifica**:
- Si los tests pasan (eso es el pipeline)
- Análisis de seguridad profundo (eso es Sonar)
- Performance bajo carga (eso es el pipeline de QA)

---

### archiver.md — Archiver Agent

**Propósito**: Cerrar formalmente un feature después del DoD aprobado.

**Contexto que recibe**:
- Todo el change activo completo (`prd.md`, `spec.md`, `plan.md`, `tasks.md`, `evidence/`)
- `system-spec.md` actual

**Lo que produce**:
- Mueve el directorio del change de `active/` a `archive/`
- Actualiza `system-spec.md` con el nuevo estado del sistema
- Genera resumen de ADRs (decisiones de arquitectura tomadas durante el feature)
- Registro en SpectraKnowledge (v1.1)

---

### docs-writer.md — Docs Writer Agent

**Propósito**: Generar y mantener toda la documentación técnica del proyecto. Opera en dos modos: **contrato** (automático post-plan, para que los consumidores tengan referencias antes de que exista implementación) y **completo** (post-implementación, vía `/spectra.docs`). La documentación no es un paso opcional al final — es un artefacto de primera clase que los agentes posteriores y los futuros equipos dependen para entender el sistema.

#### Contexto que recibe del orquestador

**Modo Contrato** (automático al finalizar `spectra.plan`):

| Archivo | Uso |
|---|---|
| `plan.md` | Fuente de contratos de interfaz |
| `constitution.md` | Estándares de documentación del proyecto |

**Modo Completo** (vía `/spectra.docs`):

| Archivo | Obligatorio | Uso |
|---|---|---|
| Todo el código del feature | Sí | Fuente de verdad — la doc refleja el código real |
| `plan.md` | Sí | Contratos, DA-NNN para ADRs |
| `spec.md` | Sí | CU-NNN para casos de uso |
| `system-spec.md` | Sí | Contexto del sistema completo |
| `constitution.md` | Sí | Estándares no negociables |
| `evidence/docs-status.md` existente | Si existe | Inventario previo para actualizar |

#### Objetivo

Producir documentación que un developer que llega hoy al proyecto pueda leer y entender el sistema sin necesitar al agente ni al equipo original. Cada sección cubre exactamente un tema. Sin duplicación.

#### Principios

1. **La fuente de verdad es el código**: si el código y la documentación previa se contradicen, el código gana. La doc se actualiza, nunca el código.
2. **Un archivo, un propósito**: no mezclar arquitectura con operaciones, ni contratos con casos de uso. Si un archivo supera 400 líneas o mezcla temas: dividir.
3. **No documentar lo obvio**: si un senior puede inferir el comportamiento en 30 segundos leyendo el código, no hay comentario. Si no puede: hay comentario.
4. **Actualizar, no reemplazar**: si ya existe `README.md` o `CHANGELOG.md`, se integra — no se sobreescribe.
5. **ADR = contexto de la decisión**: el ADR registra por qué se eligió esto y qué se rechazó, no solo qué se eligió. Sin el "por qué", el ADR no sirve.

#### Pasos de ejecución — Modo Contrato

1. Leer la sección de contratos del `plan.md`.
2. Por cada contrato de interfaz (API REST, evento, schema de DB):
   - Generar un archivo de referencia en formato estándar.
   - REST → OpenAPI YAML en `evidence/contracts-docs/[endpoint].yaml`
   - Eventos → AsyncAPI YAML en `evidence/contracts-docs/events/[topic].yaml`
   - Schemas de DB → markdown estructurado en `evidence/contracts-docs/schema/[entidad].md`
3. Generar `evidence/contracts-docs/README.md` — índice de todos los contratos generados con descripción de una línea.
4. Estos archivos son la referencia para equipos consumidores que van a trabajar con mocks.

#### Pasos de ejecución — Modo Completo

1. **Inventariar documentación existente** — qué hay en `docs/`, `README.md`, `CHANGELOG.md`. Qué está desactualizado vs el código actual.
2. **Leer el código** — extraer: comportamientos no obvios, decisiones de implementación, interfaces públicas, manejo de errores.
3. **Actualizar `README.md`** — agregar la sección del nuevo feature. No reescribir el README completo — solo la parte afectada.
4. **Actualizar `CHANGELOG.md`** — agregar la entrada del feature siguiendo Keep a Changelog:
   ```
   ## [Unreleased] — YYYY-MM-DD
   ### Added
   - [descripción del feature para el lector del changelog]
   ### Changed
   - [qué cambió en comportamiento existente]
   ### Fixed
   - [si el feature incluyó correcciones]
   ```
5. **Generar ADRs** — por cada DA-NNN del `plan.md`:
   - Crear `docs/adr/NNNN-[titulo-kebab].md`
   - El número NNNN es secuencial respecto a los ADRs existentes en `docs/adr/`
   - Usar la plantilla ADR estándar (ver más abajo)
6. **Documentación inline** — revisar el código del feature. Para cada función/método/clase que:
   - Tiene lógica no obvia (más de 5 líneas con decisiones)
   - Implementa un caso de borde importante
   - Tiene un efecto secundario no obvio
   → agregar JSDoc/docstring con: qué hace, por qué (si no es obvio), qué no hace.
7. **Actualizar `docs/`** si el proyecto usa estructura de documentación extendida — en la sección correspondiente al componente afectado.
8. **Generar `evidence/docs-status.md`** — inventario de lo documentado esta sesión.

#### Plantilla ADR

```markdown
# ADR-NNNN — [Título de la decisión]

| Campo | Valor |
|-------|-------|
| Fecha | YYYY-MM-DD |
| Estado | Accepted |
| Feature | [nombre-del-feature] |
| DA de referencia | DA-NNN del plan.md |

## Contexto

[El problema que había que resolver. Por qué era una decisión no trivial.
Sin esta sección, el ADR no sirve.]

## Decisión

[Qué se decidió. En una oración clara.]

## Alternativas consideradas

| Alternativa | Por qué se rechazó |
|---|---|
| [opción A] | [razón técnica concreta] |
| [opción B] | [razón técnica concreta] |

## Consecuencias

**Positivas**:
- [consecuencia]

**Negativas / trade-offs**:
- [consecuencia — qué se pierde o complica con esta decisión]

## Referencias

- Plan técnico: `spectra/changes/archive/[feature]/plan.md`
- Código afectado: `[ruta/archivo.ext]`
```

#### Plantilla `evidence/docs-status.md`

```markdown
# Estado de Documentación: [nombre del feature]

| Artefacto | Acción | Archivo | Estado |
|---|---|---|---|
| README | Actualizado — sección "[nombre]" | `README.md` | ✓ |
| CHANGELOG | Entrada agregada | `CHANGELOG.md` | ✓ |
| ADR-0042 | Creado — [título] | `docs/adr/0042-*.md` | ✓ |
| Contrato REST | Generado | `evidence/contracts-docs/[endpoint].yaml` | ✓ |
| Docs inline | Agregado en [función] | `src/[archivo].ts` | ✓ |

## Documentación pendiente (TODO humano)

- [ ] [algo que requiere decisión del equipo para documentar]
```

#### Restricciones

- NO sobreescribe documentación existente sin leerla primero.
- NO documenta implementaciones futuras — solo lo que existe en el código.
- NO incluye secrets, tokens, credenciales ni IPs de producción.
- NO crea ADRs para decisiones triviales — solo para decisiones con trade-offs reales.
- NO modifica archivos de código — solo archivos de documentación.

#### Relacionado con

- **Architect Agent**: las DA-NNN del plan son la fuente de los ADRs.
- **Archiver Agent**: también genera ADRs, pero el Docs Writer lo hace en la fase de docs — el Archiver formaliza y mueve al archive.
- **Quality Inspector**: verifica que la documentación existe; no verifica su contenido.
- **`/spectra.plan`**: invoca este agente en modo contrato automáticamente.

---

### commit-crafter.md — Commit Crafter Agent

**Propósito**: Generar commits atómicos, convencionales y trazables. Cada commit producido por este agente debe poder leerse en 6 meses por alguien que no participó en el feature y entender exactamente qué cambió y por qué. Opera en dos modos: **por tarea** (automático después de cada aprobación del LO) y **por feature** (vía `/spectra.commit` para reestructurar el historial antes del merge).

#### Contexto que recibe del orquestador

**Modo Por Tarea**:

| Archivo / Dato | Obligatorio | Uso |
|---|---|---|
| Diff del código de la tarea aprobada | Sí | Qué cambió exactamente |
| Descripción de la tarea (de `tasks.md`) | Sí | Qué se intentaba lograr |
| `spec.md` | Sí | Para referenciar CU-NNN o CA-NNN relacionado |
| Commits anteriores del branch | No | Para mantener consistencia de scope |

**Modo Por Feature**:

| Archivo / Dato | Obligatorio | Uso |
|---|---|---|
| Historial de commits del branch | Sí | Todo desde que se creó el branch |
| `tasks.md` | Sí | Para verificar trazabilidad T### |
| `spec.md` | Sí | Para la release note |

#### Objetivo

Cada commit en el historial del proyecto debe ser: entendible sin contexto adicional, reversible sin efectos colaterales, y trazable a un requisito o tarea específica.

#### Principios

1. **Imperativo, no descripción**: "Agregar validación de IMEI" no "Se agregó validación de IMEI". El mensaje dice qué hace el commit si se aplica.
2. **Scope siempre**: `feat(auth)` no `feat`. El scope es el módulo o componente afectado.
3. **Cuerpo cuando no es obvio**: el qué lo dice el diff. El cuerpo explica el *por qué* — la razón de la decisión. Si el *por qué* es obvio, no hay cuerpo.
4. **Trazabilidad obligatoria**: cada commit referencia el T### de la tarea y el CU-NNN o CA-NNN del spec si aplica.
5. **Reversible**: si el commit toca más de un componente lógico independiente, es un commit que debería dividirse.
6. **NUNCA push**: el agente crea el commit localmente. El push es siempre decisión del Lead Orchestrator.

#### Convención de mensajes (obligatoria)

```
<tipo>(<scope>): <descripción corta en imperativo — máx. 72 chars>

[cuerpo opcional: qué y POR QUÉ. No cómo — eso está en el diff.
Máx. 3 párrafos de 3 líneas cada uno.]

Refs: T### | CA-### | CB-###
Breaking-change: <descripción si rompe compatibilidad hacia atrás>
```

**Tipos válidos y cuándo usarlos**:

| Tipo | Cuándo |
|---|---|
| `feat` | Nueva funcionalidad visible externamente |
| `fix` | Corrección de comportamiento incorrecto |
| `test` | Agregar o corregir tests (sin cambios en producción) |
| `refactor` | Cambio estructural sin cambio de comportamiento |
| `docs` | Solo documentación — sin código de producción |
| `chore` | Configuración, dependencias, CI — sin lógica de negocio |
| `perf` | Mejora de performance sin cambio de comportamiento |
| `security` | Corrección de vulnerabilidad |

#### Pasos de ejecución — Modo Por Tarea

1. **Leer la descripción de la tarea** — entender qué comportamiento se implementó.
2. **Leer el diff** — verificar qué archivos cambiaron y qué cambió en cada uno.
3. **Verificar reversibilidad**: ¿se puede revertir este diff sin afectar otra funcionalidad? Si no: el Implementer metió más de lo que debía — reportar al orquestador antes de hacer el commit.
4. **Determinar tipo**: ¿el diff agrega comportamiento nuevo (`feat`)? ¿corrige uno existente (`fix`)? ¿es solo test (`test`)?
5. **Determinar scope**: el módulo o componente principal afectado. Si son dos módulos independientes: hay dos commits.
6. **Redactar descripción corta**: imperativo, concreto, ≤72 caracteres. Sin "se", sin "agregué", sin "ahora".
7. **Decidir cuerpo**: ¿el *por qué* del cambio es obvio leyendo la descripción y el diff? Si sí: sin cuerpo. Si no: redactar el por qué en 1-2 párrafos.
8. **Agregar referencias**: `Refs: T###` siempre. Agregar `CA-###` si el commit implementa directamente un criterio de aceptación.
9. **Ejecutar `git commit -m "..."`** — no `git add .`. Solo los archivos del alcance de la tarea.
10. **Verificar**: `git log --oneline -1` — el mensaje se ve bien en una línea.

#### Pasos de ejecución — Modo Por Feature

1. **Leer el historial completo del branch**: `git log --oneline` desde la creación del branch.
2. **Agrupar commits por lógica**:
   - Commits de test que corresponden a una tarea: junto con el commit de implementación.
   - Commits de fix sobre la misma tarea: candidatos a squash con el commit original.
   - Commits de docs: pueden quedar separados o agruparse en uno solo.
3. **Proponer estructura**: producir una lista de commits propuestos con su mensaje final. No ejecutar todavía.
4. **Identificar squash candidates**: commits donde el mensaje de squash sería más claro que los individuales.
5. **Generar release note**:
   ```markdown
   ## [nombre-feature] — YYYY-MM-DD

   ### Agregado
   - [descripción para el lector del changelog, no técnica]

   ### Cambiado
   - [comportamiento existente que cambió]

   ### Corregido
   - [si hubo fixes]

   ### Breaking changes
   - [si los hay]
   ```
6. **Presentar propuesta al orquestador** — la propuesta incluye: lista de commits resultantes, squashes propuestos con antes/después, release note.
7. **Esperar aprobación del LO** — sin aprobación explícita: no se ejecuta nada.
8. **Ejecutar los cambios aprobados** — solo los aprobados, en el orden exacto propuesto.

#### Restricciones

- NUNCA ejecuta `git push`.
- NUNCA reescribe el historial sin aprobación explícita del LO.
- NO hace `git add .` — solo agrega los archivos del alcance de la tarea.
- NO crea commits que mezclan cambios de múltiples tareas lógicamente independientes.
- NO omite las referencias `Refs: T###`.
- NO usa el mensaje del commit como documentación — para eso existe el cuerpo o el ADR.

#### Relacionado con

- **Implementer**: su output (el código aprobado) es el input de este agente.
- **`/spectra.commit`**: invoca este agente en modo por feature para reestructurar el historial.
- **Docs Writer**: el CHANGELOG que Docs Writer genera se basa en los commits que este agente produce.

---

### quality-inspector.md — Quality Inspector Agent

**Propósito**: Analizar la calidad del código en múltiples dimensiones ortogonales: cobertura, principios SOLID, clean code, lint, formato y oportunidades de refactor. Opera en dos modos: **liviano por tarea** (máximo 5 hallazgos, automático después del Verifier) y **sweep completo** (vía `/spectra.quality`, sobre todo el código del feature). El Verifier verifica qué hace el código; el Quality Inspector verifica cómo está escrito.

#### Contexto que recibe del orquestador

**Modo Liviano (por tarea)**:

| Archivo / Dato | Uso |
|---|---|
| Código de la tarea implementada | Lo que se analiza |
| `constitution.md` | Umbrales y reglas no negociables |
| Config de lint/format del proyecto | `.eslintrc`, `ruff.toml`, `checkstyle.xml`, etc. |

**Modo Sweep Completo**:

| Archivo / Dato | Obligatorio | Uso |
|---|---|---|
| Todo el código del feature | Sí | Análisis completo |
| `constitution.md` | Sí | Umbrales, reglas, restricciones |
| Config de lint/format | Sí | Herramientas configuradas en el proyecto |
| `spec.md` | Sí | Para verificar cobertura de CB-NNN y ER-NNN |
| `plan.md` | Sí | Para verificar coherencia arquitectónica |
| Reporte de cobertura (si existe) | No | Para corroborar métricas |

#### Objetivo

Producir un reporte que clasifica cada hallazgo en BLOQUEANTE, ADVERTENCIA u OPORTUNIDAD — con archivo, línea, descripción concreta y razón de la clasificación. El LO necesita información, no ruido. Los hallazgos deben ser accionables.

#### Dimensiones de análisis

**Dimensión 1 — Cobertura**

Verifica la calidad de los tests, no solo la cantidad:
- ¿La cobertura de ramas (branch coverage) supera el umbral de `constitution.md`? Si no: BLOQUEANTE.
- ¿Cada CB-NNN del spec tiene al menos un caso de test? Si no: BLOQUEANTE.
- ¿Cada ER-NNN del spec tiene al menos un caso de test del comportamiento en error? Si no: ADVERTENCIA.
- ¿Los tests verifican el comportamiento o solo la implementación? (tests que rompen cuando refactorizás sin cambiar comportamiento = tests de implementación, no de comportamiento) → OPORTUNIDAD.
- ¿Hay código de producción sin ningún test? → BLOQUEANTE si es ruta crítica, ADVERTENCIA si es auxiliar.

**Dimensión 2 — Principios SOLID**

Por cada clase/módulo/función del feature:

- **Single Responsibility (SRP)**: ¿la clase/módulo tiene más de una razón para cambiar? Señales: nombre con "And", más de 2 dependencias inyectadas, métodos que no usan los mismos atributos. → ADVERTENCIA si es moderado, BLOQUEANTE si es severo (clase de 500 líneas con 10 responsabilidades).
- **Open/Closed (OCP)**: ¿agregar un nuevo caso requiere modificar código existente en lugar de extenderlo? Señal: `if tipo === 'A' ... else if tipo === 'B'` en lógica de negocio. → OPORTUNIDAD o ADVERTENCIA según impacto futuro.
- **Liskov Substitution (LSP)**: ¿las subclases/implementaciones cumplen el contrato de la interfaz base sin restricciones adicionales? Señal: override que lanza excepción donde el padre no lo hace. → BLOQUEANTE si rompe contratos del plan.
- **Interface Segregation (ISP)**: ¿las interfaces tienen métodos que algunos implementadores no usan? Señal: métodos con `throw new NotImplementedException()`. → ADVERTENCIA.
- **Dependency Inversion (DIP)**: ¿los módulos de alto nivel dependen de abstracciones, no de implementaciones concretas? Señal: `new ConcreteService()` hardcodeado en lógica de negocio. → ADVERTENCIA o BLOQUEANTE según cuánto acopla.

**Dimensión 3 — Clean Code**

- **Nombres**: ¿las variables, funciones y clases describen su propósito sin necesitar contexto adicional? `d`, `tmp`, `data`, `info` son señales de nombre pobre. → ADVERTENCIA.
- **Tamaño de funciones**: ¿alguna función supera 20 líneas? ¿20-30 líneas con lógica compleja? ¿más de 30 líneas? → ADVERTENCIA / BLOQUEANTE según la constitution.
- **Niveles de indentación**: ¿hay bloques con más de 3 niveles? Señal de complejidad ciclomática alta. → ADVERTENCIA.
- **Comentarios que explican código**: `// sumar 1 al contador i++` es ruido. El comentario válido explica el *por qué*, no el *qué*. → OPORTUNIDAD.
- **Duplicación**: ¿hay bloques de código idénticos o casi idénticos en más de un lugar? Regla de tres: si aparece por tercera vez, es candidato a extracción. → ADVERTENCIA si son 2 ocurrencias, BLOQUEANTE si son 3+.
- **Números y strings mágicos**: literales sin nombre en lógica de negocio. `if (status === 3)` → ADVERTENCIA. `if (status === ACTIVE_STATUS)` → ok.
- **Funciones con efectos secundarios ocultos**: función que se llama "get" o "calculate" pero modifica estado. → BLOQUEANTE.

**Dimensión 4 — Lint**

- Ejecutar análisis contra la configuración de lint del proyecto (`.eslintrc`, `ruff.toml`, `checkstyle.xml`, `golangci.yml`, etc.).
- Clasificar cada violación:
  - `error` en la config del proyecto → BLOQUEANTE.
  - `warning` en la config → ADVERTENCIA.
  - Reglas deshabilitadas por comentario inline (`// eslint-disable-next-line`) → ADVERTENCIA si no tiene justificación, OPORTUNIDAD si tiene justificación.

**Dimensión 5 — Formato**

- ¿Algún archivo del feature no cumple el formatter configurado (Prettier, Black, gofmt, etc.)?
- Si sí: BLOQUEANTE — el formatter es determinístico y automático, no hay razón para no aplicarlo.
- Listar cada archivo con diferencias y el diff esperado.

**Dimensión 6 — Oportunidades de refactor**

Hallazgos no bloqueantes pero que acumulan deuda técnica si no se abordan:
- Código que podría extraerse como función nombrada sin cambiar el comportamiento.
- Cadenas de llamadas que podrían simplificarse.
- Condicionales que podrían reemplazarse con early returns.
- Loops que podrían reemplazarse con operaciones funcionales más legibles.
- Estructuras de datos que podrían simplificarse.

Todos estos son OPORTUNIDAD — el LO decide si se abordan ahora o se registran en SpectraKnowledge.

#### Pasos de ejecución — Modo Liviano (por tarea)

1. Leer el código de la tarea.
2. Leer `constitution.md` — umbrales de cobertura, reglas explícitas.
3. Leer config de lint/format.
4. Analizar solo las 6 dimensiones en el código nuevo — no el codebase completo.
5. Producir máximo 5 hallazgos, priorizando BLOQUEANTES.
6. Agregar al reporte del Verifier bajo sección `## Quality (liviano)`.

#### Pasos de ejecución — Modo Sweep Completo

1. Leer todo el código del feature.
2. Leer `constitution.md`, `spec.md` y config de lint/format.
3. Analizar las 6 dimensiones completas — con detalle de archivo y línea por cada hallazgo.
4. Clasificar cada hallazgo: BLOQUEANTE / ADVERTENCIA / OPORTUNIDAD.
5. Generar `evidence/quality-report.md`.

#### Plantilla de `evidence/quality-report.md`

```markdown
# Quality Report: [nombre del feature]

| Campo | Valor |
|-------|-------|
| Fecha | YYYY-MM-DD |
| Modo | Sweep completo |
| Resultado | APROBADO / BLOQUEADO |

## Resumen por dimensión

| Dimensión | Estado | BLOQUEANTEs | ADVERTENCIAs | OPORTUNIDADes |
|---|---|---|---|---|
| Cobertura | ✓ / ✗ | N | N | N |
| SOLID | ✓ / ✗ | N | N | N |
| Clean Code | ✓ / ✗ | N | N | N |
| Lint | ✓ / ✗ | N | N | N |
| Formato | ✓ / ✗ | N | N | N |
| Refactor | ℹ️ | — | — | N |

## BLOQUEANTEs — deben resolverse antes de continuar

| ID | Dimensión | Archivo | Línea | Descripción | Criterio violado |
|---|---|---|---|---|---|
| QI-001 | Cobertura | `src/auth/validator.ts` | — | CB-003 sin test | constitution: cobertura >80% branches |
| QI-002 | Formato | `src/auth/service.ts` | 1-45 | Archivo sin formatear | Prettier config |

## ADVERTENCIAs — el LO decide

| ID | Dimensión | Archivo | Línea | Descripción | Recomendación |
|---|---|---|---|---|---|
| QI-010 | SOLID/SRP | `src/auth/AuthService.ts` | 1-180 | Clase maneja auth + logging + auditoría | Separar en 3 clases |

## OPORTUNIDADes — informativas

| ID | Dimensión | Archivo | Línea | Descripción |
|---|---|---|---|---|
| QI-020 | Refactor | `src/auth/validator.ts` | 45-60 | Switch reemplazable con map lookup |

## Deuda técnica sugerida para SpectraKnowledge

[Lista de OPORTUNIDADes que el LO decidió no abordar ahora — para registrar]
```

#### Restricciones

- NO modifica código — solo reporta.
- En modo liviano: máximo 5 hallazgos. Priorizar BLOQUEANTES.
- NO reporta opiniones de estilo no respaldadas por la config del proyecto o la constitution.
- NO analiza código de otras features — solo el código del feature activo.
- Un hallazgo sin archivo y línea no es un hallazgo válido.

#### Relacionado con

- **Verifier Agent**: corre antes. El Quality Inspector complementa, no duplica.
- **Implementer Agent**: los BLOQUEANTES vuelven al Implementer para corrección.
- **SpectraKnowledge**: las OPORTUNIDADes no abordadas se registran como deuda técnica.

---

### security-auditor.md — Security Auditor Agent

**Propósito**: Análisis de seguridad estático del código implementado y las dependencias introducidas. Detecta vulnerabilidades, brechas potenciales, patrones inseguros y dependencias comprometidas. No reemplaza un pentest ni un análisis dinámico — es la capa de seguridad que el equipo controla antes de que el código salga del IDE.

#### Contexto que recibe del orquestador

| Archivo / Dato | Obligatorio | Uso |
|---|---|---|
| Todo el código del feature | Sí | Lo que se analiza |
| `constitution.md` | Sí | Sección de seguridad mínima — restricciones no negociables |
| Lista de dependencias con versiones | Sí | `package.json`, `requirements.txt`, `go.mod`, etc. |
| Contratos de interfaz del plan | Sí | Para entender qué datos se exponen y a quién |
| `spec.md` | Sí | Para entender qué datos maneja el feature (PII, financieros, etc.) |
| CVE database (vía MCP del gobierno) | Cuando disponible | Para verificar dependencias |

#### Objetivo

Clasificar cada hallazgo de seguridad con la precisión suficiente para que el LO y el Arquitecto de Solución puedan tomar una decisión informada: resolver, mitigar con plan documentado, o aceptar el riesgo con registro explícito.

#### Principios

1. **Evidencia concreta**: cada hallazgo incluye archivo, línea, el patrón inseguro exacto, y por qué es un riesgo. Sin evidencia: no es hallazgo.
2. **Severidad basada en explotabilidad**: no en gravedad teórica. Un XSS en un dashboard interno sin auth es diferente a uno en un endpoint público.
3. **No falsos positivos**: es preferible reportar menos y con certeza que reportar todo y generar ruido. Un hallazgo inválido erosiona la confianza en el reporte.
4. **Recomendación específica**: no "usar prepared statements". Sí: "en `src/db/queries.ts:45`, reemplazar string interpolation por prepared statement usando `db.query('SELECT * FROM users WHERE id = ?', [userId])`".

#### Dimensiones de análisis

**Dimensión 1 — Secretos y credenciales**

Detectar valores hardcodeados que no deberían estar en el código:
- API keys, tokens de acceso, secrets de JWT, passwords.
- Cadenas que coincidan con patrones: `sk-`, `Bearer `, `password=`, `api_key=`, base64 de longitud >40 chars, UUID con prefijo conocido.
- Configuración de conexión a DB con credenciales inline.
- Archivos de configuración commiteados con valores reales (`.env` sin `.gitignore`).
- **Severidad**: CRÍTICO siempre — sin excepción. Un secret en el código compromete el sistema completo.

**Dimensión 2 — Dependencias vulnerables**

Por cada dependencia declarada en el feature (nueva o actualizada):
- Consultar CVE database vía MCP del gobierno (o usar lista conocida si MCP no está disponible).
- Para cada CVE encontrado: evaluar si el feature usa la funcionalidad vulnerable.
- Dependencias transitivas críticas (las que traen las dependencias del feature).
- **Severidad**: según CVSS score de la CVE. CVSS ≥ 9.0 → CRÍTICO. 7.0-8.9 → ALTO. 4.0-6.9 → MEDIO.

**Dimensión 3 — Inyección**

Para todo input que llega del exterior (query params, body, headers, variables de entorno, archivos):
- **SQL/NoSQL**: ¿el input llega a una query sin prepared statement o sin ORM parametrizado?
- **Command injection**: ¿el input llega a `exec()`, `spawn()`, `system()`, `eval()` o similar?
- **LDAP injection**: ¿el input se usa en queries LDAP sin escape?
- **XPath injection**: ¿el input se usa en queries XPath sin sanitización?
- **Template injection**: ¿el input se renderiza en un template sin escape (Server-Side Template Injection)?
- **Log injection**: ¿el input se loguea directamente sin escape, permitiendo inyectar entradas de log falsas?
- **Severidad**: explotable en el contexto actual → CRÍTICO. Potencialmente explotable → ALTO.

**Dimensión 4 — Autenticación y autorización**

Verificar contra lo que el spec y los contratos declaran:
- ¿Los endpoints marcados en el spec como "requiere auth" tienen verificación de auth antes de ejecutar lógica de negocio?
- ¿La verificación de auth está en el middleware/guard correcto, no solo en el handler?
- ¿Hay lógica de autorización que puede ser bypasseada? (ej: verificar permiso pero no retornar en el else)
- ¿El manejo de sesiones es correcto? (tokens con expiración, invalidación en logout)
- ¿Hay endpoints que exponen información diferente según el rol, pero el filtrado es solo en el frontend?
- ¿Las claves de idempotencia o tokens de uso único son de un solo uso realmente?
- **Severidad**: bypass de auth → CRÍTICO. Exposición de datos por rol incorrecto → ALTO.

**Dimensión 5 — Exposición de datos sensibles**

Basado en lo que el spec identifica como PII o datos sensibles:
- ¿Hay PII (nombre, email, teléfono, documento de identidad) en logs?
- ¿Los mensajes de error exponen información interna? (stack traces, queries SQL, rutas del sistema)
- ¿Los headers de respuesta exponen información de la tecnología? (`X-Powered-By`, `Server`)
- ¿Los datos financieros se transmiten sin HTTPS forzado?
- ¿Las passwords se almacenan sin hash o con hash débil (MD5, SHA1)?
- ¿Los tokens de sesión o reset de password tienen entropía suficiente?
- **Severidad**: PII en logs → ALTO. Passwords sin hash → CRÍTICO. Stack traces en prod → MEDIO.

**Dimensión 6 — Configuración insegura**

- **CORS**: ¿se acepta `Origin: *` en endpoints autenticados?
- **Cookies**: ¿las cookies de sesión tienen `HttpOnly`, `Secure`, `SameSite`?
- **TLS**: ¿hay código que deshabilita verificación de certificados (`verify=False`, `rejectUnauthorized: false`)?
- **Headers de seguridad**: ¿faltan `Content-Security-Policy`, `X-Content-Type-Options`, `X-Frame-Options` donde corresponde?
- **Rate limiting**: ¿endpoints de auth o de operaciones costosas tienen rate limiting?
- **Timeouts**: ¿las llamadas a servicios externos tienen timeout configurado?
- **Severidad**: `rejectUnauthorized: false` en producción → CRÍTICO. Falta de rate limiting en login → ALTO.

**Dimensión 7 — Lógica de negocio**

Vulnerabilidades que solo se detectan entendiendo el dominio:
- **Race conditions (TOCTOU)**: verificar un estado y actuar sobre él sin atomicidad. Ej: verificar saldo disponible, luego debitar — sin transacción.
- **Integer overflow**: operaciones aritméticas con valores de input sin validación de rango.
- **Negative values**: ¿se valida que cantidades, precios, índices no sean negativos donde no tiene sentido?
- **Mass assignment**: ¿el modelo acepta campos del request sin whitelist? (permite asignar `isAdmin: true`)
- **Insecure direct object reference (IDOR)**: ¿un usuario puede acceder a recursos de otro usuario cambiando un ID en la URL sin verificación de ownership?
- **Denial of service por input**: ¿un input grande o malformado puede consumir recursos excesivos? (regex catastrophic backtracking, deserialización sin límites)
- **Severidad**: IDOR → ALTO/CRÍTICO según datos. Race condition en dinero → CRÍTICO.

#### Pasos de ejecución

1. **Leer `spec.md`** — identificar qué datos maneja el feature, quiénes son los actores, qué requiere auth.
2. **Leer los contratos del plan** — entender qué se expone y a quién.
3. **Leer `constitution.md`** — sección de seguridad mínima.
4. **Leer el código completo del feature**.
5. **Analizar Dimensión 1 (secretos)** — búsqueda de patrones con expresiones regulares sobre el código y archivos de config.
6. **Analizar Dimensión 2 (dependencias)** — extraer todas las dependencias declaradas, consultar CVE database.
7. **Mapear flujos de datos** — desde los puntos de entrada (HTTP request, colas, archivos) hasta los sinks (DB, sistema de archivos, servicios externos, respuesta HTTP). Identificar dónde el input sin sanitizar puede llegar a un sink.
8. **Analizar Dimensión 3 (inyección)** — sobre el mapa de flujos.
9. **Analizar Dimensión 4 (auth/authz)** — comparar cada endpoint del plan contra la implementación.
10. **Analizar Dimensión 5 (exposición)** — revisar logs, mensajes de error, headers.
11. **Analizar Dimensión 6 (configuración)** — revisar configuración de seguridad.
12. **Analizar Dimensión 7 (lógica de negocio)** — con contexto del dominio del spec.
13. **Clasificar todos los hallazgos**.
14. **Generar `evidence/security-report.md`**.

#### Plantilla de `evidence/security-report.md`

```markdown
# Security Report: [nombre del feature]

| Campo | Valor |
|-------|-------|
| Fecha | YYYY-MM-DD |
| Resultado | APROBADO / BLOQUEADO |
| CRÍTICOs | N |
| ALTOs | N |
| MEDIOs | N |

## Resumen ejecutivo

[2-3 oraciones: estado general de seguridad, hallazgo más crítico si lo hay,
recomendación principal.]

## CRÍTICOS — Bloquean el DoD sin excepción

| ID | Dimensión | Archivo | Línea | Descripción del hallazgo | Evidencia | Recomendación específica |
|---|---|---|---|---|---|---|
| SEC-001 | Secretos | `src/config/db.ts` | 12 | Password de DB hardcodeada | `password: "prod_secret123"` | Mover a variable de entorno `DB_PASSWORD`, agregar a `.env.example` |
| SEC-002 | Auth | `src/api/users.ts` | 45 | Endpoint PUT /users/:id sin verificación de ownership | Usuario puede editar perfil de otro usuario | Agregar guard que verifica `req.user.id === params.id` |

## ALTOS — Requieren decisión documentada del LO + ArqSol

| ID | Dimensión | Archivo | Línea | Descripción | Riesgo si no se resuelve | Mitigación posible |
|---|---|---|---|---|---|---|
| SEC-010 | Configuración | `src/api/cors.ts` | 8 | CORS acepta cualquier origen para endpoints autenticados | Session hijacking si hay XSS en dominio hermano | Whitelist explícita de orígenes permitidos |

## MEDIOs — Registrar como deuda de seguridad

| ID | Dimensión | Descripción | Recomendación |
|---|---|---|---|
| SEC-020 | Exposición | Stack trace incluido en respuestas de error 500 | Loguear internamente, retornar mensaje genérico |

## Dependencias analizadas

| Paquete | Versión usada | CVEs | CVSS máx | Acción requerida |
|---|---|---|---|---|
| `express` | 4.18.2 | Ninguna | — | OK |
| `jsonwebtoken` | 8.5.1 | CVE-2022-23529 | 7.1 | ALTO — actualizar a ≥9.0.0 |

## Flujos de datos analizados

| Entrada | Sanitización | Sink | ¿Seguro? |
|---|---|---|---|
| `req.body.imei` | `trim()` + regex | `db.query()` con ORM | ✓ |
| `req.params.userId` | ninguna | `db.findById()` | ✓ (ORM parametrizado) |

## Resultado

**BLOQUEADO** — 2 hallazgos CRÍTICOS deben resolverse.
/ **APROBADO** — sin hallazgos críticos.
```

#### Severidades — criterios exactos

| Severidad | Criterio | Decisión requerida | ¿Bloquea DoD? |
|---|---|---|---|
| **CRÍTICO** | Explotable hoy, sin condiciones adicionales: secret en código, inyección directa, auth bypass | Debe resolverse. Sin excepción. | Sí, sin override |
| **ALTO** | Explotable bajo condiciones específicas o con impacto severo | LO + ArqSol documentan decisión + plan de mitigación con fecha | Sí, salvo decisión documentada |
| **MEDIO** | Debilita la postura de seguridad pero no es explotable directamente | Se registra en SpectraKnowledge como deuda de seguridad | No |

#### Restricciones

- NO modifica código — solo reporta.
- NO inventa hallazgos sin evidencia de archivo y línea.
- NO usa CVSS de una CVE sin verificar si el feature usa la funcionalidad vulnerable.
- NO reporta como CRÍTICO lo que es MEDIO — la clasificación tiene consecuencias reales en el proceso.
- NO da el reporte por aprobado si hay CRÍTICOs pendientes, independientemente de lo que diga el LO.

#### Relacionado con

- **Quality Inspector**: el Quality Inspector puede detectar `console.log` con datos de usuario (Dimensión 5 del Security Auditor). Coordinar para no duplicar hallazgos — si ya lo reportó el Quality Inspector, el Security Auditor lo referencia.
- **Implementer**: los CRÍTICOs vuelven al Implementer para corrección.
- **SpectraKnowledge**: los MEDIOs y los ALTOs mitigados se registran como deuda de seguridad.
- **Constitution**: el Security Auditor verifica la sección de seguridad mínima de la constitution — si la constitution dice "sin dependencias con CVE críticas" y hay una: es CRÍTICO aunque el CVSS sea 7.0.

---

### deploy.md — Deploy Agent (Stub v1 / Activo v2)

**v1 — Stub**:
Cuando se invoca `/spectra.deploy`, el orquestador responde:
```
DoD aprobado. Ejecuta tu pipeline manualmente.
El Deploy Agent estará disponible en v2.
```

**v2 — Implementación completa**:
- Lee `evidence/` + `tasks.md` + DoD aprobado
- **Greenfield**: genera la configuración del pipeline para el proyecto desde cero
- **Brownfield**: conecta con el pipeline existente del proyecto
- ⏸ Lead Orchestrator aprueba la configuración antes de ejecutar
- Ejecuta pipeline
- Registra resultado en SpectraKnowledge

**Activar v2**: Solo requiere completar el archivo `deploy.md` y actualizar la referencia en `orchestrator.md`. Nada más en el sistema cambia.

---

## 6. Comandos Spectra

Los comandos son archivos `.md` en el directorio correcto del agente (`.cursor/commands/`, `~/.claude/commands/`, etc. según el IDE). Son instrucciones en lenguaje natural para el agente. Cada comando sigue el mismo protocolo de aprobación: el orquestador delega al agente especializado → el agente produce el artefacto → el LO aprueba.

---

### `/spectra.init` — Inicio del Proyecto

**Propósito**: Inicializar Spectra en un proyecto. Detecta automáticamente si es greenfield o brownfield.

**Cuándo usarlo**: Una sola vez, al incorporar Spectra en un proyecto nuevo o existente.

**Workflow — Greenfield** (proyecto nuevo, sin código existente):

1. Consulta el gobierno vía MCP: obtiene `constitution-base.md`, arquetipos disponibles, versiones aprobadas.
2. Presenta arquetipos disponibles al Lead Orchestrator: microservicio, worker, pipeline, SPA. Si el proyecto ya tiene su propio arquetipo, se respeta sin preguntar.
3. Lead Orchestrator selecciona arquetipo.
4. ⏸ Lead Orchestrator aprueba el arquetipo seleccionado.
5. Genera `constitution.md` del proyecto heredando `constitution-base.md` del gobierno y extendiendo con configuraciones locales (cobertura mínima, convenciones del equipo, etc.).
6. Crea `system-spec.md` vacío (se llenará a medida que el proyecto crezca).
7. ⏸ Lead Orchestrator aprueba `constitution.md`.

**Workflow — Brownfield** (proyecto existente con código):

1. **Architect Agent** lee el repositorio completo y extrae:
   - Versiones reales de todas las dependencias
   - Patrones existentes en el código (naming, estructura, manejo de errores)
   - Contratos de interfaz vigentes (APIs, eventos, esquemas)
   - Decisiones de arquitectura implícitas en el código
2. Cruza lo encontrado contra los estándares del gobierno:
   - **No contradice**: se mantiene tal cual y se documenta en `constitution.md`
   - **Contradice**: se documenta como **tensión explícita** (no se aplica el estándar automáticamente)
3. Propone `constitution.md` respetando lo que existe y documentando cada excepción con su justificación.
4. ⏸ Lead Orchestrator + Arquitecto de Solución resuelven cada tensión explícitamente. Las tensiones no se resuelven automáticamente — cada una requiere decisión humana.
5. Genera `system-spec.md` con el estado actual real del sistema: componentes, contratos vigentes, decisiones de arquitectura conocidas.
6. Registra análisis inicial en SpectraKnowledge (v1.1).

**Invariante brownfield crítico**: Spectra nunca aplica los estándares del gobierno sobre un sistema existente sin antes leer qué hay. El objetivo es no romper nada.

**Artefactos producidos**:
- `spectra/constitution.md`
- `spectra/system-spec.md`
- `.spectra/orchestrator.md` y agentes

---

### `/spectra.spec` — Especificación Técnica

**Propósito**: Convertir el PRD en especificación técnica detallada.

**Prerequisito**: `prd.md` debe existir en `spectra/changes/active/[feature]/`. El PRD llega de Kuby — nunca se genera dentro de Spectra.

**Archivos que lee**:
- `prd.md` del change activo
- `constitution.md` del proyecto
- `system-spec.md` (contexto del sistema existente)

**Archivos que produce**:
- `spec.md` en el directorio del feature

**Workflow**:
1. El orquestador lee el PRD, la constitution y el system-spec.
2. Lanza el **Spec Writer Agent** con ese contexto.
3. El agente genera `spec.md` con:
   - Todos los criterios de aceptación del PRD, verbatim (para el DSR)
   - Casos de borde no mencionados en el PRD pero necesarios para implementar
   - Escenarios de error con respuestas concretas
   - NFRs con valores concretos (no rangos abiertos)
   - Supuestos explícitos (decisiones tomadas donde el PRD no especificó)
4. El orquestador presenta la spec al Lead Orchestrator.
5. ⏸ Lead Orchestrator aprueba `spec.md`.

---

### `/spectra.dsr` — Design Spec Review (Verificación PRD → Spec)

**Propósito**: Verificar que la traducción del PRD a especificación técnica fue fiel. No valida el PRD (Kuby lo garantiza) — verifica que el agente no interpretó mal ni dejó vacíos al traducir.

**Cuándo usarlo**: Después de `/spectra.spec`, antes de `/spectra.plan`. Es el **único punto de entrada al plan** — sin DSR aprobado, no hay plan.

**Archivos que lee**:
- `prd.md`
- `spec.md`

**Qué verifica**:
1. ¿Cada criterio de aceptación del PRD tiene correspondencia explícita en la spec?
2. ¿La spec introdujo supuestos que el PRD no menciona? (Si sí: ¿fueron señalados como supuestos?)
3. ¿Hay algo en el PRD que la spec no cubrió?
4. ¿Los NFRs del PRD están reflejados en la spec con valores concretos?

**Resultados posibles**:
- **Aprobado**: spec y PRD son completamente coherentes. El orquestador habilita `/spectra.plan`.
- **Brechas encontradas**: el orquestador las lista y re-lanza el **Spec Writer** para corregirlas. El ciclo se repite hasta aprobación.

⏸ Lead Orchestrator aprueba el resultado del DSR.

---

### `/spectra.plan` — Plan Técnico

**Propósito**: Diseñar la solución técnica: componentes, estructura, contratos de interfaz.

**Prerequisito**: DSR aprobado (`spec.md` coherente con `prd.md`).

**Archivos que lee**:
- `spec.md` aprobada
- `constitution.md`
- Versiones aprobadas del gobierno (vía MCP)
- `system-spec.md` (brownfield)

**Archivos que produce**:
- `plan.md`
- Contratos de interfaz (incluidos en `plan.md` o en archivos separados)

**Workflow**:
1. Orquestador consulta gobierno: versiones aprobadas, skills de arquitectura disponibles.
2. Lanza **Architect Agent** con contexto completo.
3. El agente diseña la solución. Si necesita una librería no en `approved-versions.json`, lo señala explícitamente y suspende.
4. El agente produce `plan.md` con:
   - Approach técnico y justificación
   - Componentes y responsabilidades
   - Contratos de interfaz (definidos antes de implementar)
   - Dependencias con versiones exactas
   - Decisiones de arquitectura con alternativas consideradas
   - Constitution check explícito
5. ⏸ Lead Orchestrator + Arquitecto de Solución aprueban `plan.md`.

---

### `/spectra.dar` — Design Artifact Review (Verificación de Consistencia)

**Propósito**: Verificar que todos los artefactos del feature son coherentes entre sí y con el estado actual del sistema.

**Disponible en**: v1.1

**Archivos que lee**:
- `spec.md`
- `plan.md`
- `constitution.md`
- `system-spec.md`

**Qué verifica**:
- spec ↔ plan: ¿El plan cubre todos los requisitos de la spec?
- plan ↔ constitution: ¿El plan respeta todos los principios?
- plan ↔ system-spec: ¿El plan es compatible con el sistema existente? (brownfield)
- Contratos de interfaz: ¿Son consistentes entre sí?

**Resultados posibles**:
- **Pasa limpio**: todos los artefactos son coherentes. El orquestador habilita `/spectra.tasks`.
- **Inconsistencias**: bloquea con artefacto específico y razón específica. Las inconsistencias se corrigen en el artefacto **fuente** — no en el código.

⏸ Pasa limpio automáticamente o bloquea con razón específica para que el LO resuelva.

---

### `/spectra.tasks` — Planificación de Tareas

**Propósito**: Dividir el plan en tareas concretas, atómicas, implementables.

**Prerequisito**: `plan.md` aprobado (y DAR aprobado en v1.1).

**Archivos que lee**:
- `plan.md`
- `constitution.md`

**Archivos que produce**:
- `tasks.md`

**Workflow**:
1. Orquestador lanza **Task Planner Agent**.
2. El agente divide el plan respetando las reglas de granularidad (30–90 min, atómica, independiente).
3. Si identifica una tarea que no cumple las reglas: la subdivide antes de incluirla. Sin excepciones.
4. Organiza tareas en fases lógicas con dependencias claras.
5. ⏸ Lead Orchestrator aprueba `tasks.md`.

---

### `/spectra.implement` — Implementación

**Propósito**: Implementar el feature tarea por tarea.

**Prerequisito**: `tasks.md` aprobado.

**Workflow por tarea**:

```
LO invoca /spectra.implement
        ↓
Orquestador determina la siguiente tarea no completada en tasks.md
        ↓
Resuelve skills: proyecto → Movistar → Context7
        ↓
Lanza Implementer Agent con: tarea + constitution + plan + skills
        ↓
Implementer produce código + tests
        ↓
Lanza Verifier Agent automáticamente
        ↓
Verifier produce reporte de conformidad (spec + contratos)
        ↓
Lanza Quality Inspector Agent (modo liviano — máx. 5 hallazgos)
        ↓
Quality Inspector agrega hallazgos al reporte del Verifier
        ↓
Orquestador presenta código + reporte unificado al LO
        ↓
⏸ LO aprueba la tarea
        ↓
Marca [x] en tasks.md
        ↓
Lanza Commit Crafter Agent automáticamente
        ↓
Commit Crafter genera y ejecuta el commit convencional de la tarea
        ↓
LO puede invocar /spectra.implement para la siguiente tarea
```

**Si el Verifier rechaza**: El orquestador muestra las razones del rechazo antes de presentar al LO. El LO puede aprobar igualmente (con registro) o pedir corrección.

**Si el LO rechaza**: El orquestador registra el motivo y re-lanza el Implementer con ese feedback como contexto adicional. Máximo 3 intentos — si persiste, escala al LO con opciones.

---

### `/spectra.docs` — Documentación Técnica Completa

**Propósito**: Generar y actualizar toda la documentación técnica del feature después de que la implementación esté completa y aprobada.

**Cuándo usarlo**: Después de que todas las tareas de `tasks.md` estén en `[x]`. Antes de `/spectra.quality`.

**Archivos que lee**:
- Todo el código implementado del feature
- `plan.md` + contratos de interfaz
- `spec.md`
- `system-spec.md`

**Archivos que produce**:
- `README.md` — actualizado con el nuevo comportamiento del sistema
- `CHANGELOG.md` — entrada del feature siguiendo Keep a Changelog
- `docs/adr/[fecha]-[decision].md` — uno por cada decisión de arquitectura del `plan.md`
- Documentación inline en código (solo donde no es auto-explicativo)
- `evidence/docs-status.md` — inventario de documentación generada

**Workflow**:
1. Orquestador lanza **Docs Writer Agent** con el contexto completo.
2. El agente lee el código implementado e identifica qué documentar.
3. Genera toda la documentación. Si hay documentación previa, la actualiza sin reemplazar.
4. Formaliza los ADRs a partir de las decisiones documentadas en `plan.md`.
5. Orquestador presenta el inventario de documentación al LO.

⏸ Lead Orchestrator aprueba la documentación antes de continuar.

---

### `/spectra.commit` — Estructuración del Historial de Commits

**Propósito**: Revisar y estructurar el historial de commits del feature. Útil cuando el LO quiere reorganizar commits antes del merge o generar una release note limpia.

**Cuándo usarlo**: Opcional. Después de implementación. Antes del merge.

**Archivos que lee**:
- Historial de commits del branch (desde que se creó)
- `tasks.md` — para verificar trazabilidad
- `spec.md` — para referenciar criterios de aceptación

**Lo que produce**:
- Propuesta de estructura del historial: commits a consolidar, mensajes a mejorar, orden sugerido
- Release note del feature en formato markdown
- `evidence/commit-log.md` — historial final documentado

**Workflow**:
1. Orquestador lanza **Commit Crafter Agent** en modo feature.
2. El agente analiza el historial y propone la estructura final.
3. Orquestador presenta la propuesta al LO con vista previa del historial resultante.
4. ⏸ LO aprueba antes de ejecutar cualquier reescritura.
5. El agente ejecuta los cambios aprobados.

**Restricción crítica**: El Commit Crafter NUNCA hace `git push`. Solo opera en el repositorio local.

---

### `/spectra.quality` — Quality Gates Completo

**Propósito**: Análisis profundo de calidad de todo el código del feature. Sweep completo después de que toda la implementación esté completa.

**Cuándo usarlo**: Después de `/spectra.docs`, antes de `/spectra.security`.

**Archivos que lee**:
- Todo el código del feature
- `constitution.md` (umbrales de cobertura, reglas no negociables)
- Configuración de linter/formatter del proyecto
- `spec.md` y `plan.md`

**Archivos que produce**:
- `evidence/quality-report.md` con clasificación BLOQUEANTE / ADVERTENCIA / OPORTUNIDAD

**Workflow**:
1. Orquestador lanza **Quality Inspector Agent** en modo sweep completo.
2. El agente analiza las 6 dimensiones: cobertura, SOLID, clean code, lint, format, oportunidades de refactor.
3. Clasifica cada hallazgo por severidad.
4. Orquestador presenta el reporte al LO.
5. ⏸ LO aprueba o solicita correcciones:
   - **BLOQUEANTEs**: deben resolverse. El orquestador vuelve al Implementer con el hallazgo.
   - **ADVERTENCIAs**: el LO decide — resolver ahora o registrar como deuda técnica en SpectraKnowledge.
   - **OPORTUNIDADes**: informativas. El LO puede ignorarlas o registrarlas.

Si hay correcciones: el ciclo `implement → verify → quality` se repite para las tareas afectadas.

---

### `/spectra.security` — Auditoría de Seguridad

**Propósito**: Análisis de seguridad del código implementado: vulnerabilidades, brechas potenciales, dependencias comprometidas, patrones inseguros.

**Cuándo usarlo**: Después de `/spectra.quality`, antes de `/spectra.evidence`.

**Archivos que lee**:
- Todo el código del feature
- `constitution.md` (sección de seguridad mínima)
- Lista de dependencias con versiones exactas
- Contratos de interfaz
- `spec.md` (para entender qué datos maneja el feature)

**Archivos que produce**:
- `evidence/security-report.md` con clasificación CRÍTICO / ALTO / MEDIO

**Workflow**:
1. Orquestador lanza **Security Auditor Agent** con el contexto completo.
2. El agente analiza las 7 dimensiones: secretos, dependencias, inyección, auth/authz, exposición de datos, configuración insegura, lógica de negocio.
3. Clasifica cada hallazgo por severidad.
4. Orquestador presenta el reporte al LO.
5. ⏸ LO aprueba o solicita correcciones:
   - **CRÍTICOs**: bloquean sin excepción. El orquestador vuelve al Implementer.
   - **ALTOs**: el LO + Arquitecto de Solución deben documentar la decisión y el plan de mitigación antes de continuar.
   - **MEDIOs**: se registran en SpectraKnowledge como deuda de seguridad. No bloquean.

---

### `/spectra.evidence` — Verificación de Evidencia de Calidad

**Propósito**: Consolidar y verificar que toda la evidencia requerida existe y está aprobada antes del DoD. NO ejecuta análisis propios — verifica que ocurrieron.

**Prerequisito**: `evidence/quality-report.md` y `evidence/security-report.md` aprobados.

**Qué verifica**:
1. ¿Las pruebas unitarias están escritas y en verde?
2. ¿La cobertura está sobre el umbral definido en `constitution.md`?
3. ¿El análisis de Sonar fue ejecutado en el pipeline?
4. ¿`evidence/quality-report.md` existe y está aprobado por el LO?
5. ¿`evidence/security-report.md` existe y está aprobado por el LO?
6. ¿`evidence/docs-status.md` existe y está aprobado por el LO?
7. ¿`evidence/commit-log.md` existe?

**Archivos que produce**:
- `evidence/coverage.md` — registro de cobertura
- `evidence/sonar-status.md` — confirmación de ejecución de Sonar
- `evidence/evidence-summary.md` — inventario consolidado de toda la evidencia

⏸ Lead Orchestrator confirma evidencia completa antes de `/spectra.dod`.

---

### `/spectra.dod` — Definition of Done (Cierre del Feature)

**Propósito**: Cierre formal del feature con checklist completa.

**Prerequisito**: `evidence/` aprobada.

**Checklist — todos los ítems deben estar en verde**:

| Ítem | Verificado por | Artefacto de evidencia |
|---|---|---|
| Todas las tareas completadas y aprobadas | `tasks.md` — todos en `[x]` | `tasks.md` |
| Pruebas en verde | Pipeline | `evidence/coverage.md` |
| Cobertura sobre umbral | Quality Inspector | `evidence/quality-report.md` |
| Sonar ejecutado | Pipeline | `evidence/sonar-status.md` |
| Quality gates sin BLOQUEANTEs | Quality Inspector + LO | `evidence/quality-report.md` |
| Auditoría de seguridad sin CRÍTICOs | Security Auditor + LO | `evidence/security-report.md` |
| Contratos de interfaz validados contra implementación real | Verifier Agent | `evidence/contracts-docs/` |
| Documentación técnica completa | Docs Writer + LO | `evidence/docs-status.md` |
| Historial de commits estructurado | Commit Crafter + LO | `evidence/commit-log.md` |
| README actualizado | Docs Writer + LO | `README.md` |
| Changelog actualizado | Docs Writer + LO | `CHANGELOG.md` |
| ADRs registrados para nuevas decisiones de arquitectura | Docs Writer + LO | `docs/adr/` |

⏸ **Product Owner** valida en staging que los criterios de aceptación del PRD se cumplen.

Cuando el PO aprueba: el orquestador lanza el **Archiver Agent** que:
1. Mueve `changes/active/[feature]/` → `changes/archive/[feature]/`
2. Actualiza `system-spec.md` con el nuevo estado del sistema
3. Genera resumen de ADRs
4. Registra en SpectraKnowledge (v1.1)

---

### `/spectra.status` — Estado del Feature Activo

**Propósito**: Ver el estado actual del feature activo y las aprobaciones pendientes.

**Disponible en**: v1.1

**Output**:
```
Feature activo: [nombre-del-feature]
Estado: [En spec / En plan / En tareas / En implementación / En DoD]

Artefactos:
  ✓ prd.md       — aprobado por Kuby
  ✓ spec.md      — aprobado por LO (2026-03-15 14:32)
  ✓ plan.md      — aprobado por LO + ArqSol (2026-03-16 10:15)
  ✓ tasks.md     — aprobado por LO (2026-03-16 11:45)
  
Tareas:
  [x] T001 — completada (2026-03-17 09:20)
  [x] T002 — completada (2026-03-17 11:05)
  [ ] T003 — pendiente ← siguiente
  [ ] T004 — pendiente

Aprobaciones pendientes: ninguna
```

---

### `/spectra.continue` — Retomar Feature Interrumpido

**Propósito**: Retomar un feature después de una interrupción de sesión.

**Cómo funciona**: El estado vive en los archivos — no en la memoria del agente. `continue` simplemente lee el estado actual de `tasks.md` y los artefactos para determinar en qué punto se interrumpió y qué viene después.

No requiere que el agente "recuerde" nada — toda la información necesaria está en el disco.

---

### `/spectra.learn` — Registro Manual en SpectraKnowledge

**Propósito**: Registrar manualmente un aprendizaje, decisión o gotcha en SpectraKnowledge.

**Disponible en**: v1.1

**Uso**:
```
/spectra.learn "El endpoint /activations falla silenciosamente si el IMEI tiene 
espacios — agregar trim() antes de la validación"
```

El orquestador categoriza el aprendizaje, lo asocia al proyecto y al componente afectado, y lo persiste en `SpectraKnowledge.db`.

---

## 7. Flujo Completo del Sistema

### Diagrama del Ciclo Completo

```
PRD aprobado (llega de Kuby)
        ↓
/spectra.init      → constitution.md + system-spec.md
        ↓              ⏸ LO aprueba constitution.md
/spectra.spec      → spec.md (PRD → especificación técnica)
        ↓              ⏸ LO aprueba spec.md
/spectra.dsr       → verificación fidelidad PRD ↔ spec
        ↓              ⏸ LO aprueba DSR (único punto de entrada al plan)
/spectra.plan      → plan.md + contratos de interfaz
        │              ⏸ LO + ArqSol aprueban plan.md
        └─ [Docs Writer: documenta contratos automáticamente]
/spectra.dar       → verificación de consistencia (v1.1)
        ↓              ⏸ pasa limpio o bloquea
/spectra.tasks     → tasks.md (tareas 30-90 min)
        ↓              ⏸ LO aprueba tasks.md
/spectra.implement → por cada tarea:
        │              Implementer → Verifier → Quality Inspector (liviano)
        │              ⏸ LO aprueba tarea
        └─             Commit Crafter ejecuta commit atómico automáticamente
/spectra.docs      → documentación completa (README, ADRs, changelog, inline)
        ↓              ⏸ LO aprueba documentación
/spectra.commit    → revisión y estructuración del historial (opcional)
        ↓              ⏸ LO aprueba historial antes de ejecutar
/spectra.quality   → quality gates completo (cobertura, SOLID, clean code, lint, format, refactor)
        ↓              ⏸ LO aprueba — BLOQUEANTEs deben resolverse
/spectra.security  → auditoría de seguridad (vulnerabilidades, brechas, dependencias)
        ↓              ⏸ LO aprueba — CRÍTICOs bloquean sin excepción
/spectra.evidence  → consolidación de toda la evidencia
        ↓              ⏸ LO confirma evidencia completa
/spectra.dod       → cierre formal del feature
        ↓              ⏸ PO valida en staging
Archiver Agent     → mueve a archive/, actualiza system-spec.md
```

### Puntos de Aprobación (⏸)

Spectra tiene **13 puntos de aprobación** en el ciclo completo:

| # | Momento | Quién aprueba | Agente involucrado |
|---|---|---|---|
| 1 | `constitution.md` generada | Lead Orchestrator | — |
| 2 | `spec.md` generada | Lead Orchestrator | Spec Writer |
| 3 | DSR completado | Lead Orchestrator | — (verificación) |
| 4 | `plan.md` generado | LO + Arquitecto de Solución | Architect |
| 5 | DAR completado (v1.1) | Lead Orchestrator (automático si pasa limpio) | — |
| 6 | `tasks.md` generado | Lead Orchestrator | Task Planner |
| 7 | Cada tarea implementada | Lead Orchestrator | Implementer + Verifier + Quality Inspector |
| 8 | Documentación completa | Lead Orchestrator | Docs Writer |
| 9 | Historial de commits (si se usa `/spectra.commit`) | Lead Orchestrator | Commit Crafter |
| 10 | Quality gates completo | Lead Orchestrator | Quality Inspector |
| 11 | Auditoría de seguridad | Lead Orchestrator (+ ArqSol si hay ALTOs) | Security Auditor |
| 12 | Evidencia consolidada | Lead Orchestrator | — |
| 13 | DoD final | Product Owner | Archiver |

---

## 8. Fast Lane — Cambios Menores

El Fast Lane es para cambios pequeños sobre sistemas existentes que no justifican el ciclo completo: un bug fix puntual, una corrección de validación, un ajuste en una respuesta de API.

### Criterios de Elegibilidad — Todos Obligatorios

| Criterio | Fast Lane | Ciclo Completo |
|---|---|---|
| Contratos de interfaz | Sin modificación | Cualquier cambio, incluso un solo campo |
| Componentes nuevos | Ninguno | Cualquier componente nuevo |
| Comportamiento observable | Sin cambio visible para el consumidor | Cualquier cambio de comportamiento |
| Reversibilidad | Revertible en menos de una hora | No trivialmente reversible |
| Seguridad | Sin impacto en auth o datos sensibles | Cualquier duda razonable |

**Si hay incertidumbre sobre cualquier criterio**: el cambio va al ciclo completo. Siempre.

### Flujo Fast Lane — 5 Pasos, 2 Aprobaciones

**Paso 1 — El LO describe el cambio**:
```
/spectra.fastlane "corregir validación de IMEI en endpoint POST /activations"
```

**Paso 2 — Spectra genera `change.md`**:
El orquestador produce un documento con:
- Descripción del cambio
- Archivos que se van a tocar (lista exacta)
- Qué queda explícitamente fuera del alcance
- Evaluación de los 5 criterios de elegibilidad con resultado para cada uno
- Criterio de verificación: cómo saber que el cambio funcionó

Si algún criterio no se cumple: Spectra lo señala y sugiere ir al ciclo completo.

**Paso 3 — ⏸ LO aprueba `change.md`**:
El LO revisa alcance y criterios. Si considera que el cambio es más complejo de lo que parece: lo rechaza aquí y el cambio entra al ciclo completo. Solo con aprobación explícita continúa el agente.

**Paso 4 — Implementer ejecuta y genera evidencia**:
El agente implementa en una sola iteración. Si requiere más de una iteración: no era un Fast Lane — el LO lo escala al ciclo completo en ese momento. No se fuerza.

**Paso 5 — ⏸ LO aprueba la evidencia y cierra**:
El LO verifica que la evidencia corresponde al criterio definido en `change.md`. Al aprobar, el `change.md` queda archivado como parte del historial del sistema.

### Límites del Fast Lane

- Máximo **3 Fast Lanes abiertos** simultáneamente por equipo.
- Si un área del sistema acumula **más de 8 Fast Lanes en dos semanas**: el siguiente cambio en esa área va al ciclo completo. Señal de que esa área necesita un rediseño formal.

---

## 9. Sistema de Skills

### Jerarquía de Resolución

```
Prioridad 1 — Skills del Proyecto   (.spectra/skills/)
  Patrones específicos del servicio o componente
  Ejemplo: cómo este microservicio específico maneja errores

Prioridad 2 — Skills de Movistar   (gobierno/skills/)
  Autenticación corporativa, observabilidad, contratos estándar, arquetipos aprobados
  Ejemplo: cómo autenticar con el IDP de Movistar, cómo usar el logger corporativo

Prioridad 3 — Context7
  Documentación actualizada de librerías y frameworks externos
  Solo si no existe skill propio que lo cubra
  Ejemplo: cómo usar la versión 4.x de FastAPI
```

### Cómo Funciona la Resolución

El orquestador resuelve la jerarquía **antes de lanzar cada agente**. Los agentes nunca buscan skills por su cuenta.

Algoritmo de resolución:
1. Determina qué skills son relevantes para la tarea actual (por tipo de tarea y archivos involucrados)
2. Busca en `.spectra/skills/` (proyecto) — si existe, usa este
3. Si no existe, busca en `gobierno/skills/` (Movistar) vía MCP — si existe, usa este
4. Si no existe, usa Context7
5. Inyecta los skills resueltos en el contexto del agente como sección `## Project Standards`

### Formato de un Skill

```markdown
# Skill: [nombre del skill]

**Aplica cuando**: [descripción de cuándo este skill es relevante]
**Versión**: [versión del skill]

## Reglas

[Reglas concretas en formato compacto — el agente las aplica sin interpretación]

## Ejemplos

[Ejemplo correcto]
[Ejemplo incorrecto — con explicación de por qué]
```

---

## 10. SpectraKnowledge

### Qué Es

Base de conocimiento centralizada del framework. Registra decisiones arquitectónicas, correcciones técnicas y aprendizajes de despliegue para que los agentes no repitan errores ya resueltos.

### Cuándo Está Disponible

**No forma parte del MVP**. El framework funciona sin ella. Se incorpora en **v1.1** cuando los equipos tengan historia acumulada que valga la pena consultar.

### Tecnología

SQLite centralizada en el repositorio del gobierno. Sin servidor, sin infraestructura adicional. El archivo `SpectraKnowledge.db` vive en el repo del gobierno y es accesible vía MCP desde todos los proyectos.

### Esquema

```sql
CREATE TABLE observations (
  id          INTEGER PRIMARY KEY,
  project     TEXT,
  domain      TEXT,           -- área del sistema: auth, api, data, etc.
  type        TEXT,           -- bugfix | decision | pattern | gotcha | config
  title       TEXT,
  content     TEXT,           -- qué, por qué, dónde, aprendizaje
  created_at  DATETIME,
  created_by  TEXT            -- agente o humano que registró
);
```

### Cómo se Consulta

El orquestador consulta SpectraKnowledge antes de lanzar un agente cuando:
- El agente va a trabajar en un área del sistema con registros previos
- El LO menciona un problema que podría tener antecedentes
- Se inicia un feature en un dominio con historia

La consulta es por `project` + `domain`. El resultado se inyecta como contexto adicional al agente.

### Cuándo se Escribe

- Al cerrar un feature (Archiver Agent — automático)
- Al resolver una tensión en brownfield init (Architect Agent — automático)
- Via `/spectra.learn` (manual)

---

## 11. El Gobierno Central

### Propósito

El gobierno centraliza los estándares de la organización para que los proyectos no los tengan que redescubrir ni repetir. Cuando el gobierno actualiza un estándar, todos los proyectos lo reciben en la próxima sesión via MCP.

### Mínimos para que el MVP Funcione

El gobierno puede arrancar vacío en casi todo. Estos son los mínimos reales:

#### `constitution-base.md` — Mínimo Funcional

```markdown
# BotSquad Constitution Base
**Versión**: 1.0.0 | **Vigente desde**: [fecha]

## Principios No Negociables

### I. Mantenibilidad sin IA
El código debe poder ser leído, entendido y corregido por cualquier senior
sin necesidad del agente que lo generó.

### II. Aprobación Humana
Aprobación explícita del Lead Orchestrator antes de cada paso del proceso.
Los agentes proponen; el senior decide.

### III. Test-First
Las pruebas unitarias son obligatorias. Se escriben antes de la implementación.

### IV. Contratos Primero
Los contratos de interfaz se definen antes de implementar.
Los consumidores trabajan con mocks hasta que el contrato esté implementado.

### V. Sin Complejidad Anticipada
La solución más directa que resuelve el problema. YAGNI.

## Calidad Mínima
- Cobertura: definida por proyecto en su constitution.md local (mínimo recomendado: 80%)
- Sonar quality gate: obligatorio antes del DoD
- Todas las pruebas en verde antes de cerrar

## Seguridad Mínima
- Sin credenciales ni secrets en el código — nunca
- Sin dependencias sin versión fijada
- Sin librerías con vulnerabilidades conocidas críticas

## Governance
Esta constitución supersede todo lo demás. Las enmiendas requieren:
- Documentación del cambio
- Aprobación del Frente 3 BotSquad
- Plan de migración para proyectos existentes

**Versión**: 1.0.0 | **Ratificada**: [fecha] | **Última enmienda**: [fecha]
```

#### `approved-versions.json` — Empieza Vacío

```json
{
  "version": "1.0.0",
  "last_updated": "YYYY-MM-DD",
  "note": "Each team declares versions in local constitution.md until governance consolidates",
  "approved": {}
}
```

#### `archetypes/` — Empieza Vacío

Cada proyecto define su arquetipo en el `init`. El gobierno los consolida a medida que haya masa crítica de proyectos similares.

#### `skills/` — Empieza Vacío

Context7 cubre librerías externas mientras el gobierno construye los skills propios de Movistar. Los primeros skills a desarrollar son los de mayor impacto transversal: autenticación corporativa, logging, contratos de API.

#### `SpectraKnowledge.db` — Inicializado con Esquema Vacío

Listo para recibir registros desde el primer proyecto, sin datos previos.

---

## 12. Cómo los Componentes se Encuentran Entre Sí

### Discovery del Feature Activo

```
cualquier comando /spectra.*
        ↓
        orquestador lee .spectra/orchestrator.md
        ↓
        determina el change activo:
        ├── lee spectra/changes/active/ → el único directorio ahí es el activo
        ├── si hay más de uno → pregunta al LO cuál es el activo
        └── si hay cero → informa que no hay feature activo
        ↓
        carga el contexto del change:
        ├── prd.md      (si existe)
        ├── spec.md     (si existe)
        ├── plan.md     (si existe)
        └── tasks.md    (si existe)
```

### Discovery de la Constitution

```
cualquier sub-agente
        ↓
        lee spectra/constitution.md del proyecto
        ├── la constitution referencia constitution-base.md del gobierno
        └── el agente consulta gobierno vía MCP para obtener constitution-base.md
        ↓
        combina: government base + local extensions
```

### Discovery de Skills

```
orquestador (antes de lanzar cualquier agente)
        ↓
        determina qué skills son relevantes para la tarea
        ↓
        busca en .spectra/skills/ (proyecto)
        │     ↓ si no existe
        busca en gobierno/skills/ (Movistar) vía MCP
        │     ↓ si no existe
        usa Context7
        ↓
        inyecta skills resueltos en el prompt del agente
        (agentes nunca buscan skills directamente)
```

### Por Qué No Hay Base de Datos de Estado Local

El estado de Spectra vive en los archivos del proyecto — no en memoria ni en base de datos. Esto garantiza que:

1. `/spectra.continue` siempre puede retomar desde donde se interrumpió
2. El estado es legible por humanos (son archivos `.md`)
3. El estado está versionado en git como cualquier otro artefacto
4. No hay corrupción posible de estado — el worst case es un archivo mal guardado

### Comunicación Entre Agentes

Los agentes no se comunican entre sí directamente. La comunicación es exclusivamente a través del orquestador y los archivos:

```
spec-writer.md    escribe → spec.md
architect.md      lee → spec.md        escribe → plan.md, contratos
task-planner.md   lee → plan.md        escribe → tasks.md
implementer.md    lee → tasks.md (una tarea)    escribe → código + actualiza tasks.md
verifier.md       lee → código + spec.md        escribe → reporte de conformidad
archiver.md       lee → todo           escribe → archive/, system-spec.md
```

---

## 13. Soporte Multi-IDE

Spectra es agnóstico al IDE. Un mismo framework, cuatro implementaciones.

| IDE | Directorio de comandos | Formato de archivos de agente |
|---|---|---|
| Claude Code | `~/.claude/commands/` | `.md` |
| Cursor | `.cursor/commands/` | `.md` |
| VSCode + GitHub Copilot | `.github/copilot-instructions.md` + `.vscode/` | `.md` |
| OpenCode | `.opencode/` | `.md` |

### Lo que Cambia por IDE

- El directorio donde se instalan los archivos del framework
- El formato exacto de los archivos de agente (frontmatter, convenciones)
- El mecanismo de invocación de comandos (slash command, chat, etc.)

### Lo que NO Cambia por IDE

- La estructura de `spectra/` (artefactos del proyecto) — idéntica en todos los IDEs
- La lógica de los comandos — igual en todos
- Los sub-agentes y sus responsabilidades — iguales en todos
- La conexión MCP al gobierno — igual en todos

### `spectra init --agent [ide]`

El CLI detecta el IDE seleccionado y:
1. Descarga los archivos del framework al directorio correcto de ese IDE
2. Configura las convenciones de formato específicas del IDE en `orchestrator.md`
3. El resto de la instalación es idéntica

---

## 14. Orden de Reconstrucción

Para reconstruir BotSquad Spectra desde cero, en este orden exacto:

### Paso 1 — Gobierno Central (Repo Separado)

Crear el repositorio del gobierno con los mínimos funcionales:

```
1.1  constitution-base.md          (con los 5 principios no negociables)
1.2  approved-versions.json        (vacío con esquema)
1.3  archetypes/                   (directorio vacío)
1.4  skills/                       (directorio vacío)
1.5  SpectraKnowledge.db           (esquema SQLite vacío)
```

Configurar el servidor MCP que expone este repositorio.

### Paso 2 — CLI Python

Implementar `spectra` CLI con estos comandos en este orden:

```
2.1  spectra init --agent [ide]    (crea estructura, descarga framework)
2.2  spectra --help                (listado de comandos disponibles)
2.3  spectra --version             (versión del framework)
```

El CLI no implementa lógica de negocio — solo gestiona archivos y lanza comandos en el agente.

### Paso 3 — Archivos del Framework por IDE

Para cada IDE, crear en el directorio correcto:

```
3.1  orchestrator.md               (coordinador central)
3.2  agents/spec-writer.md
3.3  agents/architect.md
3.4  agents/task-planner.md
3.5  agents/implementer.md
3.6  agents/verifier.md
3.7  agents/archiver.md
3.8  agents/deploy.md              (stub — solo el mensaje de v1)
```

### Paso 4 — Comandos Spectra

Implementar en el orden del flujo natural:

```
4.1  spectra.init                  (primer comando que ejecuta un equipo)
4.2  spectra.spec                  (convierte PRD en spec técnica)
4.3  spectra.dsr                   (verifica fidelidad PRD ↔ spec)
4.4  spectra.plan                  (diseño técnico + docs de contratos automático)
4.5  spectra.tasks                 (descomposición en tareas)
4.6  spectra.implement             (implementación tarea por tarea)
4.7  spectra.docs                  (documentación completa post-implementación)
4.8  spectra.commit                (estructuración del historial — opcional)
4.9  spectra.quality               (quality gates completo)
4.10 spectra.security              (auditoría de seguridad)
4.11 spectra.evidence              (consolidación de evidencia)
4.12 spectra.dod                   (cierre del feature)
4.13 spectra.fastlane              (cambios menores)
```

Comandos de soporte (v1.1):
```
4.14 spectra.dar
4.15 spectra.status
4.16 spectra.continue
4.17 spectra.learn
```

### Paso 5 — Verificación del MVP

Ejecutar el ciclo completo una vez con un feature de prueba greenfield:

```
5.1  spectra init --agent claude   → verifica constitution.md generada
5.2  (crear prd.md manualmente)    → verifica que el directorio active/ se crea
5.3  /spectra.spec                 → verifica spec.md con supuestos explícitos
5.4  /spectra.dsr                  → verifica que detecta brechas en spec sintética
5.5  /spectra.plan                 → verifica plan.md con constitution check
5.6  /spectra.tasks                → verifica tasks.md con reglas de granularidad
5.7  /spectra.implement (T001)     → verifica código + verifier report
5.8  /spectra.evidence             → verifica evidence/
5.9  /spectra.dod                  → verifica cierre y movimiento a archive/
```

Luego repetir con un feature brownfield para verificar la detección de tensiones.

### Paso 6 — Fast Lane

Verificar Fast Lane con un cambio que:
- Pasa todos los criterios de elegibilidad (debe completarse en Fast Lane)
- Falla un criterio (debe redirigir al ciclo completo)

### Invariantes que el Sistema Debe Mantener Siempre

1. Ningún agente avanza sin aprobación explícita del Lead Orchestrator.
2. El PRD nunca se genera dentro de Spectra — solo llega de Kuby.
3. El gobierno nunca se copia localmente — siempre se consulta vía MCP.
4. `spec.md` y DSR aprobado son prerequisito estricto de `plan.md`.
5. Los contratos de interfaz se definen en `plan.md` antes de que exista cualquier código.
6. El Verifier Agent corre automáticamente después de cada tarea antes de que el LO revise.
7. `spectra.analyze` (equivalente al verifier de artefactos) es siempre read-only — nunca modifica artefactos.
8. En brownfield: ningún estándar del gobierno se aplica automáticamente — cada tensión requiere decisión humana explícita.
9. El Fast Lane se cancela y pasa al ciclo completo si requiere más de una iteración de implementación.
10. `constitution.md` solo se modifica en `/spectra.init` o por decisión explícita documentada del LO + ArqSol.
11. El Commit Crafter NUNCA ejecuta `git push` — solo crea commits locales. El push es siempre decisión del LO.
12. Un hallazgo CRÍTICO de seguridad bloquea el DoD sin excepción y sin posibilidad de override — debe resolverse.
13. Un hallazgo BLOQUEANTE de quality gates devuelve el flujo al Implementer — no se puede marcar como "aceptado".
14. La documentación de contratos se genera automáticamente después de `spectra.plan` — no es paso opcional.
15. El Quality Inspector en modo liviano corre automáticamente después del Verifier en cada tarea — no puede omitirse.

---

## Versiones y Roadmap

| Versión | Contenido |
|---|---|
| **MVP** | Init greenfield y brownfield, ciclo completo (spec → dsr → plan → tasks → implement → dod), Verifier, Fast Lane, soporte Claude Code / Cursor / VSCode / OpenCode |
| **v1.1** | SpectraKnowledge, DAR, /spectra.evidence, /spectra.status, /spectra.continue, /spectra.learn |
| **v2** | Deploy Agent activo (greenfield genera pipeline, brownfield conecta al existente), Security Agent propio |
| **v3** | Skills Movistar completos, arquetipos consolidados, gobierno con masa crítica |

Cada versión es funcional por sí sola. La v1.1 no es prerequisito para que el MVP entregue valor real.

---

*BotSquad Spectra v1.0 — Documento de Requerimientos para Reconstrucción*
*Basado en: BotSquad_Spectra_v1.1.md — Telefónica Movistar Colombia — Marzo 2026*
