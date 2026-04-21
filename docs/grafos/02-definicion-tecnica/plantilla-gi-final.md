# Plantilla — GI Final (General de Ingeniería)

> Artefacto producido por el Grafo 2. Extiende el GI Borrador del Grafo 1 con la capa técnica completa.
> Cada sección la genera el worker responsable indicado. El Sub Crítico valida que ninguna quede incompleta antes de consolidar.
> Los campos marcados con ⚠️ son **invariantes bloqueantes** — el grafo no puede consolidar el GI Final si no están completos.

---

## Encabezado

| Campo | Valor |
|---|---|
| **Feature ID** | {featureId} |
| **Nombre de la feature** | {nombre} |
| **Versión** | `FINAL` |
| **Proyecto** | {nombreProyecto} |
| **Fecha de consolidación** | {fecha} |
| **LT responsable** | {nombreLT} |
| **Estado** | `GI_FINAL_PENDIENTE` → `REQ_TECNICOS_APROBADOS` tras DSR |

---

## 1. Descripción funcional _(heredada y revisada técnicamente del GI Borrador)_

> {Descripción completa de qué hace la feature, su objetivo de negocio y el valor que entrega. Heredada del GI Borrador y ajustada si alguna decisión técnica modificó el alcance funcional. Si no hubo cambios, se copia tal cual.}

**Cambios respecto al GI Borrador:** {descripción de qué cambió y por qué, o "Sin cambios."}

---

## 2. Componentes técnicos ⚠️

> Generado por **Sub Arquitecto**. Cada componente debe tener responsabilidad exclusiva definida.
> ⚠️ Invariante: todos los componentes listados deben tener `responsabilidad` no vacía. Sin excepción.

### Componente: {Nombre del componente}

| Campo | Valor |
|---|---|
| **ID** | {id-componente} |
| **Tipo** | `SERVICIO` \| `MODULO` \| `LIBRERIA` \| `CAPA` \| `WORKER` \| `JOB` |
| **Responsabilidad exclusiva** | {Qué hace este componente y solo este componente} |
| **Tecnologías** | {Lista de tecnologías: framework, lenguaje, librerías clave} |

**Interfaces expuestas:**

| Nombre | Tipo | Descripción |
|---|---|---|
| {nombre interfaz} | `REST` \| `EVENTO` \| `COLA` \| `RPC` | {qué expone y quién la consume} |

> _(Repetir bloque por cada componente técnico de la feature)_

---

## 3. ADRs — Decisiones de arquitectura ⚠️

> Generado por **Sub Arquitecto**, validado por **Sub LT** (patrones previos del equipo).
> ⚠️ Invariante: mínimo 1 ADR por decisión arquitectural significativa. Cada ADR debe tener mínimo 2 alternativas con tradeoffs explícitos.

### ADR-{ID}: {Título de la decisión}

**Contexto**
> {Por qué esta decisión era necesaria. Qué problema o restricción la motivó.}

**Alternativa 1 — {Nombre}**

| | Detalle |
|---|---|
| **Descripción** | {Qué propone esta alternativa} |
| **Ventajas** | {Lista de ventajas concretas} |
| **Desventajas** | {Lista de desventajas concretas} |
| **Riesgos** | {Riesgos que introduce esta alternativa} |

**Alternativa 2 — {Nombre}**

| | Detalle |
|---|---|
| **Descripción** | {Qué propone esta alternativa} |
| **Ventajas** | {Lista de ventajas concretas} |
| **Desventajas** | {Lista de desventajas concretas} |
| **Riesgos** | {Riesgos que introduce esta alternativa} |

> _(Agregar Alternativa 3+ si aplica)_

**Decisión tomada:** {Nombre de la alternativa elegida}

**Justificación:** {Basada en los tradeoffs — por qué esta alternativa es la mejor opción en este contexto}

**Consecuencias:** {Impacto esperado de esta decisión en el sistema y en el equipo}

**Patrones previos del equipo aplicados:** {Lo que aportó Sub LT — decisiones anteriores que aplican, o "No se identifican patrones previos relevantes."}

> _(Repetir bloque por cada ADR)_

---

## 4. NFRs — Requisitos no funcionales ⚠️

> Generado por **Sub Arquitecto**, validado por **Sub Performance**.
> ⚠️ Invariante: todo NFR debe tener un valor numérico concreto. No se aceptan "alto", "rápido" o "suficiente".
> Si el valor no puede determinarse con certeza, declararlo como supuesto con justificación.

| ID | Métrica | Valor | Unidad | Tipo | Condición de aplicación |
|---|---|---|---|---|---|
| NFR-01 | {ej: p95_latencia_busqueda} | {ej: 300} | {ej: ms} | `LATENCIA` | {ej: bajo carga de 100 req/s concurrentes} |
| NFR-02 | {ej: disponibilidad_servicio} | {ej: 99.9} | {ej: %} | `DISPONIBILIDAD` | {ej: ventana mensual, excluye mantenimiento programado} |
| NFR-03 | {ej: throughput_maximo} | {ej: 150} | {ej: TPS} | `THROUGHPUT` | {ej: pico de carga en horario de mayor actividad} |
| NFR-04 | {ej: intentos_max_login} | {ej: 5} | {ej: intentos} | `SEGURIDAD` | {ej: por usuario por ventana de 15 minutos} |

> _(Agregar filas según los NFRs reales de la feature)_

---

## 5. Esquema de datos _(condicional — Sub Datos)_

> Generado por **Sub Datos**. Solo presente si la feature define entidades nuevas o modifica el esquema existente.
> Si Sub Datos está `EXCLUIDO`, esta sección se omite con nota: "No aplica — la feature no introduce cambios de esquema."

### Tablas nuevas

| Tabla | Descripción | Campos clave |
|---|---|---|
| {nombre_tabla} | {qué almacena} | {id, campo1, campo2...} |

### Tablas modificadas

| Tabla | Cambios |
|---|---|
| {nombre_tabla} | {columnas nuevas, columnas modificadas, constraints} |

### Migraciones

| # | Descripción | Tipo | Orden |
|---|---|---|---|
| M-01 | {qué hace la migración} | `ADITIVA` \| `DESTRUCTIVA` \| `TRANSFORMACION` | {1, 2, 3...} |

### Índices

| Tabla | Campos | Justificación |
|---|---|---|
| {tabla} | {campo1, campo2} | {patrón de acceso que justifica el índice} |

---

## 6. Contratos de integración _(condicional — Sub Integraciones)_

> Generado por **Sub Integraciones**. Solo presente si la feature expone o consume APIs, eventos o colas.
> Si Sub Integraciones está `EXCLUIDO`, esta sección se omite con nota: "No aplica — la feature no tiene integraciones externas."

| Nombre | Tipo | Versión | Cambio | Descripción |
|---|---|---|---|---|
| {nombre} | `REST` \| `EVENTO` \| `COLA` | {v1, v2...} | `NUEVO` \| `MODIFICADO` \| `SIN_CAMBIO` | {qué expone/consume y con quién} |

---

## 7. Rendimiento y escalabilidad _(condicional — Sub Performance)_

> Generado por **Sub Performance**. Solo presente si hay NFRs de latencia/throughput relevantes o patrones de carga no triviales.
> Si Sub Performance está `EXCLUIDO`, esta sección se omite con nota: "No aplica — la feature no tiene requisitos de rendimiento no triviales."

**Carga proyectada:** {volumen de requests, tamaño de datos, concurrencia esperada}

**Cuellos de botella identificados:**
- {descripción del cuello de botella y componente afectado}

**Estrategia de caché:**

| Qué se cachea | Dónde | TTL | Invalidación |
|---|---|---|---|
| {recurso} | `MEMORIA` \| `REDIS` \| `CDN` | {tiempo} | {condición que invalida} |

**Validación de NFRs:** {Confirmar que los NFRs de latencia y throughput son alcanzables con la arquitectura definida, o señalar ajustes necesarios}

---

## 8. Despliegue e infraestructura _(condicional — Sub DevOps)_

> Generado por **Sub DevOps**. Solo presente si hay nuevos servicios, cambios de infra o modificaciones al pipeline CI/CD.
> Si Sub DevOps está `EXCLUIDO`, esta sección se omite con nota: "No aplica — la feature no introduce cambios de infraestructura."

**Estrategia de despliegue:** `ROLLING` | `BLUE_GREEN` | `CANARY` | `FEATURE_FLAG`

**Plan de rollback:** {qué se hace si el despliegue falla}

**Variables de entorno nuevas o modificadas:**

| Variable | Descripción | Ambiente |
|---|---|---|
| {NOMBRE_VAR} | {para qué se usa} | `DEV` \| `STAGING` \| `PROD` |

**Cambios en infraestructura:** {nuevos servicios, cambios en servicios existentes, dependencias nuevas}

**Cambios en pipeline CI/CD:** {nuevos stages, gates de calidad, tests de integración}

---

## 9. Riesgos y observabilidad _(condicional — Sub Riesgos)_

> Generado por **Sub Riesgos**. Solo presente si hay superficies de ataque nuevas, datos sensibles o modos de fallo con impacto en otros servicios.
> Si Sub Riesgos está `EXCLUIDO`, esta sección se omite con nota: "No aplica — la feature no introduce riesgos técnicos significativos."

**Implicaciones de seguridad:**
- {superficie de ataque nueva, requisito de auth/authz, manejo de datos sensibles}

**Modos de fallo:**

| Modo de fallo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|
| {qué puede fallar} | `ALTA` \| `MEDIA` \| `BAJA` | {qué servicios afecta} | {cómo se mitiga} |

**Observabilidad requerida:**

| Tipo | Descripción |
|---|---|
| **Logs** | {logs estructurados necesarios: qué evento, qué campos} |
| **Métricas** | {métricas a instrumentar: nombre, tipo, etiquetas} |
| **Alertas** | {condición de alerta, severidad, destinatario} |
| **SLOs** | {definición: qué mide, umbral, ventana de tiempo} |

---

## 10. Deuda técnica introducida _(condicional — Sub Deuda)_

> Generado por **Sub Deuda**. Presente siempre que haya atajos de diseño deliberados. Si no hay deuda: declarar explícitamente "Esta feature no introduce deuda técnica."
> ⚠️ Invariante DSR #4: ningún ítem de deuda puede quedar sin owner y sin plazo.

| Descripción | Urgencia | Owner | Plazo |
|---|---|---|---|
| {atajo de diseño o deuda introducida} | `CRITICA` \| `ALTA` \| `MEDIA` \| `BAJA` | {nombre o rol responsable} | {sprint o fecha estimada} |

---

## 11. Verificación funcional _(Sub Funcional)_

> Generado por **Sub Funcional** (siempre activo). Confirma que la capa técnica no rompió nada funcional.

| # | Regla de negocio del GI Borrador | Estado | Observación |
|---|---|---|---|
| 1 | {regla de negocio 1} | `CUBIERTA` \| `EN_RIESGO` \| `SIN_COBERTURA` | {si no es CUBIERTA, explicar por qué} |
| 2 | {regla de negocio 2} | `CUBIERTA` | — |

**Criterios de aceptación con cobertura técnica:** {confirmar que todos los ACs del GI Borrador siguen siendo alcanzables, o señalar los que necesitan revisión}

---

## 12. Contexto técnico del equipo _(condicional — Sub LT)_

> Generado por **Sub LT**. Solo presente si hay patrones establecidos del equipo o restricciones organizacionales aplicables.
> Si Sub LT está `EXCLUIDO` o no hay contexto previo relevante: "No se identifican patrones ni restricciones organizacionales que condicionen las decisiones técnicas de esta feature."

**Patrones del equipo aplicados:**
- {patrón ya establecido que se reutilizó, con referencia a dónde está implementado}

**Restricciones organizacionales:**
- {herramienta obligatoria, plataforma de despliegue, estándar de seguridad corporativo}

**Decisiones previas que aplican:**
- {ADR anterior del equipo que condiciona alguna decisión de esta feature}

---

## 13. DSR Checklist _(lo completa el LT en el portal S6)_

> ⚠️ Todos los ítems deben ser `true` para que la API acepte `PATCH REQ_TECNICOS_APROBADOS`.
> Si alguno es `false`, la API responde HTTP 422 con el `item_fallido` identificado.

| # | Ítem | Estado |
|---|---|---|
| 1 | GI Final completo con NFRs con valores numéricos (p95, uptime %, TPS, seguridad) | ☐ |
| 2 | ADRs con mínimo 2 alternativas y tradeoffs explícitos por ADR | ☐ |
| 3 | ComponentesTécnicos definidos con responsabilidades explícitas | ☐ |
| 4 | Sin TBDs sin responsable y sin plazo en ninguna sección | ☐ |
| 5 | Sesión de elicitación del Grafo 1 formalmente cerrada | ☐ |
| 6 | Sub Crítico del Grafo 2 aprobó el cierre del loop técnico | ☐ |

---

## 14. Ítems abiertos ⚠️

> ⚠️ Invariante: esta sección **debe estar vacía** cuando el Grafo 2 consolida el GI Final.
> Si hay ítems aquí, el Sub Crítico no puede declarar completitud y el grafo no consolida.

_Ninguno — GI Final consolidado._
