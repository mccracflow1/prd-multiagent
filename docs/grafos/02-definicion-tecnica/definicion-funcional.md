# Grafo 2 — Definición Técnica

## Resumen

El Grafo 2 es el **tercer grafo del pipeline de especificación**. Su propósito es añadir la capa técnica completa al GI Borrador producido por el Grafo 1, transformándolo en el **GI Final** (General de Ingeniería — final) que el equipo de desarrollo necesita para comenzar.

**Responsabilidad clave:** el Grafo 2 no repite la elicitación funcional — el GI Borrador con todos sus artefactos funcionales es el punto de partida. El Grafo 2 trabaja sobre ese documento para definir componentes técnicos, decisiones de arquitectura (ADRs), requisitos no funcionales con valores numéricos (NFRs) y todos los aspectos técnicos que convierten la especificación funcional en una especificación de ingeniería completa.

A diferencia del Grafo 1 (HITL con PO), **el actor HITL del Grafo 2 es el Líder Técnico (LT)**. El LT responde preguntas técnicas durante el loop y es quien aprueba el GI Final. El grafo tiene **dos puntos de pausa HITL**: el loop de preguntas técnicas y la revisión final del GI antes de que el LT complete el DSR checklist.

Dispone de **8 workers especializados** coordinados por el Orquestador. Sin embargo, **no todos los workers son relevantes para toda feature**: antes de la primera ronda el Orquestador evalúa el alcance técnico del GI Borrador y determina qué workers deben activarse. Solo los workers activados participan en el loop; sus perspectivas son las únicas que el Sub Crítico considera para evaluar completitud. El **Sub Crítico** verifica la completitud del GI tras cada ronda, asegurando que todos los componentes están justificados, los ADRs tienen tradeoffs explícitos y los NFRs tienen valores numéricos.

Cuando el Sub Crítico declara completitud, el Orquestador consolida el GI Final, lo persiste en MCP y señaliza `GI_FINAL_PENDIENTE` directamente al API via HTTP con service token — **esta transición de estado no la dispara el LT**, la dispara el propio grafo. Luego el LT revisa el GI Final y, si está conforme, completa el DSR checklist en el portal para avanzar a `REQ_TECNICOS_APROBADOS`.

---

## Contexto en el flujo

```
Grafo 1 completo — PO confirmó cierre de elicitación
GI Borrador disponible en MCP (GI_BORRADOR)
Feature en estado GI_BORRADOR
   │
   │  LT inicia la definición técnica en el portal
   │  Portal → PATCH /features/{fid}/estado { DEFINIENDO_REQ_TECNICOS }
   │  API lanza Grafo 2 via BackgroundTasks con thread_id=featureId
   ▼
Grafo 2 — Loop de Definición Técnica
   │
   │  Orquestador evalúa alcance técnico → selecciona workers relevantes
   │  Rondas: workers activos en paralelo → síntesis → Sub Crítico evalúa
   │
   ├─── Sub Crítico: ítems abiertos
   │    → preguntas técnicas → interrupt HITL (TANDA_PREGUNTAS) → LT responde → nueva ronda
   │
   └─── Sub Crítico: todo cerrado
        → consolida GI Final (NFRs + ADRs + ComponentesTécnicos)
        → Grafo señaliza GI_FINAL_PENDIENTE via HTTP POST /internal/ (service token)
        → interrupt HITL (GI_REVISION) → LT revisa GI Final
           │
           ├── LT solicita ajustes → workers relevantes re-ejecutan → nueva síntesis
           │
           └── LT conforme → LT completa DSR checklist en portal (6 ítems bloqueantes)
                  │
                  │  PATCH /features/{fid}/estado { REQ_TECNICOS_APROBADOS, dsr_checklist }
                  ▼
           REQ_TECNICOS_APROBADOS  ◄──── Grafo 3 puede iniciar
```

---

## Datos de operación

| Concepto | Valor |
|---|---|
| **Estado de trigger** | `GI_BORRADOR` — GI Borrador disponible en MCP; feature existe en BD |
| **Disparo de estado** | LT hace `PATCH /features/{fid}/estado { DEFINIENDO_REQ_TECNICOS }` en el portal |
| **Estado de salida** | `REQ_TECNICOS_APROBADOS` — tras DSR checklist completo |
| **Estado intermedio automático** | `GI_FINAL_PENDIENTE` — señalizado por el propio grafo (no por el LT) via `HTTP POST /internal/features/{fid}/estado` con service token |
| **Actor HITL** | LT (Líder Técnico) |
| **Pantallas del portal** | S5 · DEFINIENDO_REQ_TECNICOS (Frame `HIyB0`) — S6 · GI_FINAL_PENDIENTE (Frame `vT7t7`) — S7 · REQ_TECNICOS_APROBADOS (Frame `fwZNY`) |
| **Agentes activos** | Orquestador + workers activados + Sub Crítico |
| **Workers disponibles** | 9 (Sub Arquitecto, Sub Funcional, Sub LT, Sub Datos, Sub Integraciones, Sub Performance, Sub DevOps, Sub Riesgos, Sub Deuda) |
| **Workers activados** | Subconjunto determinado por el Orquestador según el alcance técnico del GI Borrador y el **tipo de desarrollo** (Greenfield vs Brownfield) — mínimo 2: Sub Arquitecto + Sub Funcional siempre activos; en Brownfield Sub LT, Sub Datos, Sub Riesgos y Sub Deuda activos por defecto |
| **Tipo de desarrollo** | `GREENFIELD` o `BROWNFIELD` — clasificado por el Orquestador al leer el GI Borrador; persiste en el plan de activación en MCP |
| **`thread_id`** | `= featureId` |
| **Lanzamiento** | `FastAPI BackgroundTasks` → `add_task(lanzar_grafo_2, thread_id=featureId)` |
| **Reanudación tras HITL** | `LangGraph ainvoke(Command(resume=...))` con `config={thread_id: featureId}` |
| **Persistencia de pausa** | PostgreSQL checkpointer |
| **Tipos de interrupt HITL** | `TANDA_PREGUNTAS` (loop técnico) · `GI_REVISION` (revisión final del GI) |

---

## Clasificación del desarrollo: Greenfield vs Brownfield

El Grafo 2 adapta su comportamiento según si la feature se construye sobre base de código nuevo (**Greenfield**) o sobre componentes ya en producción (**Brownfield**). Esta distinción afecta el plan de activación de workers, las fuentes de contexto que el Orquestador carga antes de la primera ronda y los criterios de completitud del Sub Crítico.

### Definición operativa

| Tipo | Criterio principal | Señales en el GI Borrador |
|---|---|---|
| **Greenfield** | La feature crea componentes, entidades y flujos nuevos sin dependencias técnicas sobre código ya desplegado | No hay referencias a tablas, servicios o APIs existentes; no hay cambios de esquema sobre entidades ya en producción; el Sub LT no tiene contexto previo relevante |
| **Brownfield** | La feature modifica, extiende o integra con componentes ya en producción | Hay referencias explícitas a servicios, módulos, tablas o contratos existentes; el GI Borrador menciona cambios sobre comportamiento actual; el Sub LT identifica patrones establecidos aplicables |

> **Determinación por el Orquestador:** al leer el GI Borrador en el paso inicial, el Orquestador clasifica la feature como Greenfield o Brownfield analizando: menciones de componentes existentes, cambios de esquema sobre entidades en producción, modificaciones de contratos API actuales y señales en la sección de impacto del GI Borrador (producida por Sub Impacto del Grafo 1). Si hay ambigüedad, el Orquestador declara `BROWNFIELD_PROBABLE` y activa los workers de Brownfield por precaución. La clasificación queda registrada en el plan de activación persistido en MCP (`CONTEXTO_SESION`).

---

### Impacto en el plan de activación

En Brownfield, los defaults de activación de varios workers cambian respecto a Greenfield. El Orquestador aplica estas reglas **antes** de evaluar las condiciones individuales de cada worker:

| Worker | Greenfield — default | Brownfield — default | Razón del cambio |
|---|---|---|---|
| **Sub Arquitecto** | Siempre activo | Siempre activo | Sin cambio; en Brownfield evalúa arquitectura existente antes de proponer |
| **Sub Funcional** | Siempre activo | Siempre activo | Sin cambio; en Brownfield verifica que comportamiento actual no regresiona |
| **Sub LT** | Condicional (ver tabla de activación) | **ACTIVO por defecto** | En Brownfield siempre hay patrones establecidos y restricciones vigentes relevantes |
| **Sub Datos** | Solo si hay entidades nuevas o modificadas | **ACTIVO por defecto** si alguna entidad existente es mencionada | El esquema actual es contexto indispensable para definir migraciones seguras |
| **Sub Integraciones** | Solo si hay APIs o eventos | **ACTIVO por defecto** si algún contrato existente es referenciado | Los consumidores actuales de contratos modificados deben ser evaluados explícitamente |
| **Sub Performance** | Condicional | Condicional + recibe baselines reales si existen en MCP | Los NFRs pueden anclarse a métricas actuales en lugar de estimarse desde cero |
| **Sub DevOps** | Condicional | **ACTIVO por defecto** si hay servicios existentes modificados | Brownfield implica impacto en infraestructura desplegada y estrategias de migración en caliente |
| **Sub Riesgos** | Condicional | **ACTIVO por defecto** | Brownfield introduce superficie de regresión sobre comportamiento en producción |
| **Sub Deuda** | Condicional | **ACTIVO por defecto** | Brownfield frecuentemente construye sobre componentes con deuda técnica acumulada |

> **Regla general Brownfield:** cuando el Orquestador clasifica la feature como Brownfield, el umbral de activación es más bajo — ante la duda, el worker se activa. El costo de una perspectiva innecesaria es menor que el de un impacto no analizado sobre componentes en producción.

---

### Fuentes de contexto adicionales en Brownfield

Antes de la primera ronda, el Orquestador Brownfield carga contexto técnico preexistente desde MCP además del GI Borrador:

| Fuente MCP | Qué contiene | Para quién es crítico |
|---|---|---|
| `Tool Contexto { tipo: CONTEXTO_TECNICO_EXISTENTE, featureId }` | Arquitectura actual del sistema, componentes desplegados, decisiones técnicas históricas | Sub Arquitecto, Sub LT |
| `Tool GI { tipoArtefacto: GI_FINAL, featureId: * }` | GIs Finales de features anteriores relacionadas — patrones establecidos, ADRs ya resueltos | Sub LT, Sub Arquitecto |
| `Tool Contexto { tipo: SCHEMA_ACTUAL, featureId }` | Esquema de BD en producción: tablas, columnas, índices, relaciones, restricciones | Sub Datos |
| `Tool Contexto { tipo: CONTRATOS_API_VIGENTES, featureId }` | Contratos API actuales que la feature podría modificar; consumidores conocidos | Sub Integraciones |
| `Tool Contexto { tipo: METRICAS_BASELINE, featureId }` | Métricas de performance actuales (p95 real, TPS observado, uptime histórico) | Sub Performance, Sub Arquitecto (para NFRs) |

> Si alguna de estas fuentes no existe en MCP (feature relacionada nueva, contexto no registrado previamente), el Orquestador lo señala como ítem abierto en la primera tanda de preguntas para que el LT provea el contexto manualmente o confirme que no aplica.

---

### Comportamiento diferencial por worker

La siguiente tabla resume cómo cambia la producción de cada worker según el tipo de desarrollo. El detalle completo está en cada subsección de worker.

| Worker | Greenfield | Brownfield |
|---|---|---|
| **Sub Arquitecto** | Propone arquitectura libre desde el GI Borrador | Evalúa arquitectura existente; el status quo es siempre una alternativa en cada ADR; NFRs se anclan a baselines reales si existen |
| **Sub Funcional** | Verifica que la arquitectura propuesta cubre el GI Borrador | Además verifica que ningún flujo existente en producción regresiona |
| **Sub LT** | Aplica solo si hay patrones establecidos relevantes | Activo por defecto; documenta decisiones históricas y bloquea repetición de alternativas ya descartadas |
| **Sub Datos** | Define esquema nuevo; migraciones tipicamente aditivas | Parte del esquema actual; migraciones deben ser explícitamente no-destructivas o con ADR de breaking change; compatibilidad con datos existentes es criterio de bloqueo |
| **Sub Integraciones** | Define contratos nuevos | Contratos existentes son inviolables salvo ADR de versionado; debe listar consumidores conocidos de cada contrato modificado |
| **Sub Performance** | Estima carga proyectada; NFRs desde cero | Usa baselines reales de métricas actuales; define NFRs como delta sobre la línea base; detecta regresiones de performance |
| **Sub DevOps** | Define infraestructura nueva | Evalúa impacto sobre infraestructura desplegada; migración en caliente vs. corte; estrategia de rollback más crítica |
| **Sub Riesgos** | Analiza riesgos de la solución propuesta | Añade: riesgos de regresión en producción, riesgos de migración de datos, riesgos de compatibilidad de contratos |
| **Sub Deuda** | Identifica deuda nueva introducida | Además evalúa si la feature construye sobre deuda preexistente que la hace más urgente |

---

### Impacto en ADRs — Greenfield vs Brownfield

En **Greenfield**, el Sub Arquitecto produce ADRs con las alternativas técnicas que evaluó para la solución nueva.

En **Brownfield**, todo ADR debe considerar adicionalmente:
- **El status quo como alternativa explícita**: "no cambiar el componente existente" o "extender el componente existente con mínimas modificaciones" debe ser evaluado como una alternativa, con sus ventajas (menor riesgo de regresión, sin migración) y desventajas (deuda técnica, limitaciones funcionales).
- **Alternativas ya descartadas por el equipo**: el Sub LT identifica y documenta en el ADR si alguna alternativa fue evaluada en el pasado con resultado negativo, evitando re-evaluar lo que ya tiene resolución histórica.
- **Restricciones de compatibilidad**: si una alternativa implica breaking change en un contrato o esquema, debe declararse explícitamente con la estrategia de versionado o migración.

---

### Impacto en NFRs — Greenfield vs Brownfield

En **Greenfield**, los NFRs del Sub Arquitecto son proyecciones basadas en la arquitectura propuesta y estimaciones de carga del negocio.

En **Brownfield**, el Sub Arquitecto debe:
- Leer las métricas baseline del sistema actual (vía `METRICAS_BASELINE` en MCP) antes de proponer valores NFR
- Definir NFRs como **no-regresión mínima** respecto al baseline: el valor propuesto no puede ser peor que el actual bajo condiciones equivalentes
- Si se espera mejora, declararlo como NFR de mejora: `{ metrica: "p95_endpoint_X", valor: 180, unidad: "ms", contexto: "mejora desde baseline_actual=320ms" }`
- Si no hay baseline disponible en MCP, generar un ítem abierto en la primera tanda para que el LT provea o confirme el valor actual

---

### Criterio adicional del Sub Crítico para Brownfield

Cuando el tipo de desarrollo es Brownfield, el Sub Crítico agrega un criterio de completitud adicional que bloquea el cierre del loop:

| # | Criterio Brownfield | Propietario |
|---|---|---|
| 14 | Impacto sobre componentes existentes en producción documentado: cada componente modificado tiene estrategia de backward compatibility o ADR de breaking change con plan de versionado | Sub Arquitecto + Sub LT |

Este criterio no aplica en Greenfield y queda marcado automáticamente como `N/A` cuando el Orquestador clasifica la feature como Greenfield puro.

---

## Agentes

### Orquestador técnico

Coordinador del loop de definición técnica. No genera contenido técnico propio — su rol es gestionar el flujo entre workers, Sub Crítico e interrupts HITL.

**Responsabilidades:**
- Leer el GI Borrador completo desde MCP (`Tool GI { tipoArtefacto: GI_BORRADOR }`)
- **Evaluar el alcance técnico del GI Borrador** y determinar qué workers son relevantes antes de la primera ronda (ver sección _Evaluación de relevancia de workers_)
- Persistir el plan de activación en MCP para trazabilidad
- Despachar en paralelo únicamente los **workers activos** en cada ronda con el GI Borrador y el contexto acumulado
- Consolidar la síntesis técnica de aportes de cada ronda
- Invocar el Sub Crítico tras cada síntesis, pasándole el conjunto de workers activos para que sus criterios se ajusten al alcance real
- Gestionar el interrupt HITL tipo `TANDA_PREGUNTAS`: escribir preguntas, pausar el grafo, reanudar con `Command(resume=...)`
- Consolidar el GI Final cuando el Sub Crítico declara completitud: integra componentes técnicos, ADRs y NFRs
- Persistir el GI Final via `MCP Tool GI { tipoArtefacto: GI_FINAL }`
- Señalizar `GI_FINAL_PENDIENTE` via `HTTP POST /internal/features/{fid}/estado` con `X-Service-Token`
- Gestionar el interrupt HITL tipo `GI_REVISION`: presentar GI Final al LT, procesar ajustes o confirmación

---

## Evaluación de relevancia de workers

Antes de la primera ronda el Orquestador analiza el GI Borrador y produce un **plan de activación** que indica, para cada worker, si está `ACTIVO` o `EXCLUIDO` junto con la justificación. Este plan se persiste en MCP como parte del `CONTEXTO_SESION` para trazabilidad.

**Sub Arquitecto** y **Sub Funcional** son siempre activos — toda feature requiere definición de componentes técnicos y verificación de integridad funcional.

Los restantes 6 workers se activan según las condiciones de la tabla:

| Worker | Condición de activación |
|---|---|
| **Sub LT** | La feature involucra decisiones sobre componentes o tecnologías ya en producción, el Sub Arquitecto produce ADRs donde existen patrones o estándares del equipo ya establecidos, o hay restricciones organizacionales conocidas que deben considerarse en la definición técnica |
| **Sub Datos** | El GI Borrador define entidades de datos nuevas o modificadas, o la arquitectura propuesta implica cambios en el esquema de BD |
| **Sub Integraciones** | La feature expone o consume APIs, emite o consume eventos/colas, o tiene dependencias de integración con sistemas externos |
| **Sub Performance** | La feature tiene NFRs de latencia o throughput relevantes, o la arquitectura implica patrones de carga no triviales (cachés, workers asíncronos, procesamiento batch) |
| **Sub DevOps** | La feature introduce nuevos servicios, cambia la infraestructura existente, requiere nuevas variables de entorno o modifica el pipeline CI/CD |
| **Sub Riesgos** | La feature tiene superficies de ataque nuevas, maneja datos sensibles, introduce modos de fallo con impacto en otros servicios, o requiere definición de SLOs y observabilidad |
| **Sub Deuda** | La feature toma atajos de diseño conocidos, se construye sobre componentes con deuda técnica existente, o el Sub Arquitecto identifica compromisos deliberados en la solución propuesta |

> **Ejemplo:** una feature de ajuste visual de etiquetas de estado activa Sub Arquitecto (definición del componente de presentación) y Sub Funcional (verificación de reglas de negocio). Sub LT, Sub Datos, Sub Integraciones, Sub Performance, Sub DevOps, Sub Riesgos y Sub Deuda quedan `EXCLUIDO` con justificación explícita en el plan de activación.

> **Reclasificación durante el loop:** si en una ronda posterior el Orquestador, el Sub Arquitecto o el Sub Crítico detectan que el alcance técnico real exige una perspectiva inicialmente excluida, el Orquestador **reactiva** al worker correspondiente, actualiza el plan de activación en MCP y lo incorpora a la siguiente ronda.

---

### Workers IA — ejecución paralela

Solo los workers con estado `ACTIVO` en el plan de activación corren en cada ronda. Cada worker activo lee el **GI Borrador y el contexto acumulado completo** desde MCP antes de analizar y produce aportes técnicos exclusivos desde su perspectiva.

**Principio de exclusividad:** ningún worker repite el trabajo de otro. Si el Sub Crítico detecta ítems abiertos, solo los workers propietarios de esos ítems vuelven a correr en la siguiente ronda — los workers sin brechas no se ejecutan de nuevo.

**Workers excluidos:** sus criterios de completitud correspondientes se marcan automáticamente como `N/A` en el Sub Crítico. No bloquean el cierre del loop.

#### Sub Arquitecto

**Activación:** siempre activo.

Perspectiva: arquitectura técnica de la solución.

**Acciones exclusivas:**
- Definir los **componentes técnicos** que la feature requiere: nombre, tipo (servicio, módulo, librería, capa), responsabilidad exclusiva de cada componente
- Seleccionar patrones de diseño y tecnologías específicas con justificación técnica
- Producir **ADRs** (Architecture Decision Records) para cada decisión arquitectural significativa:
  - Mínimo 2 alternativas evaluadas por ADR
  - Tradeoffs explícitos de cada alternativa (ventajas, desventajas, riesgos)
  - Decisión tomada con justificación basada en los tradeoffs
- Generar **NFRs con valores numéricos** — estos son de su responsabilidad exclusiva:
  - `LATENCIA`: valor de p95 en milisegundos (ej: `p95 < 300ms`)
  - `DISPONIBILIDAD`: porcentaje de uptime (ej: `99.9%`)
  - `THROUGHPUT`: transacciones por segundo esperadas (ej: `TPS_max = 150`)
  - `SEGURIDAD`: umbrales específicos (ej: `tiempo_max_token_expiry = 3600s`, `intentos_max_login = 5`)
- Identificar interfaces entre componentes y sus contratos de comunicación

> **Comportamiento Brownfield:** antes de proponer componentes, el Sub Arquitecto lee el `CONTEXTO_TECNICO_EXISTENTE` y los GIs Finales de features anteriores desde MCP. Cada ADR incluye el **status quo** como alternativa evaluada. Los NFRs se anclan al `METRICAS_BASELINE` disponible — si existe, el valor propuesto debe ser igual o mejor que el baseline actual; si no existe, genera un ítem abierto para el LT.

> **Invariante de NFRs:** todo NFR producido por el Sub Arquitecto **debe tener un valor numérico concreto** — no se aceptan valores como "alto", "rápido" o "suficiente". Si no puede determinarse el valor con certeza, debe declararse como supuesto con el valor asumido y la justificación.

#### Sub Funcional

**Activación:** siempre activo.

Perspectiva: integridad funcional durante la definición técnica.

**Acciones exclusivas:**
- Verificar que ninguna decisión técnica del Sub Arquitecto contradice o invalida reglas de negocio del GI Borrador
- Confirmar que todos los criterios de aceptación preliminares del GI Borrador siguen siendo alcanzables con la arquitectura propuesta
- Detectar brechas: casos de uso del GI Borrador que no tienen cobertura técnica en los componentes propuestos
- Señalar si algún componente técnico propuesto introduce comportamiento que no estaba en el GI Borrador (expansión de alcance)

> **Comportamiento Brownfield:** además de las acciones anteriores, el Sub Funcional verifica que ningún flujo ya existente en producción regresiona con la solución propuesta. Para ello lee el historial de casos de uso del GI Borrador junto con los GIs Finales de features en producción que compartan componentes.

#### Sub Datos

**Activación:** el GI Borrador define entidades de datos nuevas o modificadas, o la arquitectura propuesta implica cambios en el esquema de BD.

Perspectiva: modelo de datos técnico y persistencia.

**Acciones exclusivas:**
- Definir los cambios de esquema de base de datos requeridos: tablas nuevas, columnas nuevas, relaciones, restricciones de integridad
- Especificar scripts de migración a nivel conceptual: qué migración se requiere, en qué orden, si es destructiva o aditiva
- Identificar índices necesarios para soportar los patrones de acceso proyectados
- Detectar incompatibilidades entre el esquema propuesto y los datos existentes
- Evaluar estrategias de compatibilidad hacia atrás para cambios en entidades existentes

> **Comportamiento Brownfield:** el Sub Datos **parte del esquema actual** (`SCHEMA_ACTUAL` en MCP) como base de trabajo — no describe el estado final del esquema sino el delta. Las migraciones deben ser explícitamente **aditivas** (nuevas columnas nullable, nuevas tablas) o, si son destructivas o transformacionales, deben ir acompañadas de un ADR de breaking change con plan de rollback y ventana de migración. La compatibilidad con datos existentes es criterio de bloqueo: ninguna migración puede dejar datos en estado inconsistente.

#### Sub Integraciones

**Activación:** la feature expone o consume APIs, emite o consume eventos/colas, o tiene dependencias de integración con sistemas externos.

Perspectiva: contratos de integración y compatibilidad.

**Acciones exclusivas:**
- Definir los contratos de API para los endpoints que la feature expone o consume: método, path, request schema, response schema, códigos de error
- Especificar los esquemas de mensajes de eventos o colas si la feature los usa o produce
- Verificar retrocompatibilidad: si un contrato existente debe cambiar, definir la estrategia de versionado
- Identificar integraciones con sistemas externos y sus protocolos de comunicación específicos

> **Comportamiento Brownfield:** los contratos API y de mensajería existentes (`CONTRATOS_API_VIGENTES` en MCP) son **inviolables** salvo ADR explícito de versionado. Para cada contrato modificado, el Sub Integraciones debe listar los consumidores conocidos y la estrategia de compatibilidad: versión paralela, deprecation period, o breaking change coordinado. Ningún contrato existente puede cambiar sin estrategia documentada.

#### Sub Performance

**Activación:** la feature tiene NFRs de latencia o throughput relevantes, o la arquitectura implica patrones de carga no triviales (cachés, workers asíncronos, procesamiento batch).

Perspectiva: rendimiento y escalabilidad.

**Acciones exclusivas:**
- Estimar la carga proyectada: volumen de requests, tamaño de datos procesados, concurrencia esperada
- Identificar cuellos de botella potenciales en la arquitectura propuesta
- Proponer estrategias de caché: qué se cachea, dónde (memoria, Redis, CDN), por cuánto tiempo, cuándo se invalida
- Detectar queries o patrones de acceso a datos que podrían ser lentos bajo carga
- Validar que los NFRs de latencia y throughput propuestos por el Sub Arquitecto son alcanzables con la arquitectura definida

> **Comportamiento Brownfield:** el Sub Performance lee el `METRICAS_BASELINE` desde MCP (métricas reales actuales: p95 observado, TPS histórico, uptime). Los NFRs propuestos por el Sub Arquitecto se validan como **no-regresión**: si el NFR propuesto es peor que el baseline, se genera un ítem abierto. Si el baseline no existe en MCP, se genera un ítem abierto para que el LT provea los valores actuales antes de continuar.

#### Sub DevOps

**Activación:** la feature introduce nuevos servicios, cambia la infraestructura existente, requiere nuevas variables de entorno o modifica el pipeline CI/CD.

Perspectiva: despliegue, infraestructura y operaciones.

**Acciones exclusivas:**
- Identificar el impacto en la infraestructura existente: nuevos servicios, cambios en servicios existentes, nuevas dependencias de infraestructura
- Definir variables de entorno nuevas o modificadas requeridas por la feature
- Especificar los cambios en el pipeline CI/CD si los hay
- Describir la estrategia de despliegue: rolling update, blue/green, canary, flag de feature
- Definir el plan de rollback en caso de fallo del despliegue
- Evaluar la escalabilidad: si la feature requiere autoescalado, qué métricas lo disparan

> **Comportamiento Brownfield:** el Sub DevOps evalúa el impacto sobre la infraestructura **ya desplegada** — no solo la nueva. Debe definir si el despliegue es una **migración en caliente** (sin corte de servicio) o requiere ventana de mantenimiento, con justificación. La estrategia de rollback es más crítica: debe describir el estado del sistema tras un rollback incluyendo cómo revertir las migraciones de BD si las hay.

#### Sub Riesgos

**Activación:** la feature tiene superficies de ataque nuevas, maneja datos sensibles, introduce modos de fallo con impacto en otros servicios, o requiere definición de SLOs y observabilidad.

Perspectiva: riesgos técnicos, seguridad y observabilidad.

**Acciones exclusivas:**
- Identificar implicaciones de seguridad: superficies de ataque nuevas, requerimientos de autenticación/autorización, manejo de datos sensibles
- Detectar modos de fallo posibles: qué puede fallar, qué impacto tiene, si hay cascading failures
- Evaluar la testabilidad de la solución: componentes difíciles de testear, necesidad de mocks o stubs
- Especificar los requisitos de observabilidad: logs estructurados necesarios, métricas a instrumentar, trazas distribuidas, alertas
- Definir los SLOs de observabilidad: qué señales indican que la feature está operando correctamente

> **Comportamiento Brownfield:** además de los riesgos de la solución nueva, el Sub Riesgos analiza específicamente: riesgos de **regresión** en comportamiento existente, riesgos de **migración de datos** (pérdida, corrupción, inconsistencia temporal), y riesgos de **incompatibilidad de contratos** para consumidores actuales. Los modos de fallo de componentes existentes modificados deben describirse explícitamente.

#### Sub Deuda

**Activación:** la feature toma atajos de diseño conocidos, se construye sobre componentes con deuda técnica existente, o el Sub Arquitecto identifica compromisos deliberados en la solución propuesta.

Perspectiva: deuda técnica introducida y pendiente.

**Acciones exclusivas:**
- Identificar atajos de diseño que la implementación propuesta introduce (deuda deliberada)
- Para cada ítem de deuda: describir el atajo, el riesgo acumulado si no se atiende, la urgencia de resolución
- Señalar refactorizaciones pendientes en el código existente que la nueva feature hace más urgentes
- Detectar si la feature se construye sobre componentes ya identificados como deuda técnica crítica
- Proponer owners y plazos para los ítems de deuda introducidos (para cumplir el ítem DSR #4)

> **Comportamiento Brownfield:** el Sub Deuda evalúa además si la feature **construye sobre componentes con deuda técnica preexistente** ya documentada en MCP. Si es así, la nueva feature puede hacer más urgente la resolución de esa deuda — el Sub Deuda escala la urgencia del ítem existente y lo vincula al alcance de esta feature.

#### Sub LT

**Activación:** la feature involucra decisiones sobre componentes o tecnologías ya en producción, el Sub Arquitecto produce ADRs donde existen patrones o estándares del equipo ya establecidos, o hay restricciones organizacionales conocidas que deben considerarse.

Perspectiva: conocimiento técnico acumulado del Líder Técnico — patrones establecidos, restricciones del equipo y contexto del sistema existente.

**Propósito:** reducir la cantidad de interrupts HITL resolviendo autónomamente las preguntas técnicas que el LT respondería de forma predecible basándose en decisiones ya tomadas, estándares del equipo y conocimiento del sistema actual. No toma decisiones nuevas — aplica y documenta el contexto técnico preexistente.

**Acciones exclusivas:**
- Identificar **decisiones arquitecturales ya tomadas** en el proyecto o equipo que son relevantes para los ADRs propuestos por el Sub Arquitecto: patrones de diseño establecidos, frameworks elegidos, convenciones de naming, estándares de testing
- Señalar cuando una alternativa de un ADR **ya fue evaluada y descartada** anteriormente por el equipo, con la justificación histórica
- Documentar **restricciones organizacionales no negociables** que condicionan las decisiones técnicas: herramientas aprobadas, plataformas de despliegue obligatorias, estándares de seguridad corporativos, licencias permitidas
- Validar la **factibilidad desde la perspectiva del equipo**: si la solución propuesta requiere competencias o herramientas que el equipo no domina actualmente
- Identificar **patrones ya implementados en el sistema** que la feature debería reutilizar en lugar de reinventar (evitar inconsistencias de diseño)
- Detectar cuando un ADR propone algo que **contradice una decisión técnica de otro equipo** que también usa el sistema compartido
- Descartar explícitamente si no hay contexto previo relevante: "No se identifican patrones establecidos ni restricciones organizacionales que condicionen las decisiones técnicas de esta feature. Justificación: [razón]."

> **Comportamiento Brownfield:** el Sub LT es **ACTIVO por defecto** en Brownfield. Lee los GIs Finales de features anteriores relacionadas desde MCP para identificar patrones ya establecidos. Señala explícitamente las alternativas de cada ADR que **ya fueron evaluadas y descartadas** por el equipo, con la justificación histórica, evitando que el Sub Arquitecto re-proponga soluciones ya resueltas. Este worker es la memoria técnica del sistema en el contexto Brownfield.

---

### Sub Crítico

Actor de control de calidad del loop. **No genera contenido técnico** — su único rol es evaluar si el contexto técnico acumulado es suficiente para producir un GI Final completo y sin TBDs.

**Responsabilidades:**
- Revisar el contexto acumulado **total** (no solo la última ronda) tras cada síntesis
- Producir una lista explícita de ítems: **cerrados** vs. **abiertos** con la brecha específica
- Escalar ítems que no han tenido progreso en `N` rondas consecutivas (parámetro configurable `MAX_RONDAS_SIN_PROGRESO`)
- Generar preguntas técnicas dirigidas **solo a los ítems abiertos** para el LT
- Declarar completitud y proponer cierre cuando todos los ítems están cerrados
- **Bloquear el cierre mientras exista al menos un ítem abierto**

**Criterios de completitud del GI Final** — todos los criterios de workers **activos** deben estar cerrados para proponer cierre. Los criterios de workers `EXCLUIDO` se marcan automáticamente como `N/A` y no bloquean el cierre:

| # | Criterio | Propietario | Estado si excluido |
|---|---|---|---|
| 1 | Todos los componentes técnicos definidos con responsabilidades explícitas | Sub Arquitecto | — (siempre activo) |
| 2 | Al menos un ADR por cada decisión arquitectural significativa, con mínimo 2 alternativas y tradeoffs explícitos | Sub Arquitecto | — (siempre activo) |
| 3 | NFRs definidos con valores numéricos para latencia, disponibilidad, throughput y seguridad | Sub Arquitecto | — (siempre activo) |
| 4 | Ninguna regla de negocio del GI Borrador contradecida o sin cobertura técnica | Sub Funcional | — (siempre activo) |
| 5 | Esquema de BD especificado: tablas, columnas, relaciones, índices y estrategia de migración | Sub Datos | `N/A` |
| 6 | Contratos de API e integración definidos con schemas de request/response | Sub Integraciones | `N/A` |
| 7 | Cuellos de botella identificados y estrategia de caché definida | Sub Performance | `N/A` |
| 8 | Impacto en infraestructura, variables de entorno y estrategia de despliegue especificados | Sub DevOps | `N/A` |
| 9 | Implicaciones de seguridad, modos de fallo y requisitos de observabilidad definidos | Sub Riesgos | `N/A` |
| 10 | Ítems de deuda técnica introducida con owner y plazo asignados (o explícitamente declarados como cero deuda) | Sub Deuda | `N/A` |
| 11 | Patrones y estándares del equipo aplicados; restricciones organizacionales documentadas o explícitamente descartadas | Sub LT | `N/A` |
| 12 | Sin TBDs sin responsable y sin plazo en ninguna sección del GI | — | — |
| 13 | Sin preguntas del LT de rondas anteriores sin respuesta | — | — |
| 14 | *(Solo Brownfield)* Impacto sobre componentes en producción documentado: cada componente modificado tiene estrategia de backward compatibility o ADR de breaking change con plan de versionado | Sub Arquitecto + Sub LT | `N/A` en Greenfield |

---

## Loop de definición técnica — flujo detallado

```
Orquestador lee GI Borrador completo via MCP Tool GI
  │
  ▼
Orquestador evalúa alcance técnico del GI Borrador
  Determina plan de activación: qué workers son ACTIVO vs. EXCLUIDO
  Persiste plan de activación en MCP (CONTEXTO_SESION)
  │
  ▼
[RONDA N]
  Orquestador despacha en paralelo solo los workers ACTIVOS
  (en rondas sucesivas: solo los ACTIVOS con ítems abiertos)
  │
  ▼
  Cada worker lee GI Borrador + contexto acumulado via MCP Tool Contexto
  Genera aportes técnicos exclusivos desde su perspectiva
  │
  ▼
  Orquestador consolida síntesis técnica de la ronda
  Persiste síntesis via MCP Tool Contexto (UPSERT CONTEXTO_SESION)
  │
  ▼
  Sub Crítico evalúa completitud del contexto técnico TOTAL acumulado
  (solo criterios de workers ACTIVOS; criterios de EXCLUIDOS son N/A)
  │
  ├── ítems técnicos abiertos detectados
  │     │
  │     ▼
  │   Sub Crítico genera preguntas técnicas dirigidas a ítems abiertos
  │   Orquestador persiste preguntas via MCP Tool Sesión (POST TANDA_PREGUNTAS)
  │   Orquestador escribe InterruptHITL tipo TANDA_PREGUNTAS via MCP
  │     │
  │     ▼
  │   ⏸ PAUSA — portal S5 muestra preguntas técnicas al LT
  │     │
  │     ▼
  │   LT responde preguntas en portal S5
  │   POST /features/{fid}/hitl/responder
  │     │
  │     ▼
  │   API persiste RespuestaHumano via MCP Tool Sesión
  │   API marca InterruptHITL RESPONDIDO
  │   API add_task(reanudar_grafo_2)
  │   LangGraph ainvoke(Command(resume=...))
  │     │
  │     ▼
  │   Orquestador incorpora respuestas al contexto acumulado
  │   └──► nueva RONDA N+1
  │
  └── todo cerrado — Sub Crítico propone cierre
        │
        ▼
      Orquestador consolida GI Final:
        — ComponentesTecnicos[] con responsabilidades
        — ADRs[] con mínimo 2 alternativas + tradeoffs
        — NFRs[] con valores numéricos (metrica, valor, unidad, tipo)
        — Descripción funcional revisada técnicamente
      Persistir via MCP Tool GI { tipoArtefacto: GI_FINAL }
        │
        ▼
      Orquestador señaliza GI_FINAL_PENDIENTE:
      HTTP POST /internal/features/{fid}/estado { GI_FINAL_PENDIENTE }
      Header: X-Service-Token (NO JWT de usuario)
      API actualiza estadoFlujo=GI_FINAL_PENDIENTE en BD
        │
        ▼
      Orquestador escribe InterruptHITL tipo GI_REVISION via MCP
        │
        ▼
      ⏸ PAUSA — portal S6 muestra GI Final completo al LT para revisión
        │
        ▼
      LT revisa GI Final (incluyendo NFRs con valores numéricos y ADRs)
        │
        ├── LT solicita ajustes
        │     POST /features/{fid}/hitl/responder { ajustes con comentarios por sección }
        │     API marca InterruptHITL RESPONDIDO
        │     API reanuda Grafo 2 via ainvoke(Command(resume=ajustes))
        │     Orquestador despacha workers afectados por los ajustes
        │     └──► nueva RONDA con solo los workers de secciones ajustadas
        │
        └── LT conforme
              POST /features/{fid}/hitl/responder { conforme: true }
              Grafo marca InterruptHITL PROCESADO y termina
              │
              ▼
            LT completa DSR checklist en portal S6 (6 ítems bloqueantes)
            PATCH /features/{fid}/estado { REQ_TECNICOS_APROBADOS, dsr_checklist }
              │
              ▼
            API valida DSR checklist — si algún ítem es false: HTTP 422 con item_fallido
            Si todos en true: UPDATE estadoFlujo=REQ_TECNICOS_APROBADOS
```

---

## Interrupt HITL — canal completo de mensajes

### Tipo 1: TANDA_PREGUNTAS (loop técnico)

```
Sub Crítico propone preguntas técnicas → Orquestador escribe InterruptHITL en MCP
    │
    ▼
MCP persiste InterruptHITL { tipo: TANDA_PREGUNTAS, grafo: GRAFO_2, estado: ESPERANDO_RESPUESTA }
    │
    ▼
MCP emite SSE → /mcp/sse/interrupts { interruptId, tipo, payload }
    │
    ▼
API Backend hace relay → SSE /features/{fid}/hitl/stream
    │
    ▼
Portal S5 muestra preguntas técnicas al LT agrupadas por sub-agente propietario
    │
    ▼  (LT responde)
Portal → POST /features/{fid}/hitl/responder { interruptId, respuestas }
    │
    ▼
API marca InterruptHITL RESPONDIDO en MCP
    │
    ▼
API persiste RespuestaHumano via MCP Tool Sesión
    │
    ▼
API add_task(reanudar_grafo_2, thread_id=featureId, interruptId, respuestas)
    │
    ▼
LangGraph ainvoke(Command(resume={interruptId: respuestas}), config={thread_id: featureId})
    │
    ▼
Orquestador continúa desde el punto de pausa con respuestas incorporadas
API marca InterruptHITL PROCESADO en MCP
```

### Tipo 2: GI_REVISION (revisión final del GI)

```
Orquestador consolida GI Final → señaliza GI_FINAL_PENDIENTE via /internal/ → escribe InterruptHITL en MCP
    │
    ▼
MCP persiste InterruptHITL { tipo: GI_REVISION, grafo: GRAFO_2, estado: ESPERANDO_RESPUESTA }
    │
    ▼
MCP emite SSE → portal S6 notificado
    │
    ▼
Portal S6 muestra GI Final completo al LT (incluye NFRs con valores numéricos, ADRs, componentes)
    │
    ▼  (LT responde)
Portal → POST /features/{fid}/hitl/responder { interruptId, conforme: bool, ajustes?: secciones[] }
    │
    ├── conforme: true
    │   API marca InterruptHITL PROCESADO
    │   Grafo termina → LT procede con DSR checklist en portal
    │
    └── conforme: false (con ajustes)
        API marca InterruptHITL RESPONDIDO
        API reanuda Grafo 2 con los ajustes
        Orquestador despacha workers de las secciones indicadas
        → nueva ronda → nueva consolidación → nuevo GI_REVISION interrupt
```

**Tipos de respuesta del LT:**

| Situación | Acción del LT | Efecto |
|---|---|---|
| Tanda de preguntas técnicas activa | Responde cada pregunta técnica de la tanda | Grafo reanuda; workers propietarios de ítems abiertos re-ejecutan en nueva ronda |
| GI Final para revisión (GI_REVISION) | Aprueba el GI Final | Grafo termina; LT completa DSR checklist en portal; `PATCH REQ_TECNICOS_APROBADOS` |
| GI Final para revisión (GI_REVISION) | Solicita ajustes con comentarios por sección | Grafo reanuda; workers de las secciones ajustadas re-ejecutan; nuevo GI_REVISION |

---

## Estructura del GI Final

El GI Final es el artefacto central producido por el Grafo 2. Extiende el GI Borrador con la capa técnica completa.

**Artefacto producido** — guardado en MCP con `tipoArtefacto: GI_FINAL`:

```json
{
  "featureId": "string",
  "version": "FINAL",
  "descripcionFuncional": "string — heredada y revisada técnicamente del GI Borrador",
  "componentesTecnicos": [
    {
      "id": "string",
      "nombre": "string",
      "tipo": "SERVICIO | MODULO | LIBRERIA | CAPA | WORKER | JOB",
      "responsabilidad": "string — acción exclusiva de este componente",
      "tecnologias": ["string"],
      "interfacesExpuestas": [
        { "nombre": "string", "tipo": "REST | EVENTO | COLA | RPC", "descripcion": "string" }
      ]
    }
  ],
  "adrs": [
    {
      "id": "string",
      "titulo": "string",
      "contexto": "string — por qué esta decisión era necesaria",
      "alternativas": [
        {
          "nombre": "string",
          "descripcion": "string",
          "ventajas": ["string"],
          "desventajas": ["string"],
          "riesgos": ["string"]
        }
      ],
      "decisionTomada": "string — nombre de la alternativa elegida",
      "justificacion": "string — basada en los tradeoffs evaluados",
      "consecuencias": "string — impacto esperado de esta decisión"
    }
  ],
  "nfrs": [
    {
      "id": "string",
      "metrica": "string — ej: p95_latencia_endpoint_busqueda",
      "valor": "number",
      "unidad": "string — ej: ms, %, TPS, s",
      "tipo": "LATENCIA | DISPONIBILIDAD | THROUGHPUT | SEGURIDAD",
      "contexto": "string — condición bajo la cual aplica el valor"
    }
  ],
  "esquemaDatos": {
    "tablasNuevas": [
      { "nombre": "string", "descripcion": "string", "camposClave": ["string"] }
    ],
    "tablasModificadas": [
      { "nombre": "string", "cambios": ["string"] }
    ],
    "migraciones": [
      { "descripcion": "string", "tipo": "ADITIVA | DESTRUCTIVA | TRANSFORMACION", "orden": "number" }
    ]
  },
  "contratosIntegracion": [
    {
      "nombre": "string",
      "tipo": "REST | EVENTO | COLA",
      "version": "string",
      "cambio": "NUEVO | MODIFICADO | SIN_CAMBIO",
      "descripcion": "string"
    }
  ],
  "estrategiaDespliegue": {
    "tipo": "ROLLING | BLUE_GREEN | CANARY | FEATURE_FLAG",
    "rollbackPlan": "string",
    "variablesEntorno": ["string"],
    "cambiosInfra": ["string"]
  },
  "observabilidad": {
    "logs": ["string — descripción de los logs estructurados requeridos"],
    "metricas": ["string — métricas a instrumentar"],
    "alertas": ["string — condiciones de alerta"],
    "slos": ["string — definición de SLOs"]
  },
  "deudaTecnica": [
    {
      "descripcion": "string",
      "urgencia": "CRITICA | ALTA | MEDIA | BAJA",
      "owner": "string",
      "plazo": "string — sprint o fecha estimada"
    }
  ],
  "itemsAbiertos": []
}
```

> **Invariante:** cuando el Grafo 2 consolida el GI Final, `itemsAbiertos` **debe estar vacío** y `nfrs` **no puede tener ningún valor no numérico**. Si alguno de estos invariantes no se cumple al momento de consolidar, es un error del grafo.

---

## DSR Checklist

El DSR (Definition of Specification Ready) es el mecanismo que bloquea la transición `GI_FINAL_PENDIENTE → REQ_TECNICOS_APROBADOS`. El LT lo completa en el portal (pantalla S6) después de revisar y aprobar el GI Final.

**Los 6 ítems son todos bloqueantes** — todos deben ser `true` para que el API acepte la transición. Si alguno es `false`, el API responde HTTP 422 con el `item_fallido` identificado.

| # | Ítem DSR | Lo verifica |
|---|---|---|
| 1 | GI Final completo con NFRs con valores numéricos (p95, uptime %, TPS, seguridad) | LT — revisión manual del GI |
| 2 | ADRs con mínimo 2 alternativas y tradeoffs explícitos por ADR | LT — revisión manual del GI |
| 3 | ComponentesTécnicos definidos con responsabilidades explícitas | LT — revisión manual del GI |
| 4 | Sin TBDs sin responsable y sin plazo asignado en ninguna sección | LT — revisión manual del GI |
| 5 | Sesión de elicitación del Grafo 1 formalmente cerrada | API — verifica `sesionelicitacion.estadoSesion = CERRADA` |
| 6 | Sub Crítico del Grafo 2 aprobó el cierre del loop técnico | API — verifica estado del Sub Crítico en el grafo |

**Payload del PATCH:**

```
PATCH /features/{id}/estado
{
  "estado": "REQ_TECNICOS_APROBADOS",
  "dsr_checklist": {
    "gi_final_con_nfrs_numericos": bool,
    "adrs_con_tradeoffs": bool,
    "componentes_con_responsabilidades": bool,
    "sin_tbds_sin_responsable": bool,
    "sesion_elicitacion_cerrada": bool,
    "sub_critico_grafo2_aprobo": bool
  }
}
```

**Respuesta de error (HTTP 422):**

```json
{
  "detail": "DSR checklist incompleto",
  "item_fallido": "nombre_del_item_false"
}
```

---

## Operaciones MCP

| Tool MCP | Operación | Momento |
|---|---|---|
| **Tool GI** | `GET GI_BORRADOR` — lee el GI Borrador completo | Al inicio del grafo |
| **Tool GI** | `POST GI_FINAL` — consolida y persiste el GI Final (incluye `nfrs[]`, `adrs[]`, `componentesTecnicos[]`) | Al declarar completitud total |
| **Tool Contexto** | `UPSERT CONTEXTO_SESION` — persiste plan de activación de workers | Antes de la primera ronda |
| **Tool Contexto** | `UPSERT CONTEXTO_SESION` — persiste contexto acumulado de cada ronda | Tras cada síntesis de ronda |
| **Tool Sesión** | `POST SESION_TECNICA` — registra apertura de sesión técnica | Al iniciar el loop |
| **Tool Sesión** | `POST TANDA_PREGUNTAS` — escribe la tanda de preguntas técnicas generada por Sub Crítico | Antes de cada interrupt TANDA_PREGUNTAS |
| **Tool Sesión** | `POST RESPUESTA_HUMANO` — escribe las respuestas técnicas del LT | Tras reanudar el grafo |
| **Tool InterruptHITL** | `POST TANDA_PREGUNTAS` (estado `ESPERANDO_RESPUESTA`) — emite SSE al portal | Al generar cada tanda técnica |
| **Tool InterruptHITL** | `POST GI_REVISION` (estado `ESPERANDO_RESPUESTA`) — emite SSE al portal con GI Final | Al consolidar GI Final |
| **Tool InterruptHITL** | `GET` — lee respuesta del LT | Al reanudar tras cada interrupt |
| **Tool InterruptHITL** | `PUT RESPONDIDO` — marca el interrupt como respondido | Tras leer la respuesta en API |
| **Tool InterruptHITL** | `PUT PROCESADO` — marca el interrupt como procesado | Tras incorporar respuesta en el grafo |

**Gobierno ACL — tipos permitidos para Grafo 2:**

| Tipo de artefacto | Permitido |
|---|---|
| `GI_FINAL` | ✓ Grafo 2 — GI Final con NFRs, ADRs y componentes |
| `COMPONENTE_TECNICO` | ✓ Grafo 2 |
| `ADR` | ✓ Grafo 2 |
| `NFR` | ✓ Grafo 2 |
| `SESION_TECNICA` | ✓ Grafo 2 |
| `TANDA_PREGUNTAS` | ✓ Grafo 2 |
| `RESPUESTA_HUMANO` | ✓ Grafo 2 |
| `InterruptHITL` tipos: `TANDA_PREGUNTAS`, `GI_REVISION` | ✓ Grafo 2 |
| `GI_BORRADOR`, `SE_DIAG`, `SE_COMP` | ✓ Grafo 2 — solo lectura |
| `PLAN_DESARROLLO`, `HISTORIA_USUARIO` | ✗ Rechazado — exclusivo de Grafo 3 |
| `PRD` | ✗ Rechazado — exclusivo de Grafo 4 |

---

## Operaciones API Backend

| Endpoint | Quién lo llama | Qué hace |
|---|---|---|
| `PATCH /features/{fid}/estado` | Portal (LT) | Transición `DEFINIENDO_REQ_TECNICOS`; dispara Grafo 2 via BackgroundTasks |
| `GET /features/{fid}/hitl/stream` | Portal (SSE) | Relay de SSE para interrupts `TANDA_PREGUNTAS` y `GI_REVISION` del Grafo 2 |
| `POST /features/{fid}/hitl/responder` | Portal (LT) | Entrega respuesta del LT (preguntas técnicas o revisión del GI); API reanuda el grafo |
| `POST /internal/features/{fid}/estado` | Grafo 2 (service token) | Transición `GI_FINAL_PENDIENTE`; solo acepta `X-Service-Token` — rechaza JWT de usuario |
| `PATCH /features/{fid}/estado` | Portal (LT) | Transición `REQ_TECNICOS_APROBADOS` con `dsr_checklist`; retorna 422 si algún ítem es false |
| `GET /features/{fid}/gi` | Portal | Sirve el GI Final en pantalla S5 y S6; respuesta incluye `nfrs[]`, `adrs[]`, `componentesTecnicos[]` |

---

## Operaciones SQL (vía API Backend)

Los agentes **nunca acceden a PostgreSQL directamente** — toda escritura es vía MCP.

| Operación | Cuándo |
|---|---|
| `UPDATE feature SET estadoFlujo=DEFINIENDO_REQ_TECNICOS` | Al recibir `PATCH /features/{fid}/estado` del portal (LT) |
| `INSERT sesion_tecnica(featureId, tipo=DEFINICION_TECNICA, estadoSesion=ACTIVA)` | Al iniciar el loop técnico (ejecutado por API al lanzar el grafo) |
| `INSERT tandapreguntas(sesionId, ronda, preguntas, tipo=TECNICA)` | Al persistir cada tanda técnica via MCP Tool Sesión |
| `INSERT respuestahumano(tandaId, respuestas)` | Al persistir respuestas del LT via MCP Tool Sesión |
| `UPDATE feature SET estadoFlujo=GI_FINAL_PENDIENTE` | Al recibir `POST /internal/features/{fid}/estado` del grafo con service token |
| `UPDATE feature SET estadoFlujo=REQ_TECNICOS_APROBADOS` | Al recibir `PATCH /features/{fid}/estado` del portal con `dsr_checklist` completo |
| `UPDATE sesion_tecnica SET estadoSesion=CERRADA` | En la misma transacción que `REQ_TECNICOS_APROBADOS` |

---

## Pantallas del portal

### S5 · DEFINIENDO_REQ_TECNICOS (Frame `HIyB0`)

Panel de trabajo activo durante el loop de definición técnica. El LT interactúa con el grafo en tiempo real.

| Zona | Contenido |
|---|---|
| **Panel central — chat técnico** | Tanda de preguntas técnicas activa agrupada por sub-agente propietario; historial de rondas anteriores; indicador de ronda actual |
| **Panel derecho — GI en construcción** | Vista en tiempo real del GI con secciones técnicas en construcción: componentes, ADRs, NFRs |
| **Tabs de detalle** | Tab Componentes · Tab ADRs · Tab NFRs — detalle de cada sección por separado |
| **Indicador de sub-agentes** | Barra de estado con qué workers están activos en la ronda actual |

#### Tabs de S5 (variantes a y=1000, 2000, 3000)

| Frame | Tab | Contenido |
|---|---|---|
| `0KMZm` (y=1000) | Componentes | Lista de componentes técnicos con responsabilidades y tecnologías en construcción |
| `ycr3N` (y=2000) | ADRs | Tabla de ADRs: título, alternativas evaluadas, decisión tomada |
| `euJ0A` (y=3000) | NFRs | Tabla de NFRs: métrica, valor numérico, unidad, tipo |

### S6 · GI_FINAL_PENDIENTE (Frame `vT7t7`)

Pantalla de revisión final del GI. El estado `GI_FINAL_PENDIENTE` fue establecido por el propio grafo — el LT llega aquí para revisar y aprobar.

| Zona | Contenido |
|---|---|
| **GI Final completo** | Documento completo en modo revisión: componentes, ADRs con tradeoffs visibles, NFRs con valores numéricos |
| **DSR Checklist** | 6 ítems con checkboxes — todos bloqueantes; indicador visual de ítems pendientes |
| **Zona de acción** | Botón "Aprobar GI Final" (requiere todos los ítems DSR en verde) · Botón "Solicitar ajustes" |

#### Tabs de S6

| Frame | Tab | Contenido |
|---|---|---|
| `OhdfV` (y=1000) | NFRs | Vista de todos los NFRs con estado `CONFIRMADO` |
| `bKHEs` (y=2000) | DSR Modal | Modal con detalle de cada ítem DSR y su estado de validación |

### S7 · REQ_TECNICOS_APROBADOS (Frame `fwZNY`)

Vista de confirmación de aprobación. El LT completó el DSR y el portal transicionó el estado.

| Zona | Contenido |
|---|---|
| **GI Final** | Vista de solo lectura del GI Final aprobado con DSR en verde |
| **Zona de acción** | Botón prominente "Generar Historias de Usuario" — visible solo para el PO; inicia Grafo 3 |

---

## Salida y contrato hacia Grafo 3

Al terminar, el Grafo 2 deja disponibles en MCP y PostgreSQL:

| Artefacto | Ubicación | Contenido |
|---|---|---|
| GI Final | MCP (`GI_FINAL`) | Documento completo: descripción funcional revisada, componentes técnicos, ADRs con tradeoffs, NFRs con valores numéricos, esquema de datos, contratos de integración, estrategia de despliegue, observabilidad, deuda técnica |
| Sesión técnica | PostgreSQL via MCP (`SESION_TECNICA`) | Registro de la sesión con `estadoSesion=CERRADA` |
| Tandas y respuestas técnicas | PostgreSQL via MCP (`TANDA_PREGUNTAS`, `RESPUESTA_HUMANO`) | Historial completo del diálogo LT ↔ agentes |

El Grafo 3 **lee el GI Final directamente desde MCP** al arrancar con `Tool GI { tipoArtefacto: GI_FINAL }`. No repite la definición técnica — trabaja sobre el GI Final para descomponerlo en Historias de Usuario con criterios de aceptación Gherkin.

---

## Diagrama de flujo simplificado

```
INICIO — Feature en estado DEFINIENDO_REQ_TECNICOS — GI Borrador en MCP
  │
  ▼
Orquestador lee GI Borrador (MCP Tool GI)
  │
  ▼
Orquestador evalúa alcance técnico → produce plan de activación (ACTIVO / EXCLUIDO por worker)
Persiste plan en MCP (CONTEXTO_SESION)
  │
  ▼
[RONDA 1..N]
  Despachar en paralelo solo los workers ACTIVOS con GI Borrador + contexto acumulado
  │
  ▼
  Síntesis técnica de aportes de la ronda
  Persistir síntesis (MCP Tool Contexto)
  │
  ▼
  Sub Crítico evalúa completitud del GI acumulado TOTAL
  │
  ├── ítems abiertos ──► generar preguntas técnicas dirigidas
  │                         │
  │                         ▼
  │                      Persistir TandaPreguntas (MCP Tool Sesión)
  │                      Escribir InterruptHITL TANDA_PREGUNTAS (MCP)
  │                         │
  │                         ▼
  │                      ⏸ PAUSA — LT ve preguntas en portal S5
  │                         │
  │                         ▼
  │                      LT responde → POST /hitl/responder
  │                      Persistir RespuestaHumano (MCP Tool Sesión)
  │                      Grafo reanuda via ainvoke(Command(resume=...))
  │                         │
  │                         └──────────────────────────► nueva RONDA
  │
  └── todo cerrado ──► Sub Crítico propone cierre
                          │
                          ▼
                       Consolidar GI Final:
                         ComponentesTécnicos + ADRs + NFRs (MCP Tool GI · GI_FINAL)
                          │
                          ▼
                       HTTP POST /internal/features/{fid}/estado { GI_FINAL_PENDIENTE }
                       (service token — no JWT de usuario)
                          │
                          ▼
                       Escribir InterruptHITL GI_REVISION (MCP)
                          │
                          ▼
                       ⏸ PAUSA — LT revisa GI Final en portal S6
                          │
                          ├── LT solicita ajustes ──► workers de secciones ajustadas re-ejecutan
                          │                            nueva ronda → nuevo GI_REVISION interrupt
                          │
                          └── LT conforme
                                 │
                                 ▼
                              Grafo termina
                              LT completa DSR checklist en portal S6
                              PATCH REQ_TECNICOS_APROBADOS + dsr_checklist
                              API valida 6 ítems DSR (422 si alguno false)
                                 │
                                 ▼
                              REQ_TECNICOS_APROBADOS
                                 │
                                 ▼
                              FIN — Grafo 3 puede iniciar
```

---

## Archivos de referencia

| Archivo | Contenido |
|---|---|
| [`grafo.mmd`](grafo.mmd) | Diagrama flowchart completo con MCP, API, portal y loop de definición técnica |
| [`actividad.mmd`](actividad.mmd) | Diagrama de actividad con decisiones, DSR checklist y flujos del loop |
| [`secuencia-hitl.mmd`](secuencia-hitl.mmd) | Secuencia detallada de mensajes entre todos los participantes (8 workers + Sub Crítico + LT) |
