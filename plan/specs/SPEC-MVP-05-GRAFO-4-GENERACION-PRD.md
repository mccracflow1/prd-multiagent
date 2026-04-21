# SPEC-MVP-05: Grafo 4 — Generación de PRD
> **Gestor de Proyecto** — Especificación Detallada de Implementación

| Campo | Valor |
|---|---|
| **MVP** | MVP-05 |
| **Estado Entrada** | `HU_APROBADAS` (LT selecciona HUs y genera PRD) |
| **Estado Salida** | `LISTA_PARA_DESARROLLO` (LT hace PATCH manual cuando todas HUs tienen CON_PRD) |
| **Estimación Total** | 65–80 h |
| **Riesgo** | 🔴 ALTO |
| **Actor HITL** | LT (Líder Técnico) |
| **Pantallas Portal** | S9 · HU_APROBADAS (Frame `VxzXZ`) — S10 · PRD VIEWER (Frame `6gdTc`) — S11 · LISTA_PARA_DESARROLLO (Frame `0cs8x`) |
| **Prerequisito** | MVP-04 completado y verificado |
| **Referencia** | `plan/agents/AGENT-MVP-05-GRAFO-4-GENERACION-PRD.md` |

---

## Conceptos Clave

- **`thread_id = prdId`** (no featureId): cada PRD tiene su propio checkpoint; N invocaciones paralelas posibles
- **Invocable N veces**: LT selecciona distintos lotes de HUs; un PRD por lote
- **Sub Consistencia en paralelo con workers** (no después): detecta conflictos con PRDs existentes
- **Sub Redactor secuencial al final**: solo cuando Sub Crítico confirma cero ítems y cero conflictos
- **3 rutas de feedback**: APROBADO, REVISION_PUNTUAL (por sección), RECONSTRUIR (todo)
- **Feature permanece en `HU_APROBADAS`** durante toda la generación de PRDs

---

## Descomposición en Etapas

```
Etapa 1 → Etapa 2 → Etapa 3 → Etapa 4 → Etapa 5
DB+API     MCP Tools  Workers+   Sub       Angular
           (10-12h)   SubConsis  Crítico+  S9/S10/S11
(15-18h)              (18-22h)   Redactor  (12-16h)
                                 (12-14h)
```

---

## Etapa 1 — Modelos BD + Endpoints API

**Objetivo:** Modelos PRD y ComentarioPRD; endpoints para generación y ciclo de vida del PRD.

**Estimación:** 15–18 h  
**Responsable sugerido:** Backend Dev #1  
**Prerequisito:** MVP-04 Etapa 1

### Tareas

#### 1.1 Nuevos Modelos SQLAlchemy

- [ ] **`PRD`** (confirmar de MVP-00 o crear/ampliar):
  ```python
  id: UUID PK, feature_id: UUID FK(features),
  hu_ids: list[UUID] JSONB,              # HUs del lote que cubre este PRD
  titulo: str nullable,
  contenido_markdown: str nullable,
  conflictos_json: dict JSONB nullable,  # { detectados[], resueltos[], excluidos[] }
  version: int default 1,
  estado: Enum(EN_CONSTRUCCION,EN_REVISION_LT,APROBADO) default EN_CONSTRUCCION,
  feedback_revision: str nullable,
  tipo_feedback: str nullable,           # REVISION_PUNTUAL | RECONSTRUIR
  aprobado_por: str nullable,
  aprobado_en: datetime nullable,
  creado_en: datetime, actualizado_en: datetime
  ```

- [ ] **`ComentarioPRD`**:
  ```python
  id: UUID PK, prd_id: UUID FK(prds),
  seccion: str,                 # nombre de la sección comentada
  comentario: str,
  estado: Enum(ABIERTO,RESUELTO) default ABIERTO
  ```

- [ ] Generar migración Alembic: `alembic revision --autogenerate -m "add_grafo4_models"`
- [ ] Aplicar y verificar

#### 1.2 Endpoints Main API — PRD

- [ ] **`POST /features/{fid}/prds/generar`**:
  ```
  Actor: LT
  Body: { hu_ids: UUID[] }
  Validación: todas las HUs existen y tienen estado=APROBADA
  Lógica:
    INSERT prd { feature_id, hu_ids, estado=EN_CONSTRUCCION, version=1 }
    add_task(lanzar_grafo_4, thread_id=prd_id, hu_ids=hu_ids, feature_id=feature_id)
  Retorna: { prd_id, feature_id, estado }
  NOTA: NO modifica estadoFlujoFeature
  ```

- [ ] **`GET /features/{fid}/prds`** — lista todos los PRDs de la feature con estado
- [ ] **`GET /prds/{prd_id}`** — detalle del PRD con `contenido_markdown`, `conflictos_json`
- [ ] **`PUT /prds/{prd_id}`** — edición manual del LT (solo en estado `EN_REVISION_LT`):
  ```
  HTTP 422 si estado != EN_REVISION_LT
  UPDATE prd SET contenido_markdown=?, actualizado_en=now
  ```
- [ ] **`GET/POST /prds/{prd_id}/comentarios`** — CRUD ComentarioPRD
- [ ] **`PATCH /prds/{prd_id}/comentarios/{cid}`** — marcar como RESUELTO

#### 1.3 Endpoints Main API — Estado Feature y HITL

- [ ] **`PATCH /features/{fid}/estado` → `LISTA_PARA_DESARROLLO`**:
  ```
  Actor: LT
  Validación:
    SELECT COUNT(*) FROM historia_usuario WHERE feature_id=fid AND estado != 'CON_PRD'
    Si > 0: HTTP 422 { "detail": "HUs sin PRD", "hu_ids_pendientes": [...] }
    Si = 0: UPDATE feature SET estado_flujo=LISTA_PARA_DESARROLLO
  ```

- [ ] **`POST /features/{fid}/hitl/responder`** — ampliar para los 3 tipos de feedback:
  ```
  Body: { interrupt_id: UUID, tipo: "APROBACION"|"REVISION_PUNTUAL"|"RECONSTRUIR",
          comentarios_por_seccion?: [{seccion, comentario}],
          notas_rebuild?: str }

  Si APROBACION:
    PATCH prd SET estado=APROBADO, aprobado_por=LT, aprobado_en=now
    UPDATE historia_usuario SET estado=CON_PRD WHERE id IN (prd.hu_ids)  ← canal aplicación
    add_task(reanudar_grafo_4, thread_id=prd_id, tipo=APROBACION)

  Si REVISION_PUNTUAL:
    INSERT comentario_prd × N (uno por sección)
    add_task(reanudar_grafo_4, thread_id=prd_id, tipo=REVISION_PUNTUAL, comentarios=[...])

  Si RECONSTRUIR:
    UPDATE prd SET feedback_revision=notas_rebuild, tipo_feedback=RECONSTRUIR
    add_task(reanudar_grafo_4, thread_id=prd_id, tipo=RECONSTRUIR, notas=notas_rebuild)
  ```

- [ ] **Función `lanzar_grafo_4`** en `services/grafos.py`:
  ```python
  await client.post("http://grafo-4:8005/lanzar",
                    json={"prd_id": prd_id, "hu_ids": hu_ids, "feature_id": feature_id})
  ```
- [ ] **Función `reanudar_grafo_4`**:
  ```python
  await client.post("http://grafo-4:8005/reanudar",
                    json={"thread_id": prd_id, "tipo": tipo, "payload": payload})
  ```

### Criterios de Aceptación — Etapa 1

- [ ] Tablas `prd`, `comentario_prd` en BD
- [ ] `POST /prds/generar` crea PRD en BD sin cambiar estadoFlujoFeature
- [ ] Al APROBACION: API actualiza PRD → APROBADO y HUs del lote → CON_PRD
- [ ] `PATCH LISTA_PARA_DESARROLLO` con HUs sin CON_PRD → HTTP 422 con lista
- [ ] `PUT /prds/{prd_id}` rechaza si estado != EN_REVISION_LT

---

## Etapa 2 — Herramientas MCP para Grafo 4

**Objetivo:** Tools para lectura de contexto completo y escritura del PRD.

**Estimación:** 10–12 h  
**Responsable sugerido:** Backend Dev #1 o #2  
**Prerequisito:** Etapa 1

### Tareas

#### 2.1 Tools de Lectura

- [ ] **`leer_hus_lote`** (ACL: GRAFO_4):
  ```
  Params: hu_ids: UUID[]
  Retorna: TOON con HUs del lote + sus criterios Gherkin
  ```

- [ ] **`leer_todas_hus_feature`** (ACL: GRAFO_4):
  ```
  Params: feature_id
  Retorna: TOON comprimido con todas las HUs de la feature (para Sub Consistencia)
  ```

- [ ] **`leer_todos_prds_feature`** (ACL: GRAFO_4):
  ```
  Params: feature_id
  Retorna: TOON con todos los PRDs existentes (para Sub Consistencia detectar duplicaciones)
  ```

- [ ] **`leer_gi_final_completo`** (ACL: todos):
  ```
  Params: feature_id
  Retorna: TOON con GI Final + NFRs + ADRs + ComponentesTécnicos
  ```

#### 2.2 Tools de Escritura PRD

- [ ] **`crear_prd_inicial`** (ACL: GRAFO_4):
  ```
  Params: prd_id (el ID ya creado en BD por la API), secciones_iniciales
  Acción: INSERT artefacto_memoria_agente { tipo=PRD, version=1, payload=secciones }
  ```

- [ ] **`actualizar_prd_conflictos`** (ACL: GRAFO_4):
  ```
  Params: prd_id, conflictos_json: { detectados[], resueltos[], excluidos[] }
  Acción: UPDATE prd SET conflictos_json=? (en BD via MCP)
  ```

- [ ] **`finalizar_prd`** (ACL: GRAFO_4):
  ```
  Params: prd_id, contenido_markdown, estado=EN_REVISION_LT
  Acción: UPDATE prd SET contenido_markdown=?, estado=EN_REVISION_LT
  ```

#### 2.3 Tool: Interrupt PRD_REVISION

- [ ] **`crear_interrupt_prd_revision`** (tipo: `PRD_REVISION`, ACL: GRAFO_4):
  ```
  Params: feature_id, prd_id
  NOTA: usa feature_id como canal SSE (no prd_id) para que el portal lo reciba
  Acción: INSERT interrupt_hitl { tipo=PRD_REVISION }
          Emite SSE al canal feature_id
  ```

### Criterios de Aceptación — Etapa 2

- [ ] `leer_todos_prds_feature` retorna TOON con todos los PRDs en TOON comprimido
- [ ] `finalizar_prd` actualiza estado a EN_REVISION_LT en BD
- [ ] `crear_interrupt_prd_revision` emite SSE al canal correcto (feature_id)
- [ ] ACL rechaza GI_FINAL (escritura), NFR, COMPONENTE_TECNICO para GRAFO_4 con HTTP 403

---

## Etapa 3 — Workers + Sub Consistencia

**Objetivo:** 7 workers en paralelo + Sub Consistencia concurrente detectando conflictos.

**Estimación:** 18–22 h  
**Responsable sugerido:** Backend Dev #2  
**Prerequisito:** Etapas 1 y 2

### Tareas

#### 3.1 Inicialización del microservicio

- [ ] `uv init grafo-4` en `/grafo-4`
- [ ] Puerto: 8005
- [ ] Estructura: `nodes/workers/` (7) + `nodes/sub_consistencia.py` + `nodes/sub_critico.py` + `nodes/sub_redactor.py`

#### 3.2 Definición del Estado

```python
class Grafo4State(TypedDict):
    prd_id: str                            # thread_id del checkpointer
    feature_id: str
    hu_ids: list[str]                      # lote de HUs
    gi_final_toon: str
    hus_lote_toon: str
    todas_hus_toon: str                    # para Sub Consistencia
    todos_prds_toon: str                   # para Sub Consistencia
    secciones_workers: dict[str, str]      # {worker: seccion_toon}
    mapa_conflictos: dict                  # { detectados[], resueltos[], excluidos[] }
    ciclo_actual: int
    items_abiertos: list[dict]
    interrupt_id: Optional[str]
    tipo_feedback: Optional[str]
    contenido_markdown_final: Optional[str]
```

#### 3.3 Workers (7 implementaciones)

Cada worker genera una sección del PRD desde su perspectiva:

- [ ] **`worker_arquitecto.py`**: Consistencia arquitectural, puntos de integración, patrones de diseño, dependencias entre HUs del lote
- [ ] **`worker_backend.py`**: API Spec completa (todos los endpoints con request/response schemas y códigos de error), lógica de negocio paso a paso, casos de error, acceso a datos
- [ ] **`worker_frontend.py`**: Especificación de componentes (props/outputs/estados internos), flujos de pantalla, gestión de estado en cliente, llamadas a API, estados UI
- [ ] **`worker_qa.py`**: Criterios de aceptación expandidos por HU, escenarios adicionales, Definition of Done verificable
- [ ] **`worker_ux.py`**: Flujos de usuario paso a paso, wireframes descriptivos, todos los estados UI, accesibilidad WCAG
- [ ] **`worker_datos.py`**: Cambios de esquema, scripts de migración, validaciones de integridad, seeds e inicialización
- [ ] **`worker_seguridad.py`**: Matriz de autorización por endpoint, validaciones de entrada, manejo datos sensibles, vectores de ataque mitigados

#### 3.4 Sub Consistencia (paralelo con workers)

- [ ] Corre en paralelo via Send API junto con los 7 workers
- [ ] Lee todos los PRDs existentes + todas las HUs via MCP
- [ ] Detecta:
  - `DUPLICACION` — mismo requisito en PRD anterior
  - `CONTRADICCION_CONTRATO` — API spec contradice PRD anterior
  - `CONTRADICCION_COMPORTAMIENTO` — comportamiento de la UI contradice otro PRD
  - `SOLAPAMIENTO_FRONTERAS` — responsabilidades duplicadas entre secciones
  - `INCONSISTENCIA_DATOS` — schema de datos contradice otro PRD
- [ ] Output obligatorio: mapa JSON `{ detectados[], resueltos:[], excluidos:[] }`
  - Si no hay conflictos: `detectados:[]` con mensaje "Sin conflictos detectados — [justificación]"
- [ ] Persiste mapa via `actualizar_prd_conflictos` en MCP

#### 3.5 Orquestador — Fan-out/Fan-in

- [ ] Nodo `lanzar_ciclo`: Lee contexto (TOON). Despacha 7 workers + Sub Consistencia via Send API en paralelo.
- [ ] Nodo `combinar_resultados`: Espera respuestas de todos (reducer en estado). Combina secciones + mapa de conflictos. Persiste contexto actualizado.
- [ ] Nodo `evaluar_estado`: Sub Crítico evalúa 13 criterios. Decide: `problemas` → re-ciclo parcial; `ok` → Sub Redactor.
- [ ] Nodo `re_ciclo_parcial`: Solo re-ejecuta workers de secciones con problemas + Sub Consistencia (en paralelo).

### Criterios de Aceptación — Etapa 3

- [ ] Sub Consistencia corre en paralelo con los 7 workers (verificar en logs de timestamps)
- [ ] Mapa de conflictos `{ detectados[], resueltos[], excluidos[] }` se persiste en BD via MCP
- [ ] Cada worker genera su sección de forma exclusiva
- [ ] En REVISION_PUNTUAL: solo re-ejecutan los workers dueños de las secciones comentadas

---

## Etapa 4 — Sub Crítico, Sub Redactor, HITL Loop

**Objetivo:** Completar el ciclo de calidad y el mecanismo de feedback del LT.

**Estimación:** 12–14 h  
**Responsable sugerido:** Backend Dev #2  
**Prerequisito:** Etapa 3 completada

### Tareas

#### 4.1 Sub Crítico — 13 Criterios

| # | Criterio | Sección propietaria |
|---|---|---|
| 1 | Consistencia arquitectural con ADRs del GI Final | Sub Arquitecto |
| 2 | API Spec completa: endpoints con request/response schemas y códigos error | Sub Backend |
| 3 | Lógica de negocio: cada regla del GI Final tiene implementación explícita | Sub Backend |
| 4 | Criterios de aceptación por HU expandidos y verificables | Sub QA |
| 5 | Definition of Done concreto y verificable por HU | Sub QA |
| 6 | Flujos de usuario paso a paso completos | Sub UX |
| 7 | Todos los estados UI (carga, error, vacío, éxito) descritos | Sub UX / Sub Frontend |
| 8 | Especificación de componentes con props/outputs/estados internos | Sub Frontend |
| 9 | Cambios de esquema y scripts de migración completos | Sub Datos |
| 10 | Matriz de autorización completa por endpoint | Sub Seguridad |
| 11 | Cero conflictos sin resolver en mapa Sub Consistencia | Sub Consistencia |
| 12 | Cero TBDs sin responsable y sin plazo | — |
| 13 | Cero interfaces indefinidas o secciones ambiguas | — |

- [ ] Sub Crítico evalúa PRD ensamblado contra los 13 criterios
- [ ] Si ítems abiertos: indicar workers afectados + conflictos a re-verificar → re-ciclo parcial
- [ ] Si criterio 11 (cero conflictos) falla: Sub Consistencia re-verifica en paralelo con workers afectados

#### 4.2 Sub Redactor (secuencial)

- [ ] Solo se ejecuta cuando Sub Crítico confirma cero ítems y cero conflictos sin resolver
- [ ] Acciones:
  1. Unificar terminología (nomenclatura consistente en todo el documento)
  2. Verificar coherencia entre secciones (ej: API spec referenciada desde frontend spec)
  3. Corregir estructura Markdown (encabezados, tablas, código con syntax highlighting)
  4. **No añade ni elimina requisitos técnicos** — solo edita forma
- [ ] Persiste PRD final via `finalizar_prd` (estado: `EN_REVISION_LT`)
- [ ] Emite interrupt `PRD_REVISION` via `crear_interrupt_prd_revision`
- [ ] `interrupt()` — pausa para revisión del LT

#### 4.3 Manejo de las 3 Rutas de Feedback

- [ ] Nodo `procesar_feedback_lt`:
  - Lee `tipo` del interrupt resumido
  - **APROBACION**: Grafo termina (END). La API ya actualizó PRD → APROBADO y HUs → CON_PRD.
  - **REVISION_PUNTUAL**: 
    - Leer `comentarios_por_seccion` del payload
    - Filtrar workers propietarios de las secciones comentadas
    - Send API a solo esos workers + Sub Consistencia
    - Sub Redactor nuevo pase → nuevo `PRD_REVISION`
  - **RECONSTRUIR**:
    - Leer `notas_rebuild` del payload
    - Añadir notas como contexto adicional en el estado
    - Todos los workers regeneran con las notas
    - Sub Consistencia re-verifica desde cero
    - Sub Redactor pase final → nuevo `PRD_REVISION`

#### 4.4 FastAPI del microservicio

- [ ] `POST /lanzar` — recibe `prd_id`, `hu_ids`, `feature_id`
- [ ] `POST /reanudar` — recibe `thread_id=prd_id`, `tipo`, `payload`
- [ ] **Punto crítico**: `thread_id = prd_id` (no feature_id). Verificar checkpointer configurado correctamente.

### Criterios de Aceptación — Etapa 4

- [ ] Grafo 4 arranca en puerto 8005 sin errores; `thread_id = prd_id` en checkpointer
- [ ] Sub Redactor solo corre cuando Sub Crítico confirma cero ítems y cero conflictos
- [ ] Ruta REVISION_PUNTUAL: solo re-ejecutan workers dueños de las secciones comentadas
- [ ] Ruta RECONSTRUIR: todos los workers regeneran con las notas como contexto
- [ ] El flujo puede invocarse N veces (lotes distintos de HUs) con thread_ids distintos sin colisión

---

## Etapa 5 — Frontend Angular S9 (PRD), S10, S11

**Objetivo:** Generar PRD desde S9, visor del PRD con feedback del LT, pantalla final S11.

**Estimación:** 12–16 h  
**Responsable sugerido:** Frontend Dev  
**Prerequisito:** Etapa 4 completada

### Tareas

#### 5.1 Servicios Angular

- [ ] **`PrdService`**:
  ```typescript
  generarPrd(fid, huIds): Observable<{prd_id: string}>
    → POST /features/{fid}/prds/generar
  getPrds(fid): Observable<PRD[]>
    → GET /features/{fid}/prds
  getPrd(prdId): Observable<PRD>
    → GET /prds/{prdId}
  updatePrd(prdId, markdown): Observable<PRD>
    → PUT /prds/{prdId}
  getComentarios(prdId): Observable<ComentarioPRD[]>
  createComentario(prdId, data): Observable<ComentarioPRD>
  resolverComentario(prdId, cid): Observable<ComentarioPRD>
  marcarListaParaDesarrollo(fid): Observable<Feature>
    → PATCH /features/{fid}/estado { LISTA_PARA_DESARROLLO }
  ```

#### 5.2 Instalar Renderer Markdown

- [ ] Instalar `npm install ngx-markdown marked dompurify @types/dompurify`
- [ ] Configurar `MarkdownModule` en el módulo raíz con sanitización DOMPurify
- [ ] Crear `MarkdownViewerComponent` que renderiza `contenidoMarkdown` de forma segura

#### 5.3 Actualizar Pantalla S9 — HuAprobadasComponent (ampliar MVP-04)

- [ ] Lista de HUs con badge de estado: `APROBADA` (verde) y `CON_PRD` (azul)
- [ ] **Selector múltiple**: checkboxes por HU. Botón "Generar PRD" activo si ≥1 HU seleccionada
- [ ] **Botón "Generar PRD"** (visible para LT):
  → `PrdService.generarPrd(fid, huIds)` → navega a `/features/:fid/prd/:prdId`
- [ ] **Indicador**: cuando todas las HUs tienen `CON_PRD` → badge especial "Todo cubierto"
- [ ] **Botón "Marcar lista para desarrollo"** (habilitado cuando todas las HUs = CON_PRD):
  → `PrdService.marcarListaParaDesarrollo(fid)` → navega a S11

#### 5.4 Pantalla S10 — PrdViewerComponent

Ruta: `/features/:fid/prd/:prdId`

**Monitor en tiempo real (estado: EN_CONSTRUCCION)**:
- [ ] `SseStatusIndicatorComponent` con texto: "Sub Backend redactando API Spec...", "Sub Consistencia verificando conflictos con PRD-001..."
- [ ] Las HUs del lote listadas en el lateral derecho como contexto

**Vista de revisión (interrupt PRD_REVISION llegado via SSE)**:
- [ ] Al recibir SSE `PRD_REVISION`: mostrar el PRD completo para revisión
- [ ] **Lector Markdown**: `MarkdownViewerComponent` renderizando `contenidoMarkdown`
- [ ] **Modo edición** (solo en estado EN_REVISION_LT): botón "Editar Markdown" abre textarea con el Markdown crudo → `PUT /prds/{prdId}`
- [ ] **Panel de conflictos** (colapsable):
  - Tabla de conflictos detectados: ID, tipo (badge), descripción, referencias A y B, sección afectada, propuesta de resolución
  - Separados en: Detectados / Resueltos / Excluidos
- [ ] **Panel de comentarios**: lista de comentarios abiertos por sección; formulario para añadir nuevo `POST /prds/{prdId}/comentarios`

**Tres botones de feedback** (fijos en la parte inferior):
- [ ] **"Aprobar PRD"**: `POST /features/{fid}/hitl/responder { interrupt_id, tipo: APROBACION }`
  → Actualiza badge de HUs a CON_PRD; navega a S9
- [ ] **"Revisión puntual"**: abre modal con lista de secciones del PRD; por cada sección seleccionada: textarea de comentario; botón "Enviar comentarios" → `POST /features/{fid}/hitl/responder { tipo: REVISION_PUNTUAL, comentarios_por_seccion[] }`
- [ ] **"Reconstruir"**: abre modal con textarea de notas generales; botón "Reconstruir desde cero" → `POST /features/{fid}/hitl/responder { tipo: RECONSTRUIR, notas_rebuild }`

#### 5.5 Pantalla S11 — ListaParaDesarrolloComponent

Ruta: `/features/:fid/lista-para-desarrollo`

- [ ] Vista de confirmación con badge grande `LISTA_PARA_DESARROLLO`
- [ ] Resumen de artefactos generados:
  - Total HUs: N
  - Total PRDs: N
  - Total ADRs: N (FORMAL + DECISION_IMPLEMENTACION)
  - Total NFRs: N
- [ ] Cards resumen por artefacto con enlace a S12 (Visor, MVP-06)
- [ ] Botón "Ver todos los artefactos" → navega a `/features/:fid/artefactos` (S12 — MVP-06)
- [ ] Botón "Volver al Dashboard" → navega a S0

### Criterios de Aceptación — Etapa 5

- [ ] Portal S9 permite seleccionar HUs y lanzar generación de PRD
- [ ] Portal S10 muestra monitor en tiempo real mientras el grafo trabaja
- [ ] Al recibir SSE `PRD_REVISION`: portal muestra el PRD Markdown renderizado
- [ ] Los 3 botones de feedback funcionan y el grafo re-ejecuta correctamente
- [ ] Al APROBADO: HUs del lote muestran estado CON_PRD en S9
- [ ] `PATCH LISTA_PARA_DESARROLLO` con HUs sin CON_PRD → HTTP 422 en portal (mensaje claro)
- [ ] Portal S11 muestra resumen de artefactos con conteos correctos

---

## Checklist Global de MVP-05

| # | Verificación |
|---|---|
| 1 | Grafo 4 arranca en puerto 8005; thread_id = prdId en checkpointer |
| 2 | `POST /prds/generar` crea PRD en BD sin cambiar estadoFlujoFeature |
| 3 | Sub Consistencia corre en paralelo con los 7 workers |
| 4 | Mapa de conflictos `{ detectados[], resueltos[], excluidos[] }` persiste en BD |
| 5 | Sub Redactor solo corre cuando Sub Crítico confirma cero ítems y cero conflictos |
| 6 | SSE relay: portal S10 recibe PRD_REVISION via /hitl/stream |
| 7 | Portal S10 renderiza el Markdown del PRD correctamente |
| 8 | REVISION_PUNTUAL: solo re-ejecutan workers de secciones comentadas |
| 9 | RECONSTRUIR: todos los workers regeneran con las notas como contexto |
| 10 | Al APROBADO: API actualiza PRD → APROBADO y HUs del lote → CON_PRD |
| 11 | PATCH LISTA_PARA_DESARROLLO con HUs sin CON_PRD → HTTP 422 |
| 12 | El flujo puede invocarse N veces (lotes distintos) sin colisión de thread_id |

---

## Dependencias entre Etapas

```
Etapa 1 (DB + API)
    │
Etapa 2 (MCP Tools)
    │
    ├──── Etapa 3 (Workers + Sub Consistencia)
    │              │
    │         Etapa 4 (Sub Crítico + Sub Redactor + HITL)
    │                         │
    └─────────────────────────┴──── Etapa 5 (Angular)
```

Etapas 3 y 4 son secuenciales (el Sub Redactor depende del Sub Crítico).  
Etapa 5 puede iniciar en paralelo con Etapa 4 usando mocks del SSE.
