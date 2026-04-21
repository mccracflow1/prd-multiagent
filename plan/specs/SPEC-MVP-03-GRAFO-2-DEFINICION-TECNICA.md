# SPEC-MVP-03: Grafo 2 — Definición Técnica
> **Gestor de Proyecto** — Especificación Detallada de Implementación

| Campo | Valor |
|---|---|
| **MVP** | MVP-03 |
| **Estado Entrada** | `GI_BORRADOR` (LT inicia la definición técnica) |
| **Estado Salida** | `REQ_TECNICOS_APROBADOS` (tras DSR checklist completo) |
| **Estimación Total** | 60–75 h |
| **Riesgo** | 🔴 ALTO |
| **Actor HITL** | LT (Líder Técnico) |
| **Pantallas Portal** | S5 · DEFINIENDO (Frame `HIyB0`), S6 · GI_FINAL_PENDIENTE (Frame `vT7t7`), S7 · REQ_TECNICOS_APROBADOS (Frame `fwZNY`) |
| **Prerequisito** | MVP-02 completado y verificado |
| **Referencia** | `plan/agents/AGENT-MVP-03-GRAFO-2-DEFINICION-TECNICA.md` |

---

## Conceptos Clave

- **9 workers disponibles**, 2 siempre activos: Sub Arquitecto + Sub Funcional
- **Dos tipos de interrupt**: `TANDA_PREGUNTAS` (loop técnico) y `GI_REVISION` (revisión final)
- **`GI_FINAL_PENDIENTE`** lo señaliza el propio grafo via `POST /internal/` — no el LT
- **DSR checklist**: 6 ítems bloqueantes validados por la API; bloquea hasta `REQ_TECNICOS_APROBADOS`

---

## Descomposición en Etapas

```
Etapa 1 → Etapa 2 → Etapa 3 → Etapa 4
DB+API     MCP Tools  LangGraph  Angular S5/S6/S7
(15-20h)  (10-12h)   (20-25h)   (15-18h)
```

---

## Etapa 1 — Modelos BD + Endpoints API

**Objetivo:** Nuevos modelos de dominio y endpoints que el LT, el grafo y el portal necesitan.

**Estimación:** 15–20 h  
**Responsable sugerido:** Backend Dev #1  
**Prerequisito:** MVP-02 Etapa 1

### Tareas

#### 1.1 Nuevos Modelos SQLAlchemy en shared-core

- [ ] **`ComponenteTecnico`** (confirmar existe de MVP-00 o crear):
  ```python
  id: UUID PK, feature_id: UUID FK(features),
  nombre: str, tipo: Enum(SERVICIO,MODULO,LIBRERIA,CAPA,WORKER,JOB),
  responsabilidad: str, tecnologias: list[str] JSONB,
  interfaces_expuestas: list[dict] JSONB nullable, creado_en: datetime
  ```

- [ ] **`NFR`** (confirmar existe de MVP-00 o crear):
  ```python
  id: UUID PK, feature_id: UUID FK(features),
  metrica: str, valor: float NOT NULL,   # siempre numérico
  unidad: str, tipo: Enum(LATENCIA,DISPONIBILIDAD,THROUGHPUT,SEGURIDAD),
  contexto: str nullable,
  estado: Enum(BORRADOR,EN_REVISION,CONFIRMADO) default BORRADOR,
  creado_en: datetime
  ```

- [ ] **`ADR`** (confirmar existe de MVP-00 o crear):
  ```python
  id: UUID PK, feature_id: UUID FK nullable, proyecto_id: UUID FK nullable,
  titulo: str, contexto: str,
  alternativas: list[dict] JSONB,  # [{nombre, descripcion, ventajas[], desventajas[], riesgos[]}]
  decision_elegida: str, justificacion: str, consecuencias: str,
  tipo_adr: Enum(FORMAL,DECISION_IMPLEMENTACION),
  alcance: Enum(GLOBAL,PROYECTO,FEATURE),
  capa: str nullable, grafo_origen: str nullable, subagente: str nullable,
  estado: Enum(PROPUESTO,APROBADO,VIGENTE,OBSOLETO,RECHAZADO,DEPRECADO),
  creado_en: datetime
  ```

- [ ] **`SesionTecnica`**:
  ```python
  id: UUID PK, feature_id: UUID FK(features),
  tipo: Literal["DEFINICION_TECNICA"],
  estado_sesion: Enum(ACTIVA,CERRADA),
  creado_en: datetime
  ```

- [ ] Generar migración Alembic: `alembic revision --autogenerate -m "add_grafo2_models"`
- [ ] Aplicar y verificar en pgAdmin

#### 1.2 Endpoints Main API — Dominio

- [ ] **`GET /features/{fid}/gi`** — actualizar para incluir `nfrs[]`, `adrs[]`, `componentesTecnicos[]` (ampliar MVP-02 endpoint)
- [ ] **`GET/POST/PUT/DELETE /features/{fid}/componentes`** y **`/features/{fid}/componentes/{cid}`** — CRUD ComponenteTecnico
- [ ] **`GET/POST/PUT/DELETE /features/{fid}/nfrs`** y **`/features/{fid}/nfrs/{nid}`** — CRUD NFR
- [ ] **`GET/POST/PUT/DELETE /features/{fid}/adrs`** y **`/features/{fid}/adrs/{aid}`** — CRUD ADR
- [ ] **`GET /features/{fid}/dsr`** — Valida los 6 ítems DSR:
  ```python
  # Retorna:
  {
    "gi_final_con_nfrs_numericos": bool,        # SELECT NFR WHERE feature_id=fid AND valor IS NOT NULL → count >= 1
    "adrs_con_tradeoffs": bool,                 # SELECT ADR WHERE tipo_adr=FORMAL → todas tienen len(alternativas)>=2
    "componentes_con_responsabilidades": bool,  # SELECT ComponenteTecnico → todos tienen responsabilidad != ""
    "sin_tbds_sin_responsable": bool,           # LT debe marcar manualmente (campo en BD o chequeo de texto)
    "sesion_elicitacion_cerrada": bool,         # SELECT SesionElicitacion WHERE tipo=ELICITACION → estado_sesion=CERRADA
    "sub_critico_grafo2_aprobo": bool           # estado del grafo en checkpointer o campo en BD
  }
  ```

#### 1.3 Endpoints Main API — Estado y HITL

- [ ] **`PATCH /features/{fid}/estado` → `DEFINIENDO_REQ_TECNICOS`**:
  ```
  Actor: LT
  Lógica:
    UPDATE feature SET estado_flujo=DEFINIENDO_REQ_TECNICOS
    INSERT sesion_tecnica { feature_id, tipo=DEFINICION_TECNICA, estado_sesion=ACTIVA }
    add_task(lanzar_grafo_2, thread_id=feature_id)
  ```

- [ ] **`PATCH /features/{fid}/estado` → `REQ_TECNICOS_APROBADOS`**:
  ```
  Actor: LT
  Body: { estado_flujo: "REQ_TECNICOS_APROBADOS", dsr_checklist: { ... 6 items bool } }
  Lógica:
    Validar todos los ítems DSR = true (HTTP 422 con item_fallido si alguno false)
    UPDATE feature SET estado_flujo=REQ_TECNICOS_APROBADOS
    UPDATE sesion_tecnica SET estado_sesion=CERRADA
  HTTP 422 si algún ítem DSR es false:
    { "detail": "DSR checklist incompleto", "item_fallido": "nombre_item" }
  ```

- [ ] **`POST /internal/features/{fid}/estado` → `GI_FINAL_PENDIENTE`** (ampliar MVP-00 endpoint):
  ```
  Solo X-Service-Token. Body: { estado_flujo: "GI_FINAL_PENDIENTE" }
  UPDATE feature SET estado_flujo=GI_FINAL_PENDIENTE
  (no lanza ningún grafo — el interrupt HITL ya está en MCP)
  ```

- [ ] **Función `lanzar_grafo_2`** en `services/grafos.py`:
  ```python
  await client.post("http://grafo-2:8003/lanzar", json={"feature_id": feature_id})
  ```
- [ ] **Función `reanudar_grafo_2`**:
  ```python
  await client.post("http://grafo-2:8003/reanudar",
                    json={"thread_id": thread_id, "command": respuesta})
  ```

### Criterios de Aceptación — Etapa 1

- [ ] Tablas `componente_tecnico`, `nfr`, `adr`, `sesion_tecnica` en BD
- [ ] `PATCH DEFINIENDO_REQ_TECNICOS` crea `SesionTecnica` y lanza Grafo 2
- [ ] `GET /features/{fid}/dsr` retorna los 6 ítems con estados correctos
- [ ] `PATCH REQ_TECNICOS_APROBADOS` con DSR incompleto → HTTP 422 con `item_fallido`
- [ ] `POST /internal/estado` con `GI_FINAL_PENDIENTE` actualiza estado; rechaza JWT con 403

---

## Etapa 2 — Herramientas MCP para Grafo 2

**Objetivo:** Tools MCP que los workers y el orquestador del Grafo 2 necesitan.

**Estimación:** 10–12 h  
**Responsable sugerido:** Backend Dev #2  
**Prerequisito:** Etapa 1 (tablas en BD)

### Tareas

#### 2.1 Tool: Lectura de GI Borrador

- [ ] **`leer_gi_borrador`**:
  ```
  Params: feature_id
  Retorna: TOON del GI Borrador más reciente (compresión máxima)
  ACL: lectura — todos los grafos
  ```

#### 2.2 Tool: Escritura de GI Final

- [ ] **`crear_gi_final`**:
  ```
  ACL: GRAFO_2
  Params: feature_id, gi_final_payload (JSON completo — ver schema en AGENT-MVP-03)
  Invariantes a validar antes de persistir:
    - itemsAbiertos == []
    - todos los NFRs tienen valor numérico (not None, not str)
    - cada ADR FORMAL tiene len(alternativas) >= 2
  Acción: INSERT artefacto_memoria_agente { tipo=GI_FINAL, version=N+1 }
  Retorna: { artefacto_id, version }
  ```

#### 2.3 Tools: ComponenteTecnico, NFR, ADR

- [ ] **`crear_componente_tecnico`** (ACL: GRAFO_2):
  ```
  INSERT componente_tecnico
  Retorna: TOON { componente_id }
  ```

- [ ] **`crear_nfr`** (ACL: GRAFO_2):
  ```
  Validar: valor es float (no string)
  INSERT nfr
  Retorna: TOON { nfr_id }
  ```

- [ ] **`crear_adr`** (ACL: GRAFO_2 para FORMAL; GRAFO_2,3,4 para DECISION_IMPLEMENTACION):
  ```
  Si tipo_adr=FORMAL: validar len(alternativas) >= 2
  INSERT adr
  Retorna: TOON { adr_id }
  ```

- [ ] **`leer_adrs`** (todos los grafos):
  ```
  Params: alcance[]?, estado[]?, feature_id?, proyecto_id?
  Retorna: TOON con lista de ADRs filtrados
  ```

#### 2.4 Tools: Sesión Técnica, Tandas, Respuestas

- [ ] **`crear_sesion_tecnica`** (ACL: GRAFO_2)
- [ ] **`crear_tanda_preguntas_tecnicas`** (ACL: GRAFO_2) — mismo schema que Grafo 1 pero en sesión técnica
- [ ] **`registrar_respuesta_lt`** (ACL: GRAFO_2) — autor_rol=LT

#### 2.5 Tools: Interrupts HITL

- [ ] **`crear_interrupt_tanda_tecnica`** (tipo: `TANDA_PREGUNTAS`, ACL: GRAFO_2):
  ```
  Emite SSE al canal feature_id con las preguntas técnicas
  ```

- [ ] **`crear_interrupt_gi_revision`** (tipo: `GI_REVISION`, ACL: GRAFO_2):
  ```
  Params: feature_id, gi_final_toon
  Emite SSE al canal feature_id con el GI Final completo para revisión del LT
  ```

### Criterios de Aceptación — Etapa 2

- [ ] `crear_gi_final` falla si `itemsAbiertos != []`
- [ ] `crear_nfr` falla si `valor` es string o None
- [ ] `crear_adr` con `tipo_adr=FORMAL` y 1 alternativa falla con error descriptivo
- [ ] `crear_interrupt_gi_revision` persiste y emite SSE correctamente
- [ ] ACL rechaza `PRD`, `PLAN_DESARROLLO`, `HISTORIA_USUARIO` para GRAFO_2 con HTTP 403

---

## Etapa 3 — Microservicio Grafo 2 (LangGraph)

**Objetivo:** Implementar el grafo con 9 workers + 2 tipos de interrupt HITL.

**Estimación:** 20–25 h  
**Responsable sugerido:** Backend Dev #2  
**Prerequisito:** Etapas 1 y 2 completadas

### Tareas

#### 3.1 Inicialización del microservicio

- [ ] `uv init grafo-2` en `/grafo-2`
- [ ] Instalar: `uv add langgraph langchain-openai langchain psycopg2-binary httpx fastapi uvicorn`
- [ ] Puerto: 8003
- [ ] Estructura similar a Grafo 1, con carpeta `workers/` con 9 archivos

#### 3.2 Definición del Estado

```python
class Grafo2State(TypedDict):
    feature_id: str
    gi_borrador_toon: str             # TOON del GI Borrador
    plan_activacion: dict[str, str]   # {worker: ACTIVO|EXCLUIDO}
    ronda_actual: int
    contexto_acumulado: str           # TOON
    aportes_workers: dict[str, str]   # {worker: aporte_toon}
    items_abiertos: list[dict]
    rondas_sin_progreso: int
    interrupt_id: Optional[str]
    gi_final_artefacto_id: Optional[str]
    tipo_interrupt_activo: Optional[str]  # TANDA_PREGUNTAS | GI_REVISION
```

#### 3.3 Plan de Activación — 9 Workers

| Worker | Siempre activo | Condición condicional |
|---|---|---|
| **Sub Arquitecto** | ✓ | — |
| **Sub Funcional** | ✓ | — |
| Sub LT | — | Contexto técnico previo del equipo disponible |
| Sub Datos | — | Feature requiere cambios de schema BD |
| Sub Integraciones | — | Feature tiene contratos API externos o internos |
| Sub Performance | — | Feature tiene requisitos de carga o latencia no triviales |
| Sub DevOps | — | Feature requiere cambios de infra, despliegue o variables de entorno |
| Sub Riesgos | — | Feature tiene vectores de seguridad o modos de fallo críticos |
| Sub Deuda | — | Feature genera o resuelve deuda técnica identificable |

#### 3.4 Workers (9 implementaciones)

- [ ] **`worker_arquitecto.py`** (siempre activo):
  - Genera ADRs FORMALES (mínimo 2 alternativas + ventajas/desventajas/riesgos por alternativa)
  - Genera NFRs con valores numéricos (latencia p95 en ms, uptime %, TPS, CVSS score)
  - Define ComponentesTécnicos con responsabilidades explícitas
  - Llama tools MCP: `crear_componente_tecnico`, `crear_nfr`, `crear_adr`

- [ ] **`worker_funcional.py`** (siempre activo):
  - Verifica que ninguna decisión técnica contradice reglas de negocio del GI Borrador
  - Genera preguntas técnicas si hay contradicción

- [ ] **`worker_lt.py`** (condicional): aplica patrones/estándares del equipo; descarta explícitamente si no hay contexto

- [ ] **`worker_datos.py`** (condicional): schema de BD, columnas, relaciones, índices, estrategia de migración

- [ ] **`worker_integraciones.py`** (condicional): contratos API/eventos request/response schemas, backward compatibility

- [ ] **`worker_performance.py`** (condicional): estimaciones de carga, estrategia de caché, cuellos de botella

- [ ] **`worker_devops.py`** (condicional): impacto en infra, variables de entorno, estrategia de despliegue, plan de rollback

- [ ] **`worker_riesgos.py`** (condicional): seguridad, modos de fallo, observabilidad, SLOs

- [ ] **`worker_deuda.py`** (condicional): shortcuts de diseño, refactoring pendiente (con owner y plazo o "cero deuda declarado")

#### 3.5 Sub Crítico — 13 Criterios

| # | Criterio | Propietario | Si excluido |
|---|---|---|---|
| 1 | Componentes técnicos con responsabilidades explícitas | Sub Arquitecto | — |
| 2 | ADR FORMAL: min 2 alternativas + tradeoffs | Sub Arquitecto | — |
| 3 | NFRs con valores numéricos (LATENCIA, DISPONIBILIDAD, THROUGHPUT, SEGURIDAD) | Sub Arquitecto | — |
| 4 | Ninguna regla de negocio contradecida o sin cobertura | Sub Funcional | — |
| 5 | Esquema BD: tablas, columnas, índices, migración | Sub Datos | N/A |
| 6 | Contratos API/integración con schemas request/response | Sub Integraciones | N/A |
| 7 | Cuellos de botella + estrategia de caché | Sub Performance | N/A |
| 8 | Impacto infra, vars de entorno, estrategia despliegue | Sub DevOps | N/A |
| 9 | Implicaciones de seguridad, modos de fallo, observabilidad, SLOs | Sub Riesgos | N/A |
| 10 | Deuda técnica con owner y plazo (o cero declarado) | Sub Deuda | N/A |
| 11 | Patrones del equipo aplicados o descartados con justificación | Sub LT | N/A |
| 12 | Sin TBDs sin responsable y sin plazo | — (siempre) | — |
| 13 | Sin preguntas del LT de rondas anteriores sin respuesta | — (siempre) | — |

#### 3.6 Nodos del Grafo

- [ ] **`inicializar`**: Lee GI_BORRADOR en TOON. Evalúa plan activación. Persiste en MCP. Abre SesionTecnica.
- [ ] **`ejecutar_ronda`**: Send API a workers ACTIVOS (ronda 1: todos; rondas N: solo con ítems abiertos).
- [ ] **`sintetizar_ronda`**: Consolida aportes. Persiste contexto. Avanza ronda.
- [ ] **`sub_critico`**: Evalúa 13 criterios. Si hay ítems → `generar_tanda_tecnica`. Si todo cerrado → `consolidar_gi_final`.
- [ ] **`generar_tanda_tecnica`**: Sub Crítico genera preguntas técnicas. Persiste tanda MCP. Emite interrupt `TANDA_PREGUNTAS`. `interrupt()`.
- [ ] **`reanudar_con_respuestas_lt`**: Lee respuesta LT. Persiste. Marca procesado. → `ejecutar_ronda`.
- [ ] **`consolidar_gi_final`**: Construye GI Final JSON completo. Valida invariantes. Persiste via `crear_gi_final`. Llama `POST /internal/estado { GI_FINAL_PENDIENTE }`. Emite interrupt `GI_REVISION`. `interrupt()`.
- [ ] **`procesar_revision_gi`**: Leer respuesta del LT.
  - `conforme=false`: incorporar ajustes → re-ejecutar workers afectados → nueva consolidación
  - `conforme=true`: Grafo termina (END)

#### 3.7 FastAPI del microservicio

- [ ] `POST /lanzar` — recibe `feature_id`
- [ ] `POST /reanudar` — recibe `thread_id` + `Command(resume=...)` (distinto payload para cada tipo de interrupt)

### Criterios de Aceptación — Etapa 3

- [ ] Grafo 2 arranca en puerto 8003 con checkpointer PostgreSQL
- [ ] Sub Arquitecto crea ADR FORMAL con min 2 alternativas y NFRs numéricos en MCP
- [ ] Plan de activación persiste en MCP; criterios de workers EXCLUIDOS = N/A en Sub Crítico
- [ ] `POST /internal/estado { GI_FINAL_PENDIENTE }` con X-Service-Token actualiza estado
- [ ] Interrupt `GI_REVISION` emitido via SSE al portal
- [ ] Reanudación selectiva: solo workers con ítems abiertos re-ejecutan en rondas sucesivas

---

## Etapa 4 — Frontend Angular S5, S6, S7

**Objetivo:** Pantallas de definición técnica, revisión del GI Final y aprobación DSR.

**Estimación:** 15–18 h  
**Responsable sugerido:** Frontend Dev  
**Prerequisito:** Etapa 3 completada

### Tareas

#### 4.1 Servicios Angular

- [ ] **`TecnicoService`**:
  ```typescript
  getComponentes(fid): Observable<ComponenteTecnico[]> → GET /features/{fid}/componentes
  createComponente(fid, data): Observable<ComponenteTecnico> → POST
  updateComponente(fid, cid, data): Observable<ComponenteTecnico> → PUT
  deleteComponente(fid, cid): Observable<void> → DELETE
  getNfrs(fid): Observable<NFR[]> → GET /features/{fid}/nfrs
  createNfr / updateNfr / deleteNfr → CRUD
  getAdrs(fid): Observable<ADR[]> → GET /features/{fid}/adrs
  createAdr / updateAdr / deleteAdr → CRUD
  getGiConArtefactos(fid): Observable<GiCompleto> → GET /features/{fid}/gi
  ```

- [ ] **`DsrService`**:
  ```typescript
  getDsrStatus(fid): Observable<DsrStatus> → GET /features/{fid}/dsr
  aprobarReqTecnicos(fid, checklist): Observable<Feature>
    → PATCH /features/{fid}/estado { REQ_TECNICOS_APROBADOS, dsr_checklist }
  ```

#### 4.2 Pantalla S5 — DefiniciónReqTecnicosComponent

Ruta: `/features/:fid/definiendo-req-tecnicos`

- [ ] **Panel central — Chat técnico**:
  - Suscribirse a SSE de `featureId`
  - Al recibir `TANDA_PREGUNTAS` via SSE: mostrar preguntas agrupadas por sub-agente
  - Historial de rondas colapsable
  - Indicador de ronda actual + nombre del worker activo
  - Botón "Responder" → `POST /features/{fid}/hitl/responder { interrupt_id, respuestas }`

- [ ] **Panel derecho — GI en construcción** (tabs):
  - Tab "Componentes": tabla con nombre, tipo, responsabilidad, tecnologías (chips). Botón editar cada fila (inline edit via `PUT /componentes/{cid}`)
  - Tab "ADRs": lista expandible. Cada ADR muestra: contexto, alternativas (tabla con ventajas/desventajas), decisión. Badge FORMAL / DECISION_IMPLEMENTACION
  - Tab "NFRs": tabla con métrica, valor+unidad, tipo (badge de color), contexto. Botón editar inline

- [ ] **Barra de estado de sub-agentes**: chips de workers activos en la ronda actual

#### 4.3 Pantalla S6 — GIFinalPendienteComponent

Ruta: `/features/:fid/gi-final-pendiente`

- [ ] Al recibir SSE `GI_REVISION`: navegar automáticamente a S6
- [ ] **GI Final en modo revisión**:
  - ComponentesTécnicos: tabla de solo lectura (con botón editar inline via API)
  - ADRs: acordeón con alternativas expandibles y tradeoffs visibles
  - NFRs: tabla con valores numéricos y unidades

- [ ] **DSR Checklist** (6 ítems desde `GET /features/{fid}/dsr`):
  ```
  ✓/✗ GI Final completo con NFRs con valores numéricos
  ✓/✗ ADRs aprobados con tradeoffs explícitos (mín 2 alternativas)
  ✓/✗ ComponentesTécnicos con responsabilidades
  ✓/✗ Sin TBDs sin responsable y sin plazo
  ✓/✗ Sesión de elicitación formalmente cerrada
  ✓/✗ Sub Crítico Grafo 2 aprobó cierre
  ```
  Polling del DSR cada 10s o botón "Actualizar estado DSR"

- [ ] **Tablas CRUD editables**: ComponenteTecnico, NFR, ADR via PUT endpoints

- [ ] **Botón "Solicitar ajustes"** (siempre habilitado):
  → `POST /features/{fid}/hitl/responder { interrupt_id, conforme: false, ajustes: "..." }`

- [ ] **Botón "Aprobar GI Final"** (solo habilitado si todos los ítems DSR = verde):
  → `POST /features/{fid}/hitl/responder { interrupt_id, conforme: true }`
  → `PATCH /features/{fid}/estado { REQ_TECNICOS_APROBADOS, dsr_checklist }`

#### 4.4 Pantalla S7 — ReqTecnicosAprobadosComponent

Ruta: `/features/:fid/req-tecnicos-aprobados`

- [ ] Vista de solo lectura del GI Final aprobado con DSR en verde
- [ ] Badge de estado: `REQ_TECNICOS_APROBADOS` en verde fuerte
- [ ] **Botón "Generar Historias de Usuario"** (visible solo para PO):
  → `PATCH /features/{fid}/estado { GENERANDO_HU }` → lanza Grafo 3

### Criterios de Aceptación — Etapa 4

- [ ] Portal S5 recibe interrupt `TANDA_PREGUNTAS` via SSE y muestra preguntas técnicas
- [ ] LT puede editar un ADR/NFR en S6 via PUT endpoint de Main API
- [ ] Portal S6 muestra DSR Checklist con estados correctos desde `GET /features/{fid}/dsr`
- [ ] Botón "Aprobar GI Final" solo activo cuando todos los ítems DSR están en verde
- [ ] `PATCH REQ_TECNICOS_APROBADOS` con DSR incompleto → HTTP 422 con item_fallido
- [ ] `PATCH REQ_TECNICOS_APROBADOS` con DSR completo → estado actualizado, SesionTecnica cerrada

---

## Checklist Global de MVP-03

| # | Verificación |
|---|---|
| 1 | Grafo 2 arranca en puerto 8003 sin errores |
| 2 | LT hace PATCH DEFINIENDO_REQ_TECNICOS → Grafo 2 lanzado |
| 3 | Sub Arquitecto genera ADR FORMAL con min 2 alternativas + NFRs numéricos |
| 4 | Plan de activación persiste en MCP; criterios EXCLUIDOS = N/A |
| 5 | Reanudación selectiva: solo workers con ítems abiertos re-ejecutan |
| 6 | `POST /internal { GI_FINAL_PENDIENTE }` con X-Service-Token actualiza estado |
| 7 | SSE relay: portal S5 recibe TANDA_PREGUNTAS, portal S6 recibe GI_REVISION |
| 8 | Portal S6 muestra GI Final con tabs de NFRs y DSR Checklist |
| 9 | PATCH REQ_TECNICOS_APROBADOS con DSR incompleto → HTTP 422 |
| 10 | PATCH REQ_TECNICOS_APROBADOS con DSR completo → cierra SesionTecnica |
| 11 | MCP rechaza PLAN_DESARROLLO, HU, PRD para GRAFO_2 con HTTP 403 |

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

Etapas 1 y 2 pueden ejecutarse en paralelo.  
Etapa 3 requiere Etapas 1 y 2.  
Etapa 4 puede iniciarse en paralelo con Etapa 3 usando mocks del SSE.
