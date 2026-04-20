# Pendientes — Dudas e Inconsistencias

> Documento de seguimiento. Solo se agrega contenido con aprobación explícita del autor.

---

## Grafo 0 — Diagnóstico y Comprensión

### Cambios incorporados (no reflejados en grafo.mmd)

1. **Persistencia selectiva:** El Orquestador almacena artefactos en MCP únicamente cuando la idea recibe aprobación de viabilidad. Si la idea es NO_VIABLE o el PO abandona, ningún registro se crea en la base de datos. Excepción: el artefacto `SE_VIAB` sí se escribe en MCP incluso cuando el veredicto es NO_VIABLE, para que el portal pueda mostrar el feedback y las sugerencias de mejora al PO.
2. **Prompt de límite de contexto de features:** Se añadió una sección "DOMINIO DE NEGOCIO Y ALCANCE" al prompt del Orquestador para restringir qué tipo de solicitudes procesa (solo desarrollo de software en contexto Telefónica). Incluye 6 tipos de desarrollo válidos, respuesta estándar para solicitudes fuera de alcance, y regla estricta: cuando la solicitud es fuera de alcance no se llama ningún Tool MCP ni se genera ningún artefacto.
3. **PENDIENTE — Caché semántico:** Validar si el Orquestador del Grafo 0 requiere implementar caché semántico, dado el volumen de contexto acumulado entre la evaluación de viabilidad, el diagnóstico y las correcciones iterativas del PO.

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
