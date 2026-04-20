# Plantilla — GI Borrador (General de Ingeniería)

> Artefacto producido por el Grafo 1 al cierre de la elicitación funcional.
> Cada sección la construye el worker responsable indicado. El Sub Crítico valida que ninguna quede incompleta antes de consolidar.
> Los campos marcados con ⚠️ son **invariantes bloqueantes** — el grafo no puede consolidar el GI Borrador si no están completos.
> Las secciones marcadas como _(condicional)_ solo aparecen si el worker correspondiente estuvo activo.

---

## Encabezado

| Campo | Valor |
|---|---|
| **Feature ID** | {featureId} |
| **Nombre de la feature** | {nombre} |
| **Versión** | `BORRADOR` |
| **Proyecto** | {nombreProyecto} |
| **Fecha de consolidación** | {fecha} |
| **PO responsable** | {nombrePO} |
| **Estado** | `ELICITACION_COMPLETADA` → auto-avance a `GI_BORRADOR` |
| **Rondas de elicitación** | {N rondas completadas} |

---

## 1. Descripción funcional ⚠️

> Generado por **Orquestador** a partir de la síntesis del loop completo, usando como base `SE_COMP` del Grafo 0.
> ⚠️ Invariante: debe responder las tres preguntas: qué se construye, para quién y por qué.

**Qué se construye:** {descripción concreta de la capacidad que entrega la feature}

**Para quién:** {actor o segmento de usuario principal que se beneficia}

**Por qué:** {objetivo de negocio o valor que justifica el desarrollo}

**Alcance:** {qué está dentro y qué está explícitamente fuera de esta feature}

---

## 2. Reglas de negocio ⚠️

> Generado por **Sub Funcional** (siempre activo).
> ⚠️ Invariante: todas las reglas deben tener tipo clasificado y condición de activación definida.

| ID | Descripción | Tipo | Condición de activación |
|---|---|---|---|
| RN-01 | {descripción de la regla} | `RESTRICCION` \| `DERIVACION` \| `PROCESO` \| `DISPARADOR` | {cuándo aplica esta regla} |
| RN-02 | {descripción de la regla} | `RESTRICCION` | {siempre / cuando X / si Y} |

> **Tipos:**
> - `RESTRICCION` — invariable, nunca se viola (ej: "un usuario no puede tener dos sesiones activas")
> - `DERIVACION` — cálculo o inferencia a partir de otros datos (ej: "el total incluye IVA del 19%")
> - `PROCESO` — ejecución condicional de un flujo (ej: "si el monto supera X, requiere aprobación")
> - `DISPARADOR` — evento que desencadena una acción (ej: "al crear la cuenta, enviar email de bienvenida")

---

## 3. Casos de uso ⚠️

> Generado por **Sub Funcional** (siempre activo).
> ⚠️ Invariante: cada caso de uso debe tener actor, flujo normal y condiciones de borde identificadas.

### CU-01 — {Título del caso de uso}

| Campo | Valor |
|---|---|
| **Actor principal** | {rol que ejecuta la acción} |
| **Stakeholders afectados** | {otros actores o sistemas impactados} |
| **Precondiciones** | {estado del sistema antes de ejecutar} |
| **Postcondiciones** | {estado del sistema después de ejecutar exitosamente} |

**Flujo normal:**
1. {paso 1}
2. {paso 2}
3. {paso N}

**Flujos alternativos:**
- {condición}: {qué ocurre}

**Condiciones de borde:**
- {valor 0 o mínimo}: {comportamiento esperado}
- {valor máximo}: {comportamiento esperado}
- {valor nulo o ausente}: {comportamiento esperado}
- {duplicado}: {comportamiento esperado}

> _(Repetir bloque por cada caso de uso)_

---

## 4. Criterios de aceptación preliminares ⚠️

> Generado por **Sub Funcional** (siempre activo).
> ⚠️ Invariante: cada criterio debe tener trazabilidad a una regla de negocio o caso de uso y clasificación MoSCoW.

| ID | Descripción | Origen | MoSCoW |
|---|---|---|---|
| CA-01 | {qué debe cumplir el sistema de forma verificable} | RN-01 \| CU-01 | `Must` |
| CA-02 | {qué debe cumplir el sistema de forma verificable} | CU-02 | `Should` |
| CA-03 | {qué debe cumplir el sistema de forma verificable} | RN-03 | `Could` |

> **MoSCoW:** `Must` — imprescindible para MVP · `Should` — importante pero no bloqueante · `Could` — deseable si hay tiempo · `Won't` — explícitamente fuera de alcance

---

## 5. Dependencias entre requisitos

> Generado por **Sub Funcional** (siempre activo). Vacío si no hay dependencias relevantes.

| Requisito | Relación | Depende de | Descripción |
|---|---|---|---|
| CA-03 | `PRECONDICION` | CA-01 | {por qué CA-01 debe existir antes} |
| CU-02 | `INCLUYE` | CU-01 | {CU-02 siempre ejecuta CU-01 como parte de su flujo} |
| RN-04 | `EXCLUYE` | RN-02 | {RN-04 y RN-02 no pueden aplicar simultáneamente} |

> **Tipos:** `PRECONDICION` — A debe existir antes que B · `INCLUYE` — A siempre ejecuta B · `EXCLUYE` — A y B son mutuamente excluyentes · `EXTIENDE` — B extiende el comportamiento de A bajo cierta condición

---

## 6. Requisitos de transición

> Generado por **Sub Funcional** (siempre activo). Solo presente si la feature reemplaza o modifica funcionalidad existente.
> Si no aplica: "Esta feature no reemplaza ni modifica funcionalidad existente — no se requieren requisitos de transición."

| Descripción | Qué debe ocurrir durante el período de cambio |
|---|---|
| {dato o proceso existente afectado} | {cómo se gestiona durante la transición: migración, convivencia, deprecación} |

---

## 7. Flujos UX y estados de interfaz _(condicional — Sub UX)_

> Generado por **Sub UX**. Solo presente si la feature tiene pantallas, flujos de usuario o interacciones visibles.
> Si Sub UX está `EXCLUIDO`: "No aplica — la feature no tiene componentes de interfaz de usuario."

### Flujo: {Nombre del flujo}

**Secuencia de pasos:**
1. {pantalla o estado inicial} → {acción del usuario}
2. {pantalla siguiente} → {acción del usuario}
3. {pantalla final o resultado}

**Estados de UI requeridos por pantalla:**

| Pantalla | Estado | Descripción |
|---|---|---|
| {nombre pantalla} | `CARGA` | {qué muestra mientras espera respuesta} |
| {nombre pantalla} | `EXITOSO` | {qué muestra cuando la operación es exitosa} |
| {nombre pantalla} | `ERROR` | {qué muestra cuando hay un error: mensaje, acción de recuperación} |
| {nombre pantalla} | `VACIO` | {qué muestra cuando no hay datos: ilustración, texto, CTA} |
| {nombre pantalla} | `SIN_PERMISOS` | {qué muestra cuando el usuario no tiene acceso} |

**Requisitos de accesibilidad:**
- {requisito WCAG relevante: nivel (A/AA/AAA), criterio, pantalla o componente afectado}

> _(Repetir bloque por cada flujo)_

---

## 8. Entidades de datos _(condicional — Sub Datos)_

> Generado por **Sub Datos**. Solo presente si la feature crea, modifica o elimina entidades de datos.
> Si Sub Datos está `EXCLUIDO`: "No aplica — la feature no introduce cambios en el modelo de datos."

| Entidad | Acción | Owner (creación) | Owner (lectura) | Ciclo de vida | ¿Dato sensible? |
|---|---|---|---|---|---|
| {NombreEntidad} | `NUEVA` \| `MODIFICADA` | {quién crea} | {quién puede leer} | {cuánto tiempo se almacena y cuándo se elimina} | Sí \| No |

**Campos relevantes por entidad:**

| Entidad | Campo | Tipo | Restricciones |
|---|---|---|---|
| {NombreEntidad} | {campo} | {string, number, date...} | {obligatorio, único, longitud máx, FK a...} |

> _(Nota: el esquema técnico detallado — tablas, índices, migraciones — es responsabilidad del Sub Datos del Grafo 2)_

---

## 9. Impacto en funcionalidad existente _(condicional — Sub Impacto)_

> Generado por **Sub Impacto**. Solo presente si la feature afecta módulos o flujos existentes.
> Si Sub Impacto está `EXCLUIDO`: "No aplica — la feature no afecta funcionalidad existente."

**Módulos afectados:**

| Módulo | Tipo de afectación | Descripción |
|---|---|---|
| {nombre módulo} | `MODIFICADO` \| `DEPENDIENTE` \| `REEMPLAZADO` | {qué cambia o qué depende de esta feature} |

**Features afectadas:**

| Feature | Afectación | Observación |
|---|---|---|
| {nombre feature existente} | {qué cambia en su comportamiento} | {riesgo de regresión o incompatibilidad} |

**Superficie de regresión:** {descripción de qué puede romperse y qué debe verificarse al desplegar esta feature}

---

## 10. Requisitos legales y de privacidad _(condicional — Sub Legal)_

> Generado por **Sub Legal**. Solo presente si la feature involucra datos personales, financieros o regulados.
> Si Sub Legal está `EXCLUIDO`: "No aplica — la feature no involucra datos personales ni obligaciones regulatorias."

| Requisito | Tipo | Descripción | Aplicable |
|---|---|---|---|
| {nombre requisito} | `CONSENTIMIENTO` \| `RETENCION` \| `AUDITORIA` \| `EXPORTACION` \| `ANONIMIZACION` | {qué debe cumplirse} | Sí \| No |

**Datos personales involucrados:** {lista de campos PII que la feature procesa o almacena}

**Política de retención:** {cuánto tiempo se conservan, bajo qué base legal, cómo se eliminan}

---

## 11. Alcance MVP y visión de producto ⚠️

> Generado por **Sub PO** (siempre activo).
> ⚠️ Invariante: debe incluir qué es esencial para MVP y qué se difiere, con justificación.

**Alcance MVP — esencial:**
- {capacidad 1 que debe estar en el primer release}
- {capacidad 2 que debe estar en el primer release}

**Diferido (no MVP):**

| Capacidad | Razón para diferir | Prioridad futura |
|---|---|---|
| {qué se difiere} | {por qué no es esencial ahora} | `ALTA` \| `MEDIA` \| `BAJA` |

**Clasificación:** `FEATURE` | `EPICO` | `TAREA` — {justificación del tamaño}

**Coherencia con hoja de ruta:** {confirmar que la feature está alineada con la visión de producto, o señalar conflictos}

**Conflictos de prioridad con features en curso:** {descripción, o "Sin conflictos identificados."}

---

## 12. Viabilidad técnica preliminar ⚠️

> Generado por **Sub LT** (siempre activo).
> ⚠️ Invariante: debe confirmar explícitamente viabilidad o declarar restricciones que condicionan el alcance funcional.

**Restricciones del stack actual:**
- {restricción técnica que condiciona opciones funcionales, o "Sin restricciones identificadas que condicionen el alcance funcional."}

**Componentes del sistema implicados (alto nivel):**
- {servicio, módulo o capa del sistema existente que esta feature involucra}

**Riesgos técnicos tempranos:**

| Riesgo | Descripción | Posible impacto en alcance |
|---|---|---|
| {nombre riesgo} | {qué puede ser problemático técnicamente} | {cómo podría restringir o modificar lo funcional} |

**Dependencias técnicas internas:**
- {módulo o servicio del propio sistema que esta feature necesita que exista o esté estable}

> Si no hay restricciones, riesgos ni dependencias: "No se identifican restricciones técnicas, riesgos tempranos ni dependencias técnicas internas relevantes. [Justificación]."

---

## 13. Dependencias externas y flujos extremo a extremo _(condicional — Sub Contexto)_

> Generado por **Sub Contexto**. Solo presente si la feature tiene dependencias de sistemas externos o flujos que traspasan el límite del sistema.
> Si Sub Contexto está `EXCLUIDO`: "No aplica — la feature no tiene dependencias externas ni flujos fuera del límite del sistema."

**Dependencias externas:**

| Sistema | Tipo | Descripción | Restricciones conocidas |
|---|---|---|---|
| {nombre sistema externo} | `API` \| `EVENTO` \| `COLA` \| `OTRO` | {para qué se usa} | {limitaciones de rate, versión, disponibilidad} |

**Flujo extremo a extremo:**
1. {actor externo o evento que inicia el flujo}
2. {pasos dentro del sistema}
3. {dato persistido o respuesta final}

**Casos borde y flujos excepcionales:**
- {sistema externo no disponible}: {comportamiento esperado}
- {timeout}: {comportamiento esperado}
- {respuesta inesperada del sistema externo}: {comportamiento esperado}

---

## 14. Ítems abiertos ⚠️

> ⚠️ Invariante: esta sección **debe estar vacía** cuando el Grafo 1 consolida el GI Borrador.
> Si hay ítems aquí, el Sub Crítico no puede declarar completitud y el grafo no consolida.

_Ninguno — elicitación completa. Sub Crítico declaró completitud total._
