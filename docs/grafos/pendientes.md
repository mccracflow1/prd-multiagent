# Pendientes — Dudas e Inconsistencias

> Documento de seguimiento. Solo se agrega contenido con aprobación explícita del autor.

---

## Grafo 0 — Diagnóstico y Comprensión

### Cambios incorporados

1. **Dos fases — feature ya en BD:** El Grafo 0 opera con la feature ya registrada en la base de datos (`estadoFlujo=DIAGNOSTICANDO`). El registro lo crea el API cuando el PO completa el formulario S1. El grafo ejecuta dos fases secuenciales: **Fase 0 — Diagnóstico** y **Fase 1 — Comprensión**. La evaluación de viabilidad quedó eliminada del grafo.
2. **thread_id único:** Se usa `featureId` desde el inicio del grafo — no existe el concepto de `evalId`. Simplifica el canal HITL a un único identificador en todo el flujo.
3. **ACL reducida:** Los tipos de artefacto permitidos para Grafo 0 son `SE_DIAG`, `SE_COMP` e `InterruptHITL` (`DIAGNOSTICO_REVISION`, `COMPRENSION_REVISION`, `CONTENIDO_INVALIDO`). Se eliminó `SE_VIAB` y `VIABILIDAD_REVISION`.
4. **Dominio de negocio como contexto:** La sección DOMINIO DE NEGOCIO Y ALCANCE se mantiene en el prompt como referencia informacional para enriquecer el análisis — ya no actúa como filtro de rechazo.
5. **Pre-validación de contenido (Opción B):** Se incorporó una etapa de pre-validación antes de la Fase 0. El Orquestador evalúa si `tituloIdea` + `descripcionIdea` constituyen una idea de software analizable. Si no lo son, emite un `InterruptHITL { tipo: CONTENIDO_INVALIDO }` y espera que el PO reformule — sin generar ningún artefacto de diagnóstico. La feature permanece en BD con `estadoFlujo=DIAGNOSTICANDO`; si el PO abandona, el grafo termina sin escribir nada.

### PENDIENTE — Caché semántico

Validar si el Orquestador del Grafo 0 requiere implementar caché semántico, dado el volumen de contexto acumulado entre el diagnóstico y las correcciones iterativas del PO.

### A TENER EN CUENTA — Consistencia de nombres de artefactos MCP

En todos los diagramas y documentos del Grafo 0 (y del resto de grafos), los tipos de artefacto deben usar siempre los identificadores oficiales del Gobierno MCP (`SE_DIAG`, `SE_COMP`, `GI_BORRADOR`, `GI_FINAL`, etc.), nunca nombres genéricos del dominio (`DIAGNOSTICO`, `COMPRENSION`, `GI`). Los nombres genéricos no son reconocidos por el ACL y causarían rechazo en tiempo de ejecución. Revisar este criterio al documentar cada nuevo grafo.

---

## Grafo 1 — Elicitación Funcional

### Cambios incorporados (no reflejados en grafo.mmd / secuencia-hitl.mmd)

1. **Nuevo agente Sub LT:** Se añadió el Líder Técnico (Sub LT) como worker del Grafo 1. Su perspectiva es la viabilidad técnica preliminar: restricciones del stack actual que condicionen opciones funcionales, componentes del sistema existente implicados, riesgos técnicos tempranos y dependencias técnicas internas. Cuando no existan restricciones ni riesgos relevantes, debe declararlo explícitamente.
2. **Workers siempre activos ampliados:** Se pasó de 2 a 3 workers obligatorios: Sub Funcional, Sub LT y Sub PO. Los 5 restantes (Sub UX, Sub Datos, Sub Impacto, Sub Legal, Sub Contexto) se activan condicionalmente según el alcance de la feature.
3. **Ejecución selectiva en rondas sucesivas:** En rondas posteriores a la primera, solo corren los workers con ítems abiertos asignados — no todos los activos en paralelo en cada ronda.

### PENDIENTE — Alcance MVP de workers

Validar si los 3 workers siempre activos (Sub Funcional, Sub LT y Sub PO) son suficientes para el MVP del Grafo 1, o si alguno de los 5 workers condicionales debe incluirse desde el inicio. Decisión a tomar en común acuerdo antes de iniciar el desarrollo del grafo.


### PENDIENTE — Sub Datos: alcance en fase de elicitación

Validar si el Sub Datos debe considerar el contexto Greenfield/Brownfield del proyecto durante la fase de elicitación (Grafo 1), o si ese análisis no aplica en esta fase y corresponde diferirlo al Grafo 2 (definición técnica), donde el Sub Arquitecto y el Sub Datos del Grafo 2 tienen el contexto técnico completo para evaluar colisiones con el esquema existente.

**Alternativa propuesta:** el Sub Datos en el Grafo 1 opera exclusivamente desde la perspectiva funcional del dato (qué se necesita almacenar, ownership, ciclo de vida) sin considerar compatibilidad con versiones actuales — esa responsabilidad recae en el Grafo 2. Decisión a tomar en común acuerdo.


### PENDIENTE — Evaluar si el Grafo 2 es obligatorio o si su contenido pertenece al Grafo 4

**Propuesta concreta (para discutir con el equipo):** eliminar el Grafo 2 como paso independiente y reorganizar el pipeline así:

```
Grafo 1 (Elicitación) → Grafo 3 (HUs funcionales) → Grafo 4 (PRD con definición técnica)
```

Las HUs del Grafo 3 serían funcionales puras (qué hace la feature, criterios de aceptación en Gherkin, flujos). La profundidad técnica — NFRs numéricos, ADRs con tradeoffs, componentes con responsabilidades — la generaría el Sub Arquitecto de Grafo 4 en su **primera invocación**, guardando ese contrato técnico en MCP para que las invocaciones siguientes lo lean como base fija. El checklist DSR se mueve a esa primera invocación como gate antes de generar el PRD.

**Argumentos a favor:**
- Pipeline más corto y menos fricción para features simples.
- El PRD es el documento de implementación — tiene sentido que la profundidad técnica viva ahí.
- El Sub LT del Grafo 1 ya cubre viabilidad técnica preliminar; no duplicar ese esfuerzo en un grafo separado.
- La unicidad técnica se preserva: primer batch define el contrato, los siguientes lo heredan.

**Punto abierto:**
- Los workers de Grafo 3 (Sub Dev Backend, Sub Datos) escribirían HUs sin saber en qué componente vive cada story ni qué NFRs aplican. Si aceptamos HUs funcionales puras — enriquecidas con contexto técnico en el PRD — esto es coherente. Si el equipo exige HUs con asignación técnica explícita, el Grafo 2 sigue siendo necesario.

**Alternativa intermedia:** hacer el Grafo 2 **condicional por complejidad** — obligatorio cuando hay integraciones, cambios de esquema, NFRs críticos o decisiones de arquitectura no triviales; omisible para features de UI simple o ajustes menores.

Decisión a tomar en común acuerdo con el equipo antes de ajustar el pipeline.

---

## Grafo 3 — Generación de Historias de Usuario

### PENDIENTE — Grafo 3 debe leer GI_BORRADOR y GI_FINAL explícitamente

La definición funcional del Grafo 3 menciona solo `GI_FINAL` como entrada. Sin embargo, el GI Final es un complemento técnico — no un superset del GI Borrador. No contiene reglas de negocio, casos de uso ni criterios de aceptación preliminares; solo hereda la descripción funcional.

Para que los workers del Grafo 3 operen con contexto completo necesitan ambos artefactos:
- `GI_BORRADOR` — reglas de negocio, casos de uso, criterios de aceptación, alcance MVP (base funcional)
- `GI_FINAL` — componentes técnicos, ADRs, NFRs, esquema de datos, contratos (base técnica)

**Ajuste pendiente:** actualizar `definicion-funcional.md` del Grafo 3 para que el Orquestador lea explícitamente `GI_BORRADOR` + `GI_FINAL` al inicio, y que cada worker reciba ambos artefactos como contexto base antes de generar HUs.
