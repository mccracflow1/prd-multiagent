# MVP-05: Grafo 4 — Generación PRD

**Estado Entrada**: `HU_APROBADAS`
**Estado Salida**: `LISTA_PARA_DESARROLLO`
**Estimación**: 65-80h
**Nivel Riesgo**: 🔴 ALTO
**Actor HITL**: LT

---

## Objetivos

Convertir lotes de Historias de Usuario aprobadas en **PRDs en Markdown** listos para desarrollo, iterando con el LT. Implementado como microservicio independiente. El PRD generado por MCP se guarda en la BD y se expone via Main API para que el LT lo comente, edite o apruebe.

**Características técnicas críticas:**
- **SSE relay** (no WebSockets): interrupts `PRD_REVISION` llegan al portal via MCP → SSE → API relay.
- **TOON**: todo el contexto (GI Final, HUs del lote, HUs de la feature, PRDs existentes, ADRs, NFRs) se comprime a TOON antes de enviarse al LLM.
- **Invocable N veces por feature**: el LT selecciona 1 o más HUs por invocación. Un PRD por lote. El grafo puede ejecutarse múltiples veces con distintos lotes.
- **`thread_id = prdId`** (no featureId): cada invocación del grafo tiene su propio `thread_id`. El checkpointer de cada PRD es independiente.
- **Sub Consistencia en paralelo con los workers**: mientras los workers generan secciones, el Sub Consistencia detecta conflictos con PRDs ya existentes y con todas las HUs de la feature.
- **Sub Redactor secuencial al final**: solo corre después de que Sub Crítico confirma implementabilidad y cero conflictos sin resolver.
- **Tres rutas de feedback del LT**: APROBADO, REVISION_PUNTUAL (secciones específicas), RECONSTRUIR (regeneración completa).
- **Feature permanece en `HU_APROBADAS`** durante toda la generación de PRDs. `LISTA_PARA_DESARROLLO` es acción manual del LT cuando todas las HUs tienen estado `CON_PRD`.

---

## Correcciones críticas respecto al borrador original

| Aspecto | Borrador original | Definición correcta |
|---|---|---|
| Transporte tiempo real | WebSockets | SSE relay (MCP → API → Portal) |
| `thread_id` | featureId | **`prdId`** — cada PRD tiene su propia ejecución |
| Lanzamiento | `POST /features/{fid}/iniciar-grafo/4` | `POST /features/{fid}/prds/generar { huIds[] }` — no modifica `estadoFlujoFeature` |
| Sub Consistencia | "Paralelo a los redactores o post-redacción" | **En paralelo con los workers** en cada ciclo |
| Estado feature durante generación | Implícito que cambia | Feature permanece en `HU_APROBADAS` hasta que LT hace `PATCH LISTA_PARA_DESARROLLO` manualmente |
| Quién actualiza HU a `CON_PRD` | El grafo | **La API Backend** directamente en PostgreSQL al aprobar el PRD |
| `LISTA_PARA_DESARROLLO` | "Al detectar que TODAS las HUs tienen CON_PRD" | PATCH manual del LT; API valida que todas las HUs tienen `CON_PRD` (HTTP 422 si no) |
| Rutas de feedback LT | 2 rutas | **3 rutas**: APROBADO, REVISION_PUNTUAL, RECONSTRUIR |
| Mapa de conflictos | No definido | JSON estructurado `{ detectados[], resueltos[], excluidos[] }` |

---

## Flujo completo del Grafo 4

```
LT selecciona 1 o más HUs en portal S9 → "Generar PRD"
  POST /features/{fid}/prds/generar { huIds[] }
  → API crea PRD en BD (estado EN_CONSTRUCCION)
  → API lanza BackgroundTasks: lanzar_grafo_4(thread_id=prdId, huIds=[...])
  │
  ▼
Orquestador lee via MCP (todo en TOON):
  — HUs seleccionadas (lote actual) + sus Gherkin
  — GI Final completo con ADRs y NFRs
  — Todos los PRDs existentes del feature (para Sub Consistencia)
  — Todas las HUs del feature (para Sub Consistencia)
  │
  ▼
[CICLO DE GENERACIÓN]
  Orquestador despacha en paralelo:
    7 workers → generan secciones del PRD (exclusiva por worker)
    Sub Consistencia → lee PRDs existentes + todas las HUs → produce mapa de conflictos
  │
  ▼
  Orquestador combina secciones + mapa de conflictos
  Persiste mapa: UPDATE PRD { conflictosJson = { detectados, resueltos: [], excluidos: [] } }
  │
  ▼
  Sub Crítico evalúa PRD ensamblado (13 criterios):
    — Cero TBD, cero ambigüedades, cero interfaces indefinidas
    — Todos los conflictos detectados tienen propuesta de resolución
  │
  ├── secciones problemáticas o conflictos sin resolver
  │     Sub Crítico indica workers afectados + qué conflictos re-verificar
  │     Orquestador despacha solo workers afectados + Sub Consistencia (en paralelo)
  │     └──► nuevo ciclo parcial
  │
  └── implementable y sin conflictos
        Sub Redactor hace pase final (secuencial):
          — Coherencia entre secciones
          — Unificación de terminología
          — Estructura Markdown correcta
        Persiste PRD final via MCP Tool PRD { contenidoMarkdown, conflictosJson, estado: EN_REVISION_LT }
        │
        ▼
⏸ PAUSA — interrupt PRD_REVISION
  MCP emite SSE → API relay → Portal S10
  LT revisa PRD Markdown completo + mapa de conflictos
  │
  Ruta A — APROBADO:
    POST /hitl/responder { interruptId, tipo: APROBACION }
    API marca InterruptHITL PROCESADO en MCP
    API PATCH PRD estado=APROBADO en BD
    API PATCH HUs del lote estado=CON_PRD en BD (canal aplicación)
    ainvoke(Command(resume={aprobacion})) → grafo termina
  │
  Ruta B — REVISION_PUNTUAL:
    POST /hitl/responder { interruptId, tipo: REVISION_PUNTUAL,
      comentarios_por_seccion: [{seccion, comentario}] }
    API persiste comentarios via MCP Tool Contexto
    ainvoke(Command(resume={comentarios}))
    Orquestador → workers dueños de secciones comentadas
    + Sub Consistencia si comentario afecta consistencia (en paralelo)
    Sub Redactor nuevo pase final → nuevo interrupt PRD_REVISION
  │
  Ruta C — RECONSTRUIR:
    POST /hitl/responder { interruptId, tipo: RECONSTRUIR, notas_rebuild: "string" }
    API persiste notas via MCP Tool Contexto
    ainvoke(Command(resume={notas_rebuild}))
    Todos los workers regeneran con notas como contexto adicional
    Sub Consistencia re-verifica desde cero (en paralelo con workers)
    Sub Redactor pase final → nuevo interrupt PRD_REVISION

(El LT repite el flujo con otro lote de HUs — nueva invocación = nuevo prdId)

Cuando TODAS las HUs del feature tienen CON_PRD:
  LT hace PATCH /features/{fid}/estado { LISTA_PARA_DESARROLLO } manualmente
  API valida que todas las HistoriaUsuario.estado = CON_PRD
    — si alguna HU no: HTTP 422 con lista de HUs pendientes
    — si todas CON_PRD: UPDATE estadoFlujo=LISTA_PARA_DESARROLLO
```

---

## Tareas Atómicas a Implementar

### 1. Base de Datos y Modelos (shared-core)

- [ ] **Modelo SQLAlchemy**: `PRD`
  ```python
  id: UUID,
  feature_id: UUID FK,
  hu_ids: list[UUID] (JSONB),           # HUs del lote que cubre este PRD
  contenido_markdown: str,
  conflictos_json: dict (JSONB),        # { detectados[], resueltos[], excluidos[] }
  version: int,                         # incrementa con cada regeneración
  estado: Enum(EN_CONSTRUCCION, EN_REVISION_LT, APROBADO),
  feedback_revision: Optional[str],     # notas del LT en REVISION_PUNTUAL/RECONSTRUIR
  tipo_feedback: Optional[str],         # "REVISION_PUNTUAL" | "RECONSTRUIR"
  created_at: datetime,
  updated_at: datetime
  ```
- [ ] **Modelo SQLAlchemy**: `ComentarioPRD`
  ```python
  id: UUID, prd_id: UUID FK,
  seccion: str,                         # nombre de la sección comentada
  comentario: str,
  estado: Enum(ABIERTO, RESUELTO)
  ```
- [ ] Generar y aplicar migraciones Alembic.

### 2. Main API (FastAPI Gateway)

**Endpoints de PRD:**
- [ ] `POST /features/{fid}/prds/generar` — Body `{ huIds: UUID[] }`. Crea PRD en BD (estado `EN_CONSTRUCCION`). Lanza Grafo 4 via BackgroundTasks con `thread_id=prdId`.
- [ ] `GET /features/{fid}/prds` — Lista todos los PRDs de la feature con estado.
- [ ] `GET /prds/{prdId}` — Detalle del PRD incluyendo `contenidoMarkdown`, `conflictosJson`.
- [ ] `PUT /prds/{prdId}` — Edición manual del LT (solo en estado `EN_REVISION_LT`).
- [ ] `GET/POST/PATCH /prds/{prdId}/comentarios/{cid}` — CRUD ComentarioPRD.

**Endpoints de estado y HITL:**
- [ ] `PATCH /features/{fid}/estado` → `LISTA_PARA_DESARROLLO` — Valida todas las HUs en `CON_PRD`; retorna HTTP 422 con HUs pendientes si no.
- [ ] `GET /features/{fid}/hitl/stream` — SSE relay de interrupts `PRD_REVISION`.
- [ ] `POST /features/{fid}/hitl/responder` — Body incluye `tipo: "APROBACION" | "REVISION_PUNTUAL" | "RECONSTRUIR"`. API:
  - Para APROBACION: PATCH PRD `estado=APROBADO`, PATCH HUs del lote `estado=CON_PRD`, reanuda grafo.
  - Para REVISION_PUNTUAL / RECONSTRUIR: persiste comentarios/notas via MCP Tool Contexto, reanuda grafo.

### 3. MCP Server — Herramientas (Grafo 4)

| Tool MCP | Operación | Quién | Momento |
|---|---|---|---|
| Tool GI | GET GI_FINAL | Orquestador, workers, Sub Consistencia | Inicio del grafo y antes de cada ciclo |
| Tool Plan y HU | GET HISTORIA_USUARIO (lote) | Orquestador | Inicio — HUs seleccionadas por el LT |
| Tool Plan y HU | GET HISTORIA_USUARIO (todas) | Orquestador | Inicio — para Sub Consistencia |
| Tool Plan y HU | PUT HISTORIA_USUARIO estado=CON_PRD | API Backend (no el grafo) | Al aprobar PRD — canal aplicación |
| Tool PRD | POST PRD | Orquestador | Primer ciclo — crear PRD inicial |
| Tool PRD | PUT PRD { conflictosJson } | Orquestador | Tras mapa de Sub Consistencia |
| Tool PRD | PUT PRD { contenidoMarkdown, estado: EN_REVISION_LT } | Sub Redactor | Tras pase final |
| Tool PRD | GET PRD (todos del feature) | Sub Consistencia, Orquestador | Para detectar conflictos con PRDs previos |
| Tool Contexto | UPSERT CONTEXTO_SESION | Orquestador | Tras cada ciclo de generación |
| Tool Contexto | UPSERT CONTEXTO_SESION | API Backend | Al persistir comentarios del LT |
| Tool Contexto | GET CONTEXTO_SESION | Workers, Sub Consistencia | Antes de cada ciclo |
| Tool InterruptHITL | POST PRD_REVISION | Orquestador | Antes de cada pausa LT |
| Tool InterruptHITL | PUT RESPONDIDO | API Backend | Al recibir respuesta del LT |
| Tool InterruptHITL | PUT PROCESADO | Orquestador | Tras aprobación (fin del grafo) |

**ACL — tipos permitidos para Grafo 4:**

| Tipo de artefacto | Permiso |
|---|---|
| `PRD` | ✓ escritura |
| `InterruptHITL` tipo `PRD_REVISION` | ✓ escritura |
| `ADR` tipo `DECISION_IMPLEMENTACION` | ✓ escritura |
| `GI_FINAL`, `HISTORIA_USUARIO`, `PLAN_DESARROLLO` | ✓ solo lectura |
| `GI_FINAL` (escritura), `ADR FORMAL`, `NFR`, `COMPONENTE_TECNICO` | ✗ rechazado (403) |

### 4. Microservicio Independiente: Grafo 4 (LangGraph + uv)

- [ ] `uv init grafo-4` — microservicio independiente.
- [ ] FastAPI interno en **Puerto 8005** con endpoints:
  - `POST /lanzar` — recibe `prdId` + `huIds[]`.
  - `POST /reanudar` — recibe `thread_id=prdId` + `Command(resume=...)`.
- [ ] **Checkpointer PostgreSQL**: `thread_id = prdId` (un checkpoint por PRD, no por feature).
- [ ] **Nodos LangGraph**:
  - `orquestador`: Lee contexto via MCP (TOON). Despacha 7 workers + Sub Consistencia en paralelo via Send API. Combina secciones + mapa de conflictos. Invoca Sub Crítico. Si problemas: despacha solo workers afectados + Sub Consistencia. Si ok: invoca Sub Redactor. Gestiona las 3 rutas de feedback del LT.
  - `worker_arquitecto`: Consistencia arquitectural, puntos de integración, patrones de diseño aplicados, dependencias entre HUs del lote.
  - `worker_backend`: API Spec completa, lógica de negocio paso a paso, casos de error, acceso a datos.
  - `worker_frontend`: Especificación de componentes, flujos de pantalla, gestión de estado en cliente, llamadas a API, estados de UI.
  - `worker_qa`: Criterios de aceptación expandidos por HU, escenarios adicionales, Definition of Done verificable.
  - `worker_ux`: Flujos de usuario paso a paso, wireframes descriptivos, todos los estados de UI, accesibilidad WCAG.
  - `worker_datos`: Cambios de esquema, scripts de migración, validaciones de integridad, seeds e inicialización.
  - `worker_seguridad`: Matriz de autorización por endpoint, validaciones de entrada, manejo de datos sensibles, vectores de ataque mitigados.
  - `sub_consistencia`: Corre en **paralelo** con workers. Lee todos los PRDs existentes + todas las HUs de la feature. Produce mapa de conflictos JSON. Siempre produce respuesta explícita (si no hay conflictos: declara "Sin conflictos detectados" con justificación).
  - `sub_critico`: Evalúa 13 criterios de completitud. Bloquea paso a Sub Redactor hasta cero ítems abiertos y todos los conflictos en estado `resueltos` o `excluidos`.
  - `sub_redactor`: Corre **secuencial al final**. No añade ni elimina requisitos técnicos. Solo edita lenguaje y estructura. Persiste PRD final en MCP.
  - Nodo de pausa `PRD_REVISION`: `interrupt()` de LangGraph con `thread_id=prdId`.

**Formato del mapa de conflictos (Sub Consistencia):**
```json
{
  "detectados": [
    {
      "id": "CONF-1",
      "tipo": "DUPLICACION | CONTRADICCION_CONTRATO | CONTRADICCION_COMPORTAMIENTO | SOLAPAMIENTO_FRONTERAS | INCONSISTENCIA_DATOS",
      "descripcion": "string — qué conflicto",
      "referenciaA": "string — PRD o HU origen",
      "referenciaB": "string — PRD o HU que conflictúa",
      "seccionAfectada": "string",
      "propuestaResolucion": "string"
    }
  ],
  "resueltos": [],
  "excluidos": []
}
```

**Criterios de completitud del Sub Crítico (13 ítems):**

| # | Criterio | Sección propietaria |
|---|---|---|
| 1 | Consistencia arquitectural con ADRs del GI Final sin divergencias no justificadas | Sub Arquitecto |
| 2 | API Spec completa: todos los endpoints con request/response schemas y códigos de error | Sub Backend |
| 3 | Lógica de negocio cubierta: cada regla del GI Final tiene implementación explícita | Sub Backend |
| 4 | Criterios de aceptación por HU expandidos y verificables | Sub QA |
| 5 | Definition of Done concreto y verificable por HU | Sub QA |
| 6 | Flujos de usuario paso a paso completos | Sub UX |
| 7 | Todos los estados de UI (carga, error, vacío, éxito) descritos | Sub UX / Sub Frontend |
| 8 | Especificación de componentes con props/outputs/estados internos | Sub Frontend |
| 9 | Cambios de esquema y scripts de migración completos | Sub Datos |
| 10 | Matriz de autorización completa por endpoint | Sub Seguridad |
| 11 | Cero conflictos sin resolver en mapa de Sub Consistencia | Sub Consistencia |
| 12 | Cero TBDs sin responsable y sin plazo en todo el documento | — (siempre) |
| 13 | Cero interfaces indefinidas o secciones ambiguas | — (siempre) |

### 5. Frontend Angular — Pantallas S9, S10, S11

**Servicios:**
- [ ] `PrdService` — `POST /prds/generar`, `GET /prds/{id}`, `PUT /prds/{id}`, CRUD comentarios.
- [ ] `HitlService` — SSE a `/features/{fid}/hitl/stream`; `POST /hitl/responder`.

**Pantalla S9 — HU_APROBADAS (Frame `VxzXZ`)**
- [ ] Lista de HUs con estado (`APROBADA`, `CON_PRD`). Badge visual por estado.
- [ ] Selector múltiple de HUs: checkboxes para seleccionar el lote.
- [ ] Botón "Generar PRD" (visible para LT, activo si al menos 1 HU seleccionada) → `POST /features/{fid}/prds/generar { huIds[] }`.
- [ ] Indicador visual cuando todas las HUs tienen `CON_PRD` → habilita botón "Marcar lista para desarrollo".
- [ ] Botón "Marcar lista para desarrollo" → `PATCH /features/{fid}/estado { LISTA_PARA_DESARROLLO }`.

**Pantalla S10 — PRD VIEWER (Frame `6gdTc`)**
- [ ] Monitor en tiempo real: al lanzar el grafo, SSE muestra avance ("Sub Backend: redactando API Spec...", "Sub Consistencia: verificando conflictos con PRD-001...").
- [ ] Al llegar el interrupt `PRD_REVISION` via SSE: navegar a vista de revisión del PRD.
  - **Lector Markdown**: renderiza `contenidoMarkdown` con librería de renderizado Markdown.
  - **Panel de conflictos**: mapa de conflictos del Sub Consistencia expandible por tipo.
  - **Modo edición**: el LT puede editar el Markdown directamente via `PUT /prds/{prdId}` (solo en estado `EN_REVISION_LT`).
  - **Panel de comentarios**: formulario para añadir `ComentarioPRD` por sección (`POST /prds/{prdId}/comentarios`).
- [ ] **Tres botones de feedback**:
  - "Aprobar PRD" → `POST /hitl/responder { tipo: APROBACION }`.
  - "Revisión puntual" → muestra selector de secciones + textarea por sección → `POST /hitl/responder { tipo: REVISION_PUNTUAL, comentarios_por_seccion[] }`.
  - "Reconstruir" → textarea de notas generales → `POST /hitl/responder { tipo: RECONSTRUIR, notas_rebuild }`.

**Pantalla S11 — LISTA_PARA_DESARROLLO (Frame `0cs8x`)**
- [ ] Vista de confirmación: feature marcada como lista para desarrollo.
- [ ] Resumen de artefactos generados: conteo de HUs, PRDs, ADRs, NFRs.
- [ ] Enlace al Visor de Artefactos (S12).

---

## Operaciones API Backend

| Endpoint | Quién lo llama | Qué hace |
|---|---|---|
| `POST /features/{fid}/prds/generar` | Portal (LT) | Crea PRD en BD; lanza Grafo 4 con `thread_id=prdId` |
| `GET /features/{fid}/hitl/stream` | Portal (SSE) | Relay del interrupt `PRD_REVISION` |
| `POST /features/{fid}/hitl/responder` | Portal (LT) | Persiste respuesta (APROBACION/REVISION/RECONSTRUIR); actualiza BD; reanuda grafo |
| `PATCH /features/{fid}/estado` → `LISTA_PARA_DESARROLLO` | Portal (LT) | Valida todas HUs con `CON_PRD`; HTTP 422 con lista de HUs pendientes si no |

**Al aprobar PRD (Ruta A) la API hace directamente en BD (canal aplicación):**
```sql
UPDATE prd SET estado='APROBADO' WHERE id=prdId;
UPDATE historia_usuario SET estado='CON_PRD' WHERE id IN (prd.hu_ids);
```

---

## Operaciones SQL (vía API Backend — los agentes nunca acceden a SQL directamente)

| Operación SQL | Cuándo |
|---|---|
| `INSERT prd(featureId, huIds, estado=EN_CONSTRUCCION, version=1)` | Al recibir `POST /prds/generar` |
| `UPDATE prd SET conflictos_json=...` | Via MCP Tool PRD al persistir mapa de Sub Consistencia |
| `UPDATE prd SET contenido_markdown=..., estado=EN_REVISION_LT` | Via MCP Tool PRD tras pase del Sub Redactor |
| `UPDATE prd SET estado=APROBADO` | Al recibir APROBACION del LT (canal aplicación) |
| `UPDATE historia_usuario SET estado=CON_PRD WHERE id IN (...)` | En la misma transacción que la aprobación del PRD (canal aplicación) |
| `UPDATE feature SET estadoFlujo=LISTA_PARA_DESARROLLO` | Al recibir `PATCH /estado` del LT con todas HUs en `CON_PRD` |

---

## Checklist de Verificación

- [ ] Grafo 4 arranca en puerto 8005 sin errores. `thread_id = prdId` (no featureId) en el checkpointer.
- [ ] `POST /features/{fid}/prds/generar` crea el PRD en BD y lanza el grafo sin cambiar `estadoFlujoFeature`.
- [ ] Sub Consistencia corre en paralelo con los 7 workers (no después de ellos).
- [ ] Mapa de conflictos en formato `{ detectados[], resueltos[], excluidos[] }` se persiste en BD via MCP.
- [ ] Sub Redactor solo corre cuando Sub Crítico confirma cero ítems abiertos y cero conflictos sin resolver.
- [ ] SSE relay: portal S10 recibe interrupt `PRD_REVISION` via `/hitl/stream`.
- [ ] Portal S10 renderiza el Markdown del PRD correctamente.
- [ ] Ruta REVISION_PUNTUAL: solo re-ejecutan los workers dueños de las secciones comentadas.
- [ ] Ruta RECONSTRUIR: todos los workers regeneran con las notas como contexto.
- [ ] Al APROBADO: API actualiza PRD → `APROBADO` y HUs del lote → `CON_PRD` en BD (no el grafo).
- [ ] `PATCH LISTA_PARA_DESARROLLO` con HUs sin `CON_PRD` retorna HTTP 422 con lista de HUs pendientes.
- [ ] El flujo puede invocarse N veces (lotes distintos de HUs) con `thread_id` distintos.

---

## Evaluación de Viabilidad

**Veredicto: Viable (requiere topología avanzada)**

- **`thread_id = prdId`**: permite N ejecuciones simultáneas del Grafo 4 sobre la misma feature, cada una con su checkpoint independiente. Soluciona el problema de lotes concurrentes sin colisión de estado.
- **Paralelo converge en secuencial**: workers + Sub Consistencia en paralelo → Sub Crítico → Sub Redactor secuencial. LangGraph implementa esto con `Annotated[dict, operator.add]` o reducers de estado para acumular secciones y el mapa de conflictos, convergiendo en un único pase final.
- **Routing dinámico por feedback**: al reanudar con `Command(resume=comentarios)`, el Orquestador usa las secciones comentadas para filtrar workers via Send API — solo re-ejecuta los propietarios de las secciones afectadas.
- **Sub Consistencia como agente paralelo no bloqueante**: su output (mapa de conflictos) es un artefacto propio que el Orquestador espera junto con los outputs de los workers antes de invocar al Sub Crítico. LangGraph maneja este fan-out/fan-in nativo.
- **Tres rutas de feedback con `Command(resume=...)`**: LangGraph puede recibir distintos tipos de payload en el `resume` — el Orquestador usa el campo `tipo` para decidir el routing.
