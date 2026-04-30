# BotSquad Spectra
### Framework de desarrollo de software con agentes IA
**Telefónica Movistar Colombia · Versión 1.0 · Marzo 2026**

---

## ¿Qué es BotSquad Spectra?

BotSquad Spectra es el framework de desarrollo con agentes IA de Telefónica Movistar Colombia. Convierte una especificación aprobada en código de producción, paso a paso, con un desarrollador senior que aprueba cada decisión y agentes especializados que ejecutan cada tarea.

No es un generador de código automático. Es un sistema de trabajo donde el **Lead Orchestrator** mantiene el control en todo momento y los agentes hacen el trabajo pesado dentro de límites claros.

Spectra es la implementación técnica de la metodología **BotSquad SDD**. No define la metodología — la operacionaliza dentro del IDE del desarrollador.

---

## Problema que resuelve

Cuando los equipos usan IA sin estructura, el resultado típico es código que funciona en la demo pero que:

- No sigue los estándares de la organización
- Es difícil de mantener sin volver a usar el agente
- No deja registro de las decisiones tomadas
- Nadie más del equipo entiende bien qué hace ni por qué

Spectra existe para que eso no ocurra.

---

## Cómo encaja en el proceso de Movistar

Spectra no es todo el proceso — es la pieza que vive en el IDE del desarrollador.

```
KUBY                      SPECTRA                    PIPELINE CI/CD
────────────────────────  ─────────────────────────  ──────────────
El negocio define         El equipo construye         El código se
la necesidad y            la solución con             valida y
produce el PRD            agentes IA                  despliega
────────────────────────  ─────────────────────────  ──────────────
Fuera de Spectra          Aquí vive Spectra           Fuera de Spectra
```

**Kuby** produce el PRD aprobado y lo deposita en el repositorio del proyecto. Spectra toma el control desde ahí.

**El pipeline** con Sonar ya garantiza calidad de código. Spectra no lo reemplaza — verifica que ocurrió.

---

## Principios del framework

Estos principios gobiernan cómo está diseñado Spectra:

**1. Aprobación humana en cada paso.**
El Lead Orchestrator aprueba cada artefacto antes de que el siguiente agente arranque. Los agentes proponen; el senior decide.

**2. El framework conoce a Movistar.**
Los estándares, patrones y restricciones de la organización están integrados desde el inicio a través del gobierno central. El desarrollador no necesita recordarlos ni repetirlos en cada sesión.

**3. No duplicar lo que ya funciona.**
El pipeline con Sonar ya valida calidad de código. Spectra agrega valor donde hay vacío, no donde ya hay guardián.

**4. Construcción modular.**
Spectra arranca con lo mínimo necesario. Cada pieza adicional es una decisión consciente basada en necesidad real.

**5. Cada agente con propósito claro.**
Ningún agente se activa si no agrega valor real en ese momento. El consumo de recursos es proporcional al beneficio.

---

## Principios del código que Spectra genera

Estos no son principios del framework — son los estándares que Spectra hace cumplir en el código de cada proyecto:

**Simple.** La solución más directa que resuelve el problema. Sin complejidad anticipada.

**No más líneas de las necesarias.** Cada línea justifica su existencia.

**Mantenible sin IA.** Cualquier senior puede leer el código, entender qué hace y corregirlo sin el agente. Si eso no es posible, el código no está bien escrito.

**Evolucionable.** La solución puede crecer cuando el negocio lo requiera, sin reescrituras completas.

Estos estándares viven en la **constitución del proyecto** — el documento técnico que Spectra genera al inicio y que todos los agentes leen antes de escribir una sola línea.

---

## Lo que Spectra no hace

- No genera HUs ni PRDs — eso es Kuby
- No ejecuta análisis de seguridad propios en v1 — el pipeline con Sonar lo cubre
- No reemplaza el pipeline de CI/CD
- No impone arquetipos si el proyecto ya tiene los suyos
- No toma decisiones — las propone para que el Lead Orchestrator las apruebe

---

## Arquitectura

Spectra opera en tres capas que se comunican entre sí:

```
┌───────────────────────────────────────────────────────────────┐
│  GOBIERNO (repo central — Frente 3 BotSquad)                 │
│                                                               │
│  constitution-base.md     estándares no negociables          │
│  approved-versions.json   tecnologías y versiones aprobadas  │
│  archetypes/              plantillas por tipo de proyecto     │
│  skills/                  skills propios de Movistar          │
│  SpectraKnowledge.db      memoria institucional centralizada  │
└─────────────────┬─────────────────────────────────────────────┘
                  │
                  │  consultado vía MCP en cada sesión
                  │  nunca se copia al proyecto local
                  │
┌─────────────────▼─────────────────────────────────────────────┐
│  PROYECTO (repositorio del equipo)                            │
│                                                               │
│  .spectra/                                                    │
│    orchestrator.md        coordina, nunca ejecuta             │
│    agents/                sub-agentes activos                 │
│    skills/                skills del proyecto                 │
│                                                               │
│  spectra/                                                     │
│    constitution.md        hereda gobierno + extensión local   │
│    system-spec.md         estado actual del sistema           │
│    changes/                                                   │
│      active/[feature]/                                        │
│        prd.md             llega de Kuby — nunca se genera     │
│        spec.md                                                │
│        plan.md                                                │
│        tasks.md                                               │
│        evidence/                                              │
│      archive/             features completados                │
└───────────────────────────────────────────────────────────────┘
```

---

## Instalación

Spectra es agnóstico al IDE. Un mismo framework, cuatro implementaciones:

```bash
spectra init --agent claude      # Claude Code
spectra init --agent cursor      # Cursor
spectra init --agent vscode      # VSCode + GitHub Copilot
spectra init --agent opencode    # OpenCode
```

La instalación descarga los archivos del framework al directorio correcto del agente seleccionado. El gobierno central se referencia vía MCP — nunca se copia localmente. Cuando el gobierno actualiza sus estándares, todos los proyectos los reciben en la próxima sesión sin necesidad de reinstalar.

**Tecnología del CLI:** Python. Sin dependencias adicionales al entorno estándar de desarrollo.

---

## El orquestador

El orquestador es el componente central de Spectra. Coordina todo — nunca ejecuta trabajo directamente.

Cuando el Lead Orchestrator invoca un comando, el orquestador:

```
Ejemplo: /spectra.plan

  1. Lee prd.md + spec.md del change activo
  2. Lee constitution.md del proyecto
  3. Resuelve skills: proyecto → gobierno Movistar → Context7
  4. Lanza Architect Agent con ese contexto completo

  Architect Agent devuelve plan.md + contratos
     │
     └── Orquestador presenta resumen al Lead Orchestrator
           │
           ⏸ Espera aprobación explícita
           │
           ├── Aprueba → guarda artefacto, avanza
           └── Rechaza → registra motivo, re-lanza con feedback
```

Cada sub-agente arranca con contexto fresco — no arrastra el historial de pasos anteriores. El orquestador mantiene el hilo entre agentes.

---

## Sub-agentes

| Agente | Qué lee | Qué genera |
|--------|---------|-----------|
| **Spec Writer** | prd.md + constitution.md + system-spec.md | spec.md con casos de borde y errores |
| **Architect** | spec.md + constitution.md + versiones aprobadas | plan.md + contratos de interfaz |
| **Task Planner** | plan.md + constitution.md | tasks.md (tareas 30-90 min) |
| **Implementer** | tarea activa + constitution.md + plan.md + skills | Código de la tarea |
| **Verifier** | Código generado + spec.md + constitution.md | Reporte de conformidad |
| **Archiver** | change activo completo | Cierra change, actualiza system-spec.md |
| **Deploy** | evidence/ + tasks.md + DoD aprobado | Artefacto de release + config pipeline |

> **Deploy Agent** disponible en v2. En v1 el despliegue es manual.

---

## SpectraKnowledge — memoria institucional

SpectraKnowledge es la base de conocimiento centralizada del framework. Registra decisiones arquitectónicas, correcciones técnicas y aprendizajes de despliegue para que los agentes no repitan errores ya resueltos.

Diseñada como base SQLite centralizada en el repo del gobierno — sin servidor, sin infraestructura adicional.

> **SpectraKnowledge no forma parte del MVP.** El framework funciona sin ella. Se incorpora en v1.1 cuando los equipos tengan historia acumulada que valga la pena consultar.

---

## Skills — jerarquía de prioridad

```
Prioridad 1 — Skills del proyecto
  .spectra/skills/
  Patrones específicos del servicio o componente

Prioridad 2 — Skills de Movistar
  gobierno/skills/
  Autenticación, observabilidad, contratos, arquetipos aprobados

Prioridad 3 — Context7
  Documentación actualizada de librerías y frameworks externos
  Solo si no existe skill propio que lo cubra
```

El orquestador resuelve esta jerarquía antes de lanzar cada agente. Los agentes nunca buscan skills por su cuenta.

---

## Flujo de trabajo

El flujo de Spectra refleja una decisión de diseño importante: **Kuby garantiza la calidad del PRD**. Por eso el DSR no valida el PRD — valida que la traducción del PRD a especificación técnica fue fiel. El agente puede interpretar mal o dejar vacíos al traducir lenguaje de negocio a lenguaje técnico. El DSR es el momento en que el Lead Orchestrator detecta esas brechas antes de comprometer decisiones de arquitectura.

```
PRD (garantizado por Kuby)
  → /spectra.init       constitución del proyecto
  → /spectra.spec       traducción técnica del PRD
  → /spectra.dsr        ¿la spec es fiel al PRD?
  → /spectra.plan       solo cuando spec y PRD son coherentes
  → /spectra.tasks      tareas atómicas del plan
  → /spectra.implement  código tarea por tarea
  → /spectra.dod        cierre y validación final
```

---

### `/spectra.init` — Inicio del proyecto

Detecta automáticamente el tipo de proyecto:

**Proyecto nuevo — Greenfield**
1. Consulta gobierno: estándares y versiones aprobadas
2. Lead Orchestrator selecciona arquetipo (microservicio, worker, pipeline, SPA) — si el proyecto ya tiene el suyo, se respeta
3. Genera `constitution.md` del proyecto
4. Crea `system-spec.md` vacío
5. ⏸ Lead Orchestrator aprueba `constitution.md`

**Proyecto existente — Brownfield**
1. Architect Agent lee el repositorio: versiones reales de dependencias, patrones existentes en el código, contratos de interfaz vigentes
2. Cruza lo encontrado contra los estándares del gobierno:
   - No contradice el gobierno → se mantiene
   - Contradice el gobierno → se documenta como tensión explícita
3. Propone `constitution.md` respetando lo que existe y documentando excepciones
4. ⏸ Lead Orchestrator + Arquitecto de Solución resuelven cada tensión explícitamente
5. Genera `system-spec.md` con el estado actual real del sistema
6. Registra análisis inicial en SpectraKnowledge

> Spectra nunca aplica los estándares del gobierno sobre un sistema existente sin antes leer qué hay. El objetivo es no romper nada.

---

### `/spectra.spec` — Especificación técnica

**Spec Writer Agent**
Convierte el PRD en especificación técnica detallada. Agrega los casos de borde y escenarios de error que el PRD no detalla pero que la implementación necesita manejar.

⏸ Lead Orchestrator aprueba

---

### `/spectra.dsr` — Verificación de fidelidad PRD → spec

El DSR no valida el PRD — Kuby ya lo garantiza. Su trabajo es detectar lo que el agente interpretó mal o dejó incompleto al traducir el PRD a especificación técnica.

Verifica específicamente:
- ¿Cada criterio de aceptación del PRD tiene correspondencia explícita en la spec?
- ¿La spec introdujo supuestos que el PRD no menciona?
- ¿Hay algo en el PRD que la spec no cubrió?
- ¿Los NFRs del PRD están reflejados en la spec con valores concretos?

Si hay brechas, el Spec Writer las corrige antes de avanzar. El plan no se genera hasta que spec y PRD sean completamente coherentes.

⏸ Lead Orchestrator aprueba — único punto de entrada al plan

---

### `/spectra.plan` — Plan técnico

**Architect Agent**
Diseña la solución: componentes, estructura, contratos de interfaz. Define los contratos antes de implementar — así los equipos consumidores pueden trabajar con mocks sin esperar.

⏸ Lead Orchestrator + Arquitecto de Solución aprueban

---

### `/spectra.dar` — Verificación de consistencia

Verifica que todos los artefactos son coherentes entre sí: especificación con plan, plan con constitución, plan con el estado actual del sistema en brownfield.

Si hay inconsistencias, el proceso se detiene y se corrige en el artefacto fuente — no en el código.

⏸ Pasa limpio o bloquea con artefacto y razón específica

---

### `/spectra.tasks` — Planificación de tareas

**Task Planner Agent**
Divide el plan en tareas concretas. Cada tarea debe ser:
- Atómica — hace una sola cosa
- Independiente — no depende de otra tarea en paralelo
- Completable en 30 a 90 minutos

Si una tarea no cabe en ese rango, se subdivide. Sin excepciones.

⏸ Lead Orchestrator aprueba

---

### `/spectra.implement` — Implementación

**Implementer Agent — una tarea a la vez**
Lee la constitución y los skills relevantes antes de escribir código. Implementa únicamente la tarea activa.

Después de cada tarea, el **Verifier Agent** revisa que el código corresponde a la especificación y cumple la constitución. Si detecta una desviación, la señala antes de que el Lead Orchestrator revise.

⏸ Lead Orchestrator aprueba cada tarea antes de pasar a la siguiente

---

### `/spectra.evidence` — Evidencia de calidad

Verifica — no ejecuta análisis propios:
- Pruebas unitarias escritas y en verde
- Cobertura sobre el umbral definido en `constitution.md`
- Confirma que el análisis de Sonar fue ejecutado en el pipeline

⏸ Lead Orchestrator confirma antes de `/spectra.dod`

---

### `/spectra.dod` — Cierre del feature

Checklist final — todos los ítems en verde:
- Todas las tareas completadas y aprobadas
- Pruebas en verde y cobertura sobre umbral
- Sonar ejecutado
- Contratos de interfaz validados contra la implementación real
- Documentación técnica actualizada (README, changelog)
- ADRs actualizados si hubo nuevas decisiones de arquitectura

⏸ Product Owner valida en staging que los criterios de aceptación del PRD se cumplen

Archiver Agent cierra el feature: mueve artefactos a `archive/` y actualiza `system-spec.md` con el nuevo estado del sistema.

---

### `/spectra.fastlane` — Cambios menores

Para cambios pequeños sobre sistemas existentes que no justifican el ciclo completo: un bug fix puntual, una corrección de validación, un ajuste en una respuesta de API.

#### Flujo — cuatro pasos, dos aprobaciones

**Paso 1 — El desarrollador describe el cambio**

```
/spectra.fastlane "corregir validación de IMEI en endpoint POST /activations"
```

**Paso 2 — Spectra genera el `change.md`**

Produce un documento con:
- Descripción del cambio
- Archivos que se van a tocar
- Qué queda explícitamente fuera del alcance
- Evaluación de los cinco criterios de elegibilidad
- Criterio de verificación: cómo saber que el cambio funcionó

Si algún criterio no se cumple, Spectra lo señala y sugiere ir al ciclo completo.

**Paso 3 — ⏸ Lead Orchestrator aprueba el `change.md`**

El LO revisa el alcance y los criterios. Si está de acuerdo, aprueba explícitamente. Solo entonces el agente implementa. Si considera que el cambio es más complejo de lo que parece, lo rechaza aquí y el cambio entra al ciclo completo.

**Paso 4 — Implementer ejecuta y genera evidencia**

El agente implementa en una sola iteración. Si requiere más de una iteración, no era un Fast Lane — el LO lo escala al ciclo completo en ese momento.

**Paso 5 — ⏸ Lead Orchestrator aprueba la evidencia y cierra**

El LO verifica que la evidencia corresponde al criterio definido. Al aprobar, el `change.md` queda archivado como parte del historial del sistema.

#### Criterios de elegibilidad — todos obligatorios

| Criterio | Fast Lane | Ciclo completo |
|----------|-----------|---------------|
| Contratos de interfaz | Sin modificación | Cualquier cambio, incluso un solo campo |
| Componentes nuevos | Ninguno | Cualquier componente nuevo |
| Comportamiento observable | Sin cambio visible | Cualquier cambio de comportamiento |
| Reversibilidad | Revertible en menos de una hora | No trivialmente reversible |
| Seguridad | Sin impacto en auth o datos sensibles | Cualquier duda razonable |

Si hay incertidumbre sobre cualquier criterio, el cambio va al ciclo completo.

#### Límites

- Máximo **3 Fast Lanes abiertos** simultáneamente por equipo
- Más de 8 Fast Lanes en la misma área del sistema en dos semanas → el siguiente cambio en esa área va al ciclo completo

---

### Comandos de soporte

```
/spectra.status    → estado del feature activo y aprobaciones pendientes
/spectra.continue  → retoma un feature interrumpido con contexto completo
/spectra.learn     → registra manualmente un aprendizaje en SpectraKnowledge
```

---

## Despliegue — enchufable en v2

El Deploy Agent existe como stub desde v1. La arquitectura lo contempla sin implementarlo aún.

**v1:**
```
/spectra.deploy → "DoD aprobado. Ejecuta tu pipeline manualmente.
                   El Deploy Agent estará disponible en v2."
```

**v2 — activo:**
- Lee `evidence/` + `tasks.md` + DoD aprobado
- **Greenfield:** genera la configuración del pipeline para el proyecto
- **Brownfield:** conecta con el pipeline existente del proyecto
- ⏸ Lead Orchestrator aprueba la configuración antes de ejecutar
- Ejecuta pipeline
- Registra resultado en SpectraKnowledge

Activar v2 es agregar `.spectra/agents/deploy.md` y actualizar el orquestador. Nada más cambia.

---

## Estructura de carpetas

```
.spectra/                             configuración del framework
  orchestrator.md                     coordina, nunca ejecuta
  agents/
    spec-writer.md
    architect.md
    task-planner.md
    implementer.md
    verifier.md
    archiver.md
    deploy.md                         stub en v1
  skills/
    [skills específicos del proyecto]

spectra/                              artefactos vivos del proyecto
  constitution.md                     hereda gobierno + extensión local
  system-spec.md                      estado actual del sistema
  changes/
    active/
      [nombre-del-feature]/
        prd.md                        llega de Kuby
        spec.md
        plan.md
        tasks.md
        evidence/
          coverage.md
          sonar-status.md
    archive/
      [features completados]/
```

---

## Gobierno — mínimos para arrancar

El gobierno central estará en construcción al inicio. Estos son los mínimos que permiten que Spectra funcione desde el primer proyecto:

### `constitution-base.md`

```markdown
# BotSquad Constitution Base

## Principios no negociables
- El código debe ser mantenible sin el agente que lo generó
- Aprobación humana explícita antes de cada paso
- Las pruebas unitarias son obligatorias
- Los contratos de interfaz se definen antes de implementar

## Calidad mínima
- Cobertura: definida por proyecto en su constitution.md local
- Sonar quality gate: obligatorio antes del DoD
- Todas las pruebas en verde antes de cerrar

## Seguridad mínima
- Sin credenciales ni secrets en el código
- Sin dependencias sin versión fijada
- Sin librerías con vulnerabilidades conocidas críticas
```

### `approved-versions.json`
Empieza vacío. Cada equipo declara sus versiones en su `constitution.md` local hasta que el gobierno las consolide.

### `archetypes/`
Empieza vacío. Si el proyecto tiene sus propios arquetipos, Spectra los respeta. Si no, el equipo los define en el init.

### `skills/`
Empieza vacío. Context7 cubre las librerías externas mientras el gobierno construye los skills propios de Movistar.

### `SpectraKnowledge.db`
Se inicializa con el esquema vacío al crear el gobierno. Lista para recibir registros desde el primer proyecto.

---

## Roadmap

| Versión | Qué incluye |
|---------|------------|
| **MVP** | Init greenfield y brownfield, ciclo completo (spec → DSR → plan → tasks → implement → dod), Verifier, Fast Lane, soporte Claude Code / Cursor / VSCode / OpenCode |
| **v1.1** | SpectraKnowledge, DAR, /spectra.evidence, /spectra.status, /spectra.continue, /spectra.learn |
| **v2** | Deploy Agent (greenfield genera pipeline, brownfield conecta al existente), Security Agent propio |
| **v3** | Skills Movistar completos, arquetipos consolidados, gobierno con masa crítica |

Cada versión es funcional por sí sola. La v1.1 no es prerequisito para que el MVP entregue valor real.

---

## Preguntas abiertas

**¿SpectraKnowledge permite consultar conocimiento de otros proyectos del mismo dominio?**
Relevante para v1.1. La propuesta es que sí, filtrado por dominio. Tiene implicaciones de privacidad y gobernanza que el equipo debe resolver antes de implementarlo.

**¿Cómo se propagan los cambios del gobierno a proyectos existentes?**
¿Automáticamente en la próxima sesión o via comando explícito `/spectra.update`? Impacta el diseño de la conexión vía MCP.

---

## Lo que no está definido aún

Estos temas requieren que el Frente 3 (Gobierno) esté resuelto primero:

- Contenido de `constitution-base.md` más allá de los mínimos
- Catálogo de skills de Movistar
- Arquetipos aprobados y sus plantillas
- Versiones de tecnologías aprobadas por la organización
- Modelo de sincronización MCP entre gobierno y proyectos

---

## Relación con BotSquad Framework v1.1

Spectra es la implementación técnica del framework. No lo reemplaza — lo operacionaliza.

| BotSquad Framework v1.1 | BotSquad Spectra |
|-------------------------|-----------------|
| Capa 0 — Pre-Spec | Kuby — fuera de Spectra |
| Capa 1 — Definición | `/spectra.spec` + `/spectra.dsr` |
| Capa 2 — Construcción | `/spectra.plan` + `/spectra.tasks` + `/spectra.implement` + `/spectra.dod` |
| Fast Lane | `/spectra.fastlane` |
| DSR | `/spectra.dsr` — verifica fidelidad PRD → spec |
| DAR | v1.1 |
| DoD | `/spectra.dod` |
| Evolución de sistemas existentes | `/spectra.init` modo brownfield |
| Gobierno y constitución | Frente 3 → repo central → MCP |
| Base de conocimiento | SpectraKnowledge — v1.1 |

---

*BotSquad Spectra v1.1 · Telefónica Movistar Colombia · Marzo 2026*
