# MVP-06: Visor Artefactos

**Estado Entrada**: `LISTA_PARA_DESARROLLO`
**Estado Salida**: Final
**Estimación**: 30-40h
**Nivel Riesgo**: 🟢 BAJO
**Actor HITL**: PO/LT (solo lectura, sin HITL)

---

## Objetivos

Proporcionar una vista unificada de todos los artefactos generados a lo largo del pipeline para una feature en estado `LISTA_PARA_DESARROLLO`. Facilitar la consulta por el equipo de desarrollo y la auditoría. Esta fase no introduce nuevos agentes, grafos, ni tablas de dominio — es puramente de presentación.

**Características técnicas:**
- Reutiliza todos los endpoints CRUD existentes de la Main API — no se necesitan nuevos endpoints de dominio, salvo el agregador opcional y el exportador ZIP.
- El portal hace múltiples llamadas concurrentes a la API via `forkJoin` (RxJS/Signals) para cargar todos los artefactos.
- La pantalla S12 es de **solo lectura** — el equipo de desarrollo no puede editar nada desde aquí.
- Exportación a ZIP es opcional pero recomendada: permite distribuir la especificación sin acceso al portal.

---

## Qué hay disponible al entrar a este MVP

Todas las tablas ya existen y tienen datos:

| Artefacto | Tabla BD | Endpoint existente |
|---|---|---|
| GI Final | `gi_artefacto` (via MCP) | `GET /features/{fid}/gi` |
| ComponentesTécnicos | `componente_tecnico` | `GET /features/{fid}/componentes` |
| NFRs | `nfr` | `GET /features/{fid}/nfrs` |
| ADRs | `adr` | `GET /features/{fid}/adrs` |
| Plan de Desarrollo | `plan_desarrollo` | `GET /features/{fid}/planes` |
| Historias de Usuario | `historia_usuario` | `GET /planes/{pid}/hus` |
| Criterios Gherkin | `criterio_gherkin` | `GET /hus/{huid}/gherkins` |
| PRDs | `prd` | `GET /features/{fid}/prds` |
| Diagnóstico/Comprensión | `artefacto_memoria_agente` (via MCP) | Requiere endpoint agregador o lectura MCP (ver notas) |

---

## Tareas Atómicas a Implementar

### 1. Base de Datos y Modelos

Sin cambios. Se reutilizan todas las tablas existentes sin modificaciones.

### 2. Main API (FastAPI Gateway)

- [ ] **Endpoint Agregador** (recomendado para reducir round-trips):
  `GET /features/{fid}/artefactos-completos`
  - Retorna en una sola respuesta: feature metadata, GI Final (descripción funcional + componentes + ADRs + NFRs), Plan de Desarrollo, lista de HUs con Gherkin, lista de PRDs.
  - Implementación sugerida: `asyncio.gather()` de queries individuales a BD, ensamble en un único objeto JSON.
  - Alternativa válida: el frontend hace llamadas individuales a los endpoints existentes via `forkJoin` en RxJS/Signals — ambas aproximaciones son correctas.

- [ ] **Endpoint de Exportación ZIP** (recomendado):
  `GET /features/{fid}/exportar`
  - Genera y devuelve un archivo `.zip` con:
    ```
    feature-{slug}/
    ├── GI.md                       ← descripción funcional + NFRs + componentes
    ├── ADRs/
    │   ├── ADR-001-{titulo}.md
    │   └── ADR-002-{titulo}.md
    └── PRDs/
        ├── PRD-001-{hu-titulo}.md
        └── PRD-002-{hu-titulo}.md
    ```
  - Implementación: librería estándar `zipfile` de Python con `io.BytesIO` en memoria.
  - Respuesta: `StreamingResponse(zip_buffer, media_type="application/zip", headers={"Content-Disposition": "attachment; filename=..."})`

> **Nota sobre Diagnóstico/Comprensión**: los artefactos `SE_DIAG` y `SE_COMP` están en el MCP Server (no en PostgreSQL de aplicación). Para mostrarlos en el Visor, la opción más simple es incluirlos en el endpoint agregador haciendo una llamada interna al MCP Server desde la API Backend. Alternativamente, se puede omitir del Visor en MVP-06 y añadir en una iteración futura.

### 3. MCP Server

Sin cambios. El MCP ha completado su trabajo para esta feature. No se añaden nuevas herramientas en este MVP.

### 4. Microservicios (Grafos)

Sin cambios. Todos los grafos ya terminaron su ejecución para la feature en `LISTA_PARA_DESARROLLO`.

### 5. Frontend Angular — Pantalla S12

**Servicio:**
- [ ] `ArtefactosService` — llama a `/features/{fid}/artefactos-completos` (o calls individuales con `forkJoin`) y expone un signal con todos los datos.

**Pantalla S12 — VISOR_ARTEFACTOS (Frame `np5P0`)**

Layout: navegación lateral con pestañas o accordion vertical. Todo de solo lectura.

- [ ] **Tab Diagnóstico y Comprensión** (si disponible):
  - Texto del diagnóstico (`SE_DIAG`) y comprensión (`SE_COMP`) desde el endpoint agregador.
  - Renderizado como texto simple o Markdown.

- [ ] **Tab Arquitectura**:
  - [ ] GI Final: renderizado Markdown de `descripcionFuncional`.
  - [ ] Tabla de **ComponentesTécnicos**: nombre, tipo, responsabilidad, tecnologías (chips/badges), interfaces expuestas.
  - [ ] Tabla de **NFRs** con badges de color por tipo:
    - `LATENCIA` → azul, `DISPONIBILIDAD` → verde, `THROUGHPUT` → naranja, `SEGURIDAD` → rojo.
    - Columnas: métrica, valor + unidad, tipo, contexto.
  - [ ] Listado de **ADRs** expandibles:
    - Acordeón: título + decisión tomada visible.
    - Al expandir: contexto, tabla de alternativas (nombre, ventajas, desventajas, riesgos), justificación, consecuencias.
    - Badge de tipo: `FORMAL` vs `DECISION_IMPLEMENTACION`. Badge de alcance: `GLOBAL` / `PROYECTO` / `FEATURE`.

- [ ] **Tab Historias de Usuario**:
  - [ ] Acordeón por `HistoriaUsuario`.
  - [ ] Cabecera: título + worker responsable + estado (`APROBADA` / `CON_PRD`).
  - [ ] Al expandir: `Como / Quiero / Para`, componente del plan, dependencias.
  - [ ] Tabla de `CriterioGherkin` dentro de cada HU: escenario (badge EXITOSO/ERROR/REGLA_NEGOCIO), Dado, Cuando, Entonces.

- [ ] **Tab PRDs**:
  - [ ] Selector de PRD (dropdown o tabs internas) si hay múltiples PRDs.
  - [ ] Muestra qué HUs cubre cada PRD (lista de títulos).
  - [ ] Componente `MarkdownViewer` para renderizar `contenidoMarkdown`.
  - [ ] Panel de conflictos (colapsable): muestra el mapa de Sub Consistencia con conflictos `resueltos` y `excluidos`.

- [ ] **Botones de acción globales** (área inferior fija o barra superior):
  - [ ] "Descargar Todo (ZIP)": `GET /features/{fid}/exportar` con descarga automática del archivo.
  - [ ] "Volver al Dashboard": navega a S0.

**Estados de carga y error:**
- [ ] Skeleton loaders mientras se cargan los artefactos.
- [ ] Mensaje de error si el feature no está en `LISTA_PARA_DESARROLLO`.
- [ ] Cada tab muestra su propio estado de carga independiente.

---

## Operaciones API Backend

| Endpoint | Quién lo llama | Qué hace |
|---|---|---|
| `GET /features/{fid}/artefactos-completos` | Portal | Agrega todos los artefactos en un único JSON |
| `GET /features/{fid}/exportar` | Portal | Genera y devuelve ZIP con GI.md + ADRs/ + PRDs/ |
| `GET /features/{fid}/gi` | Portal (si no hay agregador) | GI Final con componentes, ADRs, NFRs |
| `GET /features/{fid}/componentes` | Portal | Lista de ComponentesTécnicos |
| `GET /features/{fid}/nfrs` | Portal | Lista de NFRs |
| `GET /features/{fid}/adrs` | Portal | Lista de ADRs (todos los alcances) |
| `GET /features/{fid}/planes` | Portal | PlanDesarrollo con objetivos y componentes |
| `GET /planes/{pid}/hus` | Portal | Historias de Usuario del plan |
| `GET /hus/{huid}/gherkins` | Portal | Criterios Gherkin por HU |
| `GET /features/{fid}/prds` | Portal | Todos los PRDs de la feature |
| `GET /prds/{prdId}` | Portal | PRD individual con Markdown y mapa de conflictos |

---

## Checklist de Verificación

- [ ] La pantalla S12 se carga sin errores para una feature en estado `LISTA_PARA_DESARROLLO`.
- [ ] Todas las tabs muestran datos correctos desde la BD (no datos mock).
- [ ] Tab Arquitectura: tablas de ComponentesTécnicos, NFRs con badges de color por tipo, ADRs con alternativas expandibles.
- [ ] Tab HUs: accordion con Gherkin completo (3+ criterios por HU).
- [ ] Tab PRDs: Markdown renderizado correctamente con la estructura generada por Sub Redactor.
- [ ] Mapa de conflictos del Sub Consistencia visible en Tab PRDs (aunque sean todos `resueltos`).
- [ ] Botón "Descargar ZIP": descarga archivo con estructura `GI.md + ADRs/ + PRDs/`.
- [ ] Cualquier edición manual hecha en fases anteriores via Main API (ej: corrección de un ADR en S6, edición de un PRD en S10) se refleja exactamente igual en el Visor.
- [ ] La pantalla es completamente de solo lectura — ningún botón de edición visible.
- [ ] Skeleton loaders visibles durante la carga inicial.
- [ ] El portal responde al estado de la feature: si la feature no es `LISTA_PARA_DESARROLLO`, muestra mensaje de error adecuado.

---

## Notas de implementación

**Rendimiento**: si los artefactos son voluminosos (muchos ADRs, muchas HUs), el endpoint agregador debe usar `asyncio.gather()` sobre queries independientes — evitar JOINs masivos en una sola query.

**Caché**: el Visor es de solo lectura sobre datos que ya no cambian (`LISTA_PARA_DESARROLLO` es el estado final). Se puede añadir caché HTTP (`Cache-Control: max-age`) en el endpoint agregador para reducir carga en BD.

**Markdown renderer Angular**: usar `ngx-markdown` o implementar pipe personalizado con `marked` + `DOMPurify` para sanitización del Markdown generado por los agentes antes de renderizar en el DOM.
