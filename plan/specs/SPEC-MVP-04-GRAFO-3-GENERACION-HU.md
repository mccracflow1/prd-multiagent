# SPEC-MVP-04: Grafo 3 — Generación de Historias de Usuario
> **Gestor de Proyecto** — Especificación Detallada de Implementación

| Campo | Valor |
|---|---|
| **MVP** | MVP-04 |
| **Estado Entrada** | `REQ_TECNICOS_APROBADOS` (PO inicia la generación de HUs) |
| **Estado Salida** | `HU_APROBADAS` (PO aprueba todas las HUs via PATCH) |
| **Estimación Total** | 55–70 h |
| **Riesgo** | 🔴 MEDIO |
| **Actor HITL** | PO (Product Owner) |
| **Pantallas Portal** | S8 · GENERANDO_HU (Frame `8g0b2`) — S9 · HU_APROBADAS (Frame `VxzXZ`) |
| **Prerequisito** | MVP-03 completado y verificado |
| **Referencia** | `plan/agents/AGENT-MVP-04-GRAFO-3-GENERACION-HU.md` |

---

## Conceptos Clave

- **Flujo secuencial-paralelo**: Sub Planificador corre PRIMERO (secuencial); workers no arrancan hasta que el PO aprueba el plan
- **Sub QA como propietario exclusivo de Gherkin**: completa criterios de TODAS las HUs (no solo las propias)
- **3 interrupts HITL**: `PLAN_REVISION` + `HU_REVISION` + `HU_SET_LISTO`
- **Iteración selectiva**: solo re-ejecutan los workers propietarios de HUs marcadas `EN_ITERACION`
- **`HU_APROBADAS`** lo hace el PO via PATCH — no el grafo

---

## Descomposición en Etapas

```
Etapa 1 → Etapa 2 → Etapa 3 → Etapa 4
DB+API     MCP Tools  LangGraph  Angular S8/S9
(12-15h)  (10-12h)   (20-25h)   (13-18h)
```

---

## Etapa 1 — Modelos BD + Endpoints API

**Objetivo:** Modelos de dominio y endpoints para PlanDesarrollo, HU, Gherkin.

**Estimación:** 12–15 h  
**Responsable sugerido:** Backend Dev #1  
**Prerequisito:** MVP-03 Etapa 1

### Tareas

#### 1.1 Nuevos Modelos SQLAlchemy

- [ ] **`PlanDesarrollo`**:
  ```python
  id: UUID PK, feature_id: UUID FK(features),
  titulo: str, descripcion: str,
  objetivos: list[dict] JSONB,    # [{id, descripcion, componentes_relacionados[]}]
  componentes: list[dict] JSONB,  # [{nombre, dominio, dependencias[], workers_asignados[]}]
  aprobado_por: Optional[str],    # "PO"
  aprobado_en: Optional[datetime]
  ```

- [ ] **`HistoriaUsuario`** (confirmar de MVP-00 o crear):
  ```python
  id: UUID PK, feature_id: UUID FK, plan_desarrollo_id: UUID FK nullable,
  titulo: str, como: str, quiero: str, para: str,
  criterios_aceptacion_json: list[dict] JSONB,  # criterios Gherkin
  componente: str,
  dependencias: list[UUID] JSONB,
  worker_responsable: str,
  estado: Enum(BORRADOR,PENDIENTE_REVISION,APROBADA,EN_ITERACION,CON_PRD) default BORRADOR,
  comentario_po: Optional[str],
  version: int default 1,
  creado_en: datetime, actualizado_en: datetime
  ```

- [ ] **`CriterioGherkin`**:
  ```python
  id: UUID PK, hu_id: UUID FK(historias_usuario),
  escenario: Enum(EXITOSO,ERROR,REGLA_NEGOCIO),
  dado: str, cuando: str, entonces: str
  ```

- [ ] Generar migración Alembic: `alembic revision --autogenerate -m "add_grafo3_models"`
- [ ] Aplicar y verificar en pgAdmin

#### 1.2 Endpoints Main API — Dominio HU

- [ ] **`GET /features/{fid}/planes`** — lista planes de desarrollo
- [ ] **`GET/POST /features/{fid}/planes/{pid}`** — CRUD PlanDesarrollo
- [ ] **`PUT /features/{fid}/planes/{pid}`** — actualizar plan (ej: aprobación PO)

- [ ] **`GET /planes/{pid}/hus`** — lista todas las HUs de un plan
- [ ] **`GET/POST /planes/{pid}/hus/{huid}`** — CRUD HistoriaUsuario
- [ ] **`PUT /planes/{pid}/hus/{huid}`** — actualizar HU (incluye estado, comentario_po)
- [ ] **`DELETE /planes/{pid}/hus/{huid}`** — eliminar HU

- [ ] **`GET /hus/{huid}/gherkins`** — lista criterios Gherkin de una HU
- [ ] **`POST /hus/{huid}/gherkins`** — crear criterio Gherkin
- [ ] **`PUT /hus/{huid}/gherkins/{gid}`** — actualizar criterio
- [ ] **`DELETE /hus/{huid}/gherkins/{gid}`** — eliminar criterio

- [ ] **`PATCH /historias/{hid}`** — el PO actualiza `estado` y `comentario_po` directamente en BD (canal aplicación):
  ```
  Body: { estado: "APROBADA"|"EN_ITERACION", comentario_po?: str }
  UPDATE historia_usuario SET estado=?, comentario_po=?, actualizado_en=now
  ```

#### 1.3 Endpoints Main API — Estado y HITL

- [ ] **`PATCH /features/{fid}/estado` → `GENERANDO_HU`**:
  ```
  Actor: PO
  UPDATE feature SET estado_flujo=GENERANDO_HU
  add_task(lanzar_grafo_3, thread_id=feature_id)
  ```

- [ ] **`PATCH /features/{fid}/estado` → `HU_APROBADAS`**:
  ```
  Actor: PO (tras interrupt HU_SET_LISTO)
  Validación: SELECT COUNT(*) FROM historia_usuario WHERE feature_id=fid AND estado != 'APROBADA'
    Si > 0: HTTP 422 { "detail": "HUs pendientes de aprobación", "hu_ids_pendientes": [...] }
    Si = 0: UPDATE feature SET estado_flujo=HU_APROBADAS
  ```

- [ ] **Función `lanzar_grafo_3`** en `services/grafos.py`
- [ ] **Función `reanudar_grafo_3`** en `services/grafos.py`

### Criterios de Aceptación — Etapa 1

- [ ] Tablas `plan_desarrollo`, `historia_usuario`, `criterio_gherkin` en BD
- [ ] CRUD completo de HU y Gherkin via API
- [ ] `PATCH GENERANDO_HU` lanza Grafo 3
- [ ] `PATCH HU_APROBADAS` con HUs pendientes → HTTP 422 con lista
- [ ] `PATCH /historias/{hid}` actualiza estado y comentario en BD directamente

---

## Etapa 2 — Herramientas MCP para Grafo 3

**Objetivo:** Tools que el Sub Planificador, workers y Sub Crítico del Grafo 3 necesitan.

**Estimación:** 10–12 h  
**Responsable sugerido:** Backend Dev #2  
**Prerequisito:** Etapa 1

### Tareas

#### 2.1 Tool: Lectura del GI Final

- [ ] **`leer_gi_final`** (ACL: todos los grafos):
  ```
  Params: feature_id
  Retorna: TOON del GI Final más reciente (con NFRs, ADRs, ComponentesTécnicos)
  ```

#### 2.2 Tools: Plan de Desarrollo

- [ ] **`crear_plan_desarrollo`** (ACL: GRAFO_3):
  ```
  Params: feature_id, titulo, descripcion, objetivos[], componentes[]
  Acción: INSERT plan_desarrollo
  Retorna: TOON { plan_id }
  ```

- [ ] **`actualizar_plan_desarrollo`** (ACL: GRAFO_3):
  ```
  Params: plan_id, campos actualizados
  Acción: UPDATE plan_desarrollo
  ```

#### 2.3 Tools: Historias de Usuario

- [ ] **`crear_historias_usuario_batch`** (ACL: GRAFO_3):
  ```
  Params: feature_id, plan_id, hus: list[HUPayload]
  HUPayload: { titulo, como, quiero, para, criterios_aceptacion[], componente,
               dependencias[], worker_responsable }
  Acción: INSERT historia_usuario × N
  Retorna: TOON { hu_ids: [...] }
  ```

- [ ] **`actualizar_historias_usuario_batch`** (ACL: GRAFO_3):
  ```
  Params: hus_actualizar: [{ hu_id, campos_actualizar }]
  Acción: UPDATE historia_usuario × N con version++ por cada una
  ```

- [ ] **`leer_historias_por_estado`** (ACL: GRAFO_3):
  ```
  Params: feature_id, estado
  Retorna: TOON con HUs filtradas por estado (ej: EN_ITERACION)
  ```

#### 2.4 Tools: Interrupts HITL

- [ ] **`crear_interrupt_plan_revision`** (tipo: `PLAN_REVISION`, ACL: GRAFO_3):
  ```
  Params: feature_id, plan_id, resumen_plan_toon
  Emite SSE al canal feature_id
  ```

- [ ] **`crear_interrupt_hu_revision`** (tipo: `HU_REVISION`, ACL: GRAFO_3):
  ```
  Params: feature_id, hu_ids[]
  Emite SSE con lista de HUs para revisión
  ```

- [ ] **`crear_interrupt_hu_set_listo`** (tipo: `HU_SET_LISTO`, ACL: GRAFO_3):
  ```
  Params: feature_id, total_hus_aprobadas
  Emite SSE de confirmación de aprobación total
  ```

### Criterios de Aceptación — Etapa 2

- [ ] `crear_historias_usuario_batch` persiste todas las HUs en BD
- [ ] `crear_interrupt_plan_revision` emite SSE correctamente
- [ ] ACL rechaza `GI_FINAL`, `NFR`, `COMPONENTE_TECNICO` (escritura) para GRAFO_3 con HTTP 403
- [ ] `leer_gi_final` retorna TOON con NFRs + ADRs + ComponentesTécnicos

---

## Etapa 3 — Microservicio Grafo 3 (LangGraph)

**Objetivo:** Sub Planificador secuencial + workers paralelos + loop de revisión de HUs.

**Estimación:** 20–25 h  
**Responsable sugerido:** Backend Dev #2  
**Prerequisito:** Etapas 1 y 2

### Tareas

#### 3.1 Inicialización del microservicio

- [ ] `uv init grafo-3` en `/grafo-3`
- [ ] Puerto: 8004
- [ ] Estructura con `nodes/sub_planificador.py` + `nodes/workers/` (7 archivos)

#### 3.2 Definición del Estado

```python
class Grafo3State(TypedDict):
    feature_id: str
    gi_final_toon: str
    plan_id: Optional[str]
    plan_aprobado: bool
    plan_activacion: dict[str, str]
    ronda_actual: int
    contexto_acumulado: str
    hus_generadas: list[dict]          # HUs acumuladas
    hus_en_iteracion: list[str]        # IDs de HUs marcadas EN_ITERACION
    items_abiertos: list[dict]
    interrupt_id: Optional[str]
    tipo_interrupt_activo: Optional[str]
```

#### 3.3 Sub Planificador (nodo secuencial)

- [ ] Lee GI Final en TOON via `leer_gi_final`
- [ ] Prompt: "Descompón el GI Final en objetivos funcionales y componentes de desarrollo por dominio. Para cada componente especifica: nombre, dominio (backend/frontend/qa/ux/seguridad/devops/datos), descripción, dependencias entre componentes."
- [ ] LLM genera plan estructurado
- [ ] Persiste via `crear_plan_desarrollo` en MCP
- [ ] Emite interrupt `PLAN_REVISION` via `crear_interrupt_plan_revision`
- [ ] `interrupt()` — pausa

#### 3.4 Procesar Aprobación del Plan

- [ ] Leer respuesta del PO
- [ ] Si PO solicita ajuste:
  - Sub Planificador refina el plan con la retroalimentación
  - `actualizar_plan_desarrollo` en MCP
  - Nuevo `PLAN_REVISION` → nuevo interrupt
- [ ] Si PO aprueba:
  - `actualizar_plan_desarrollo` con `aprobado_por=PO, aprobado_en=now`
  - Evaluar plan aprobado → producir plan de activación (ACTIVO/EXCLUIDO por worker)
  - Persistir plan de activación en MCP `upsert_contexto_sesion`

#### 3.5 Workers (7 disponibles)

| Worker | Siempre activo | Genera |
|---|---|---|
| **Sub Dev Backend** | ✓ | HUs de API endpoints, lógica de negocio, acceso a datos, integraciones |
| **Sub QA** | ✓ | **Propietario exclusivo de Gherkin** — completa criterios de TODAS las HUs |
| Sub Dev Frontend | — | HUs de componentes UI, navegación, gestión de estado |
| Sub UX | — | HUs de flujos de usuario, accesibilidad, estados de error/carga |
| Sub Seguridad | — | HUs de autenticación, autorización, validaciones |
| Sub DevOps | — | HUs de CI/CD, infra, monitoreo |
| Sub Datos | — | HUs de migraciones BD, validaciones, seeds |

- [ ] **Regla Sub QA**: recibe las HUs generadas por todos los workers y completa/genera Gherkin. Mínimo 3 por HU: `EXITOSO` + `ERROR` + `REGLA_NEGOCIO`. Si una HU es ambigua: marca `criterioPendiente=true` y comenta al worker propietario.

- [ ] **`worker_dev_backend.py`**: HUs con `workerResponsable="Sub Dev Backend"`, campos completos
- [ ] **`worker_qa.py`**: recibe lista de HUs de todos los workers, genera/completa Gherkin
- [ ] **`worker_dev_frontend.py`**, **`worker_ux.py`**, **`worker_seguridad.py`**, **`worker_devops.py`**, **`worker_datos.py`**: condicionales

#### 3.6 Sub Crítico — 11 Criterios

| # | Criterio | Propietario | Si excluido |
|---|---|---|---|
| 1 | Plan aprobado con objetivos y componentes persistido | Sub Planificador | — |
| 2 | Cada req funcional del GI Final cubierto por ≥1 HU backend | Sub Dev Backend | — |
| 3 | Cada HU tiene ≥3 Gherkin verificables (EXITOSO+ERROR+REGLA_NEGOCIO) | Sub QA | — |
| 4 | Todos los "Entonces" Gherkin son verificables (no ambiguos) | Sub QA | — |
| 5 | HUs de UI cubren estados carga, error y vacío | Sub Dev Frontend | N/A |
| 6 | Flujos usuario, accesibilidad y estados de interacción cubiertos | Sub UX | N/A |
| 7 | HUs de autenticación, autorización y validaciones de seguridad | Sub Seguridad | N/A |
| 8 | HUs de pipelines CI/CD, infra y monitoreo | Sub DevOps | N/A |
| 9 | HUs de migraciones BD, seeds e integridad de datos | Sub Datos | N/A |
| 10 | Sin HUs duplicadas; cada HU trazable a componente del plan | — (siempre) | — |
| 11 | Formato HU completo: titulo, como, quiero, para, criterios, componente, dependencias, workerResponsable | — (siempre) | — |

#### 3.7 Invariante Gherkin (validado antes del interrupt HU_REVISION)

```
Para cada HU en estado PENDIENTE_REVISION:
  assert len(hu.criterios_gherkin) >= 3
  assert any(c.escenario == EXITOSO for c in hu.criterios_gherkin)
  assert any(c.escenario == ERROR for c in hu.criterios_gherkin)
  assert any(c.escenario == REGLA_NEGOCIO for c in hu.criterios_gherkin)
```
Si Sub QA no puede generar Gherkin verificable → marca HU como `EN_ITERACION` con comentario.

#### 3.8 Loop de Revisión de HUs

- [ ] Nodo `generar_hu_batch`: consolida aportes de todos los workers activos + Sub QA. Persiste batch via `crear_historias_usuario_batch`. Emite interrupt `HU_REVISION`. `interrupt()`.
- [ ] Nodo `procesar_revision_hus`:
  - Leer revisiones del PO: `{ hu_id, estado: APROBADA|EN_ITERACION, comentario? }[]`
  - Si hay `EN_ITERACION`:
    - Filtrar workers propietarios de HUs marcadas: `worker_responsable IN (hus_en_iteracion.map(h.worker_responsable))`
    - Solo esos workers re-ejecutan (Send API selectivo)
    - Sub QA re-genera Gherkin de HUs refinadas
    - `actualizar_historias_usuario_batch` en MCP
    - Nuevo interrupt `HU_REVISION`
  - Si todas `APROBADA`:
    - Emit interrupt `HU_SET_LISTO`
    - `interrupt()` final
- [ ] Nodo `confirmar_set_aprobado`:
  - Leer confirmación del PO (ya son solo todas APROBADAS)
  - Grafo termina (END). El PO hace `PATCH /features/{fid}/estado { HU_APROBADAS }` desde el portal.

#### 3.9 FastAPI del microservicio

- [ ] `POST /lanzar` + `POST /reanudar`

### Criterios de Aceptación — Etapa 3

- [ ] Grafo 3 arranca en puerto 8004 sin errores
- [ ] Sub Planificador corre secuencial → produce plan estructurado
- [ ] `POST /hitl/responder { plan_aprobado: true }` reanuda y activa workers
- [ ] Sub QA completa Gherkin de HUs de todos los workers (mín 3 por HU)
- [ ] Sub Crítico detecta y bloquea HUs con Gherkin incompleto antes de HU_REVISION
- [ ] Solo el worker propietario de HUs EN_ITERACION re-ejecuta
- [ ] `PATCH HU_APROBADAS` funciona; retorna 422 si alguna HU no está APROBADA

---

## Etapa 4 — Frontend Angular S8 y S9

**Objetivo:** Pantallas de generación de HUs (plan + workers + revisión) y vista de HUs aprobadas.

**Estimación:** 13–18 h  
**Responsable sugerido:** Frontend Dev  
**Prerequisito:** Etapa 3 completada

### Tareas

#### 4.1 Servicios Angular

- [ ] **`HuService`**:
  ```typescript
  getPlanes(fid): Observable<PlanDesarrollo[]>
  getPlan(pid): Observable<PlanDesarrollo>
  getHus(pid): Observable<HistoriaUsuario[]>
  createHu(pid, data): Observable<HistoriaUsuario>
  updateHu(pid, huid, data): Observable<HistoriaUsuario>
  deleteHu(pid, huid): Observable<void>
  patchHuEstado(huid, estado, comentario?): Observable<HistoriaUsuario>
    → PATCH /historias/{huid}
  getGherkins(huid): Observable<CriterioGherkin[]>
  createGherkin(huid, data): Observable<CriterioGherkin>
  updateGherkin(huid, gid, data): Observable<CriterioGherkin>
  deleteGherkin(huid, gid): Observable<void>
  aprobarTodasHus(fid): Observable<Feature>
    → PATCH /features/{fid}/estado { HU_APROBADAS }
  ```

#### 4.2 Pantalla S8 — GenerandoHuComponent

Ruta: `/features/:fid/generando-hu`

**Fase 1 — Plan en revisión (interrupt PLAN_REVISION)**:
- [ ] Al recibir SSE `PLAN_REVISION`: mostrar plan del Sub Planificador
  - Lista de objetivos funcionales con descripción
  - Árbol de componentes por dominio con dependencias (visualmente)
- [ ] Botón "Solicitar ajuste": input libre → `POST /hitl/responder { interrupt_id, tipo: AJUSTE, ajuste: "..." }`
- [ ] Botón "Aprobar Plan": `POST /hitl/responder { interrupt_id, plan_aprobado: true }`

**Fase 2 — Workers corriendo (entre aprobación y primer HU_REVISION)**:
- [ ] Monitor en tiempo real: `SseStatusIndicatorComponent` con texto dinámico
  - Eventos SSE `on_tool_end` muestran avance por worker
  - Ejemplo: "Sub Dev Backend: generando HU para endpoint POST /items..."
- [ ] Las HUs aparecen en tiempo real via polling cada 3s a `GET /planes/{pid}/hus`

**Fase 3 — HUs en revisión (interrupt HU_REVISION)**:
- [ ] Al recibir SSE `HU_REVISION`: mostrar lista interactiva de HUs con estado `PENDIENTE_REVISION`
  - Por cada HU:
    - Cabecera: título + worker responsable + badge componente
    - Body: "Como [rol] / Quiero [acción] / Para [beneficio]"
    - Criterios Gherkin expandibles: escenario (badge), Dado, Cuando, Entonces
    - Toggle: `APROBADA` / `EN_ITERACION`
    - Si `EN_ITERACION`: textarea de comentario para el worker
- [ ] Botón "Enviar Revisión" → `POST /hitl/responder { interrupt_id, revisiones: [{hu_id, estado, comentario}] }`

#### 4.3 Pantalla S9 — HuAprobadasComponent

Ruta: `/features/:fid/hu-aprobadas`

- [ ] Al recibir SSE `HU_SET_LISTO`: navegar automáticamente a S9
- [ ] Lista completa de HUs aprobadas con badge de estado (APROBADA / CON_PRD)
- [ ] Expansor por HU: muestra criterios Gherkin completos (tabla Escenario/Dado/Cuando/Entonces)
- [ ] **Editor de HU**: formulario para editar `titulo`, `como`, `quiero`, `para` via `PUT /planes/{pid}/hus/{huid}`
- [ ] **Editor de Gherkin**: añadir/modificar/eliminar criterios via CRUD `/hus/{huid}/gherkins/{gid}`
- [ ] **Selector múltiple**: checkboxes para seleccionar HUs para Generar PRD (prep para MVP-05)
- [ ] **Botón "Generar PRD"** (visible para LT, inactivo hasta MVP-05): placeholder con tooltip

### Criterios de Aceptación — Etapa 4

- [ ] Portal S8 muestra plan de Sub Planificador via SSE
- [ ] PO puede aprobar o solicitar ajuste del plan
- [ ] HUs aparecen en tiempo real durante generación
- [ ] PO puede marcar EN_ITERACION con comentario; solo el worker propietario re-ejecuta
- [ ] En S9: CRUD de HU y Gherkin funcional via Main API
- [ ] Botón "Aprobar todas HUs" disponible tras `HU_SET_LISTO`

---

## Checklist Global de MVP-04

| # | Verificación |
|---|---|
| 1 | Grafo 3 arranca en puerto 8004 sin errores |
| 2 | Sub Planificador produce plan estructurado (objetivos + componentes) |
| 3 | `plan_aprobado: true` reanuda el grafo y activa plan de activación de workers |
| 4 | SSE relay: portal S8 recibe PLAN_REVISION y HU_REVISION |
| 5 | Sub QA completa Gherkin de HUs de todos los workers (mín 3 por HU) |
| 6 | Sub Crítico bloquea HUs con Gherkin incompleto antes de HU_REVISION |
| 7 | PO puede marcar EN_ITERACION + comentario; solo worker propietario re-ejecuta |
| 8 | HUs refinadas reemplazadas en MCP y BD |
| 9 | PATCH HU_APROBADAS funciona; 422 si alguna HU sin estado APROBADA |
| 10 | CRUD de HU y Gherkin via Main API funcional en portal S9 |

---

## Dependencias entre Etapas

```
Etapa 1 (DB + API) ─────────────────────┐
                                         │
Etapa 2 (MCP Tools) ────────────────────┤
         │                               │
         └──── Etapa 3 (LangGraph) ──────┤
                                         │
                                    Etapa 4 (Angular)
```
