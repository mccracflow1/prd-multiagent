# MVP-04: Grafo 3 — Generación HU

**Estado Entrada**: `REQ_TECNICOS_APROBADOS`
**Estado Salida**: `HU_APROBADAS`
**Estimación**: 55-70h
**Nivel Riesgo**: 🔴 MEDIO
**Actor HITL**: PO

---

## Objetivos

Convertir el GI Final aprobado en un **Plan de Desarrollo** y descomponerlo en **Historias de Usuario (HU)** estructuradas en JSON, con criterios de aceptación en formato Gherkin (mínimo 3 por HU). Todo implementado como microservicio independiente. Cada HU y CriterioGherkin creados via MCP tienen su CRUD en la Main API para edición directa por el PO.

**Características técnicas:**
- **SSE relay** (no WebSockets): interrupts HITL llegan al portal via MCP → SSE → API relay → `/features/{fid}/hitl/stream`.
- **TOON**: GI Final, plan aprobado y contexto acumulado se comprimen a TOON antes de enviarse al LLM.
- **Flujo secuencial-paralelo**: Sub Planificador corre primero de forma **secuencial**; los workers no arrancan hasta que el PO aprueba el plan.
- **Dos interrupts HITL**: `PLAN_REVISION` (PO aprueba el plan) + `HU_REVISION` (PO marca APROBADA/EN_ITERACION por HU). Un tercer interrupt `HU_SET_LISTO` confirma aprobación del set completo.
- **Iteración selectiva**: solo los workers cuyo `workerResponsable` coincide con HUs marcadas `EN_ITERACION` vuelven a correr.

---

## Correcciones críticas respecto al borrador original

| Aspecto | Borrador original | Definición correcta |
|---|---|---|
| Transporte tiempo real | WebSockets | SSE relay (MCP → API → Portal) |
| Workers siempre activos | No especificado | Sub Dev Backend + Sub QA (ambos siempre activos) |
| Sub QA: rol | "crea Gherkin por cada HU" | **Propietario exclusivo de todos los Gherkin**; completa criterios de HUs de cualquier worker |
| Plan de activación | Workers en paralelo desde el inicio | Orquestador evalúa plan aprobado → ACTIVO/EXCLUIDO; solo ACTIVOS corren |
| HU revision loop | "PO aprueba todas las HUs" | PO marca HU por HU: `APROBADA` o `EN_ITERACION` con comentario; solo workers propietarios de EN_ITERACION re-ejecutan |
| Transición `HU_APROBADAS` | La hace el grafo | La hace el PO via `PATCH /features/{fid}/estado { HU_APROBADAS }` tras el interrupt `HU_SET_LISTO` |
| Número workers | 7 ejecutan en paralelo | 7 disponibles; subconjunto ACTIVO según plan aprobado |

---

## Flujo completo del Grafo 3

```
PO pulsa "Generar Historias de Usuario" en portal S7
  PATCH /features/{fid}/estado { GENERANDO_HU }
  → API lanza BackgroundTasks: lanzar_grafo_3(thread_id=featureId)
  │
  ▼
Orquestador lee GI Final via MCP Tool GI { GI_FINAL }
Sub Planificador (secuencial):
  — Descompone GI en objetivos funcionales
  — Descompone en componentes de desarrollo por dominio
  — Persiste plan via MCP Tool Plan y HU { PLAN_DESARROLLO }
  │
  ▼
⏸ PAUSA — interrupt PLAN_REVISION
  MCP emite SSE → API relay → Portal S8 muestra plan al PO
  │
  ├── PO solicita ajuste
  │     POST /hitl/responder { ajuste }
  │     Sub Planificador refina → actualiza MCP → nuevo PLAN_REVISION
  │
  └── PO aprueba plan
        API marca PlanDesarrollo.aprobadoPor=PO en MCP
        API reanuda grafo: ainvoke(Command(resume={plan_aprobado: true}))
        │
        ▼
      Orquestador evalúa plan aprobado → plan de activación (ACTIVO/EXCLUIDO)
      Persiste en MCP Tool Contexto (CONTEXTO_SESION)
        │
        ▼
[RONDA N — generación de HU]
  Workers ACTIVOS en paralelo (via Send API):
    — Cada worker lee GI Final + plan aprobado + contexto acumulado via MCP
    — Genera HUs de su dominio con campos: titulo, como, quiero, para,
      criteriosAceptacion[], componente, dependencias, workerResponsable
    — Sub QA incorpora/completa criterios Gherkin en TODAS las HUs
      (EXITOSO + ERROR + REGLA_NEGOCIO — mínimo 3 por HU)
  │
  ▼
  Sub Crítico verifica cobertura total + completitud Gherkin (11 criterios)
  │
  ├── brechas o Gherkin incompleto
  │     Solo workers propietarios de brechas re-ejecutan
  │     └──► nueva ronda parcial
  │
  └── cobertura completa y Gherkin completo
        Orquestador persiste JSON de HUs via MCP Tool Plan y HU (batch)
        Escribe InterruptHITL HU_REVISION (estado ESPERANDO_RESPUESTA)
        MCP emite SSE → API relay → Portal S8
        │
        ▼
⏸ PAUSA — interrupt HU_REVISION
  Portal muestra lista de HUs al PO (estado PENDIENTE_REVISION)
  PO marca cada HU: APROBADA o EN_ITERACION con comentario
  PO → POST /hitl/responder { revisiones[]{huId, estado, comentario} }
  │
  ├── hay EN_ITERACION
  │     Workers de workerResponsable = HU marcada re-ejecutan
  │     Sub QA re-genera Gherkin de HUs refinadas
  │     Orquestador persiste versión actualizada en MCP
  │     └──► nuevo interrupt HU_REVISION (incluye aprobadas + refinadas)
  │
  └── todas APROBADAS
        Orquestador escribe InterruptHITL HU_SET_LISTO
        MCP emite SSE → PO ve confirmación
        PO → POST /hitl/responder { set_aprobado: true }
        API PATCH /features/{fid}/estado { HU_APROBADAS }
        UPDATE estadoFlujo=HU_APROBADAS en BD
```

---

## Tareas Atómicas a Implementar

### 1. Base de Datos y Modelos (shared-core)

- [ ] **Modelo SQLAlchemy**: `PlanDesarrollo`
  ```python
  id: UUID, feature_id: UUID FK,
  titulo: str, descripcion: str,
  objetivos: list[dict] (JSONB),        # lista de objetivos funcionales
  componentes: list[dict] (JSONB),      # componentes por dominio con dependencias
  aprobado_por: Optional[str],          # "PO" cuando el PO aprueba
  aprobado_en: Optional[datetime]
  ```
- [ ] **Modelo SQLAlchemy**: `HistoriaUsuario`
  ```python
  id: UUID, plan_id: UUID FK, feature_id: UUID FK,
  titulo: str, como: str, quiero: str, para: str,
  componente: str,                      # componente del plan al que pertenece
  dependencias: list[UUID] (JSONB),     # IDs de otras HUs que deben ir antes
  worker_responsable: str,              # "Sub Dev Backend", "Sub QA", etc.
  estado: Enum(BORRADOR, PENDIENTE_REVISION, APROBADA, EN_ITERACION, CON_PRD),
  comentario_po: Optional[str],         # comentario del PO al marcar EN_ITERACION
  version: int                          # incrementa con cada refinamiento
  ```
- [ ] **Modelo SQLAlchemy**: `CriterioGherkin`
  ```python
  id: UUID, hu_id: UUID FK,
  escenario: Enum(EXITOSO, ERROR, REGLA_NEGOCIO),
  dado: str, cuando: str, entonces: str
  ```
- [ ] Generar y aplicar migraciones Alembic.

### 2. Main API (FastAPI Gateway)

**Endpoints de dominio:**
- [ ] `GET/POST/PUT /features/{fid}/planes/{pid}` — CRUD PlanDesarrollo.
- [ ] `GET/POST/PUT/DELETE /planes/{pid}/hus/{huid}` — CRUD HistoriaUsuario.
- [ ] `GET/POST/PUT/DELETE /hus/{huid}/gherkins/{gid}` — CRUD CriterioGherkin.
- [ ] `PATCH /historias/{hid}` — El PO actualiza `estado` (`APROBADA`/`EN_ITERACION`) y `comentario_po` directamente en PostgreSQL (canal de aplicación — no via MCP).

**Endpoints de estado y HITL:**
- [ ] `PATCH /features/{fid}/estado` — Acepta:
  - `GENERANDO_HU` — lanza Grafo 3 via BackgroundTasks.
  - `HU_APROBADAS` — verifica que todas las HUs están en estado `APROBADA`; si no, HTTP 422.
- [ ] `GET /features/{fid}/hitl/stream` — SSE relay de interrupts `PLAN_REVISION`, `HU_REVISION`, `HU_SET_LISTO`.
- [ ] `POST /features/{fid}/hitl/responder` — API persiste respuesta del PO via MCP; `add_task(reanudar_grafo_3)` → `ainvoke(Command(resume=...), config={thread_id: featureId})`.

### 3. MCP Server — Herramientas (Grafo 3)

| Tool MCP | Operación | Quién | Momento |
|---|---|---|---|
| Tool GI | GET GI_FINAL | Orquestador, Sub Planificador, workers, Sub Crítico | Inicio y antes de cada ronda |
| Tool Plan y HU | POST PLAN_DESARROLLO | Orquestador | Tras Sub Planificador |
| Tool Plan y HU | PUT PLAN_DESARROLLO | Orquestador | Tras ajuste del Sub Planificador o aprobación del PO |
| Tool Plan y HU | POST HISTORIA_USUARIO (batch) | Orquestador | Tras cobertura validada por Sub Crítico |
| Tool Plan y HU | PUT HISTORIA_USUARIO (batch refinado) | Orquestador | Tras iteración EN_ITERACION |
| Tool Plan y HU | GET HISTORIA_USUARIO | Orquestador | Para saber qué HUs están EN_ITERACION |
| Tool Contexto | UPSERT CONTEXTO_SESION | Orquestador | Plan de activación + síntesis de cada ronda |
| Tool Contexto | GET CONTEXTO_SESION | Workers, Sub Crítico | Antes de cada ronda |
| Tool InterruptHITL | POST PLAN_REVISION | Orquestador | Antes de cada pausa de plan |
| Tool InterruptHITL | POST HU_REVISION | Orquestador | Antes de cada pausa de revisión de HUs |
| Tool InterruptHITL | POST HU_SET_LISTO | Orquestador | Cuando todas las HUs están APROBADA |
| Tool InterruptHITL | PUT RESPONDIDO | API Backend | Al recibir respuesta del PO |

**ACL — tipos permitidos para Grafo 3:**

| Tipo de artefacto | Permiso |
|---|---|
| `PLAN_DESARROLLO`, `HISTORIA_USUARIO` | ✓ escritura |
| `InterruptHITL` tipos `PLAN_REVISION`, `HU_REVISION`, `HU_SET_LISTO` | ✓ escritura |
| `GI_FINAL`, `ADR`, `NFR`, `COMPONENTE_TECNICO` | ✓ solo lectura |
| `ADR` tipo `DECISION_IMPLEMENTACION` | ✓ escritura (solo Grafo 3) |
| `GI_BORRADOR`, `SE_DIAG`, `SE_COMP`, `PRD` | ✗ rechazado (403) |

### 4. Microservicio Independiente: Grafo 3 (LangGraph + uv)

- [ ] `uv init grafo-3` — microservicio independiente.
- [ ] FastAPI interno en **Puerto 8004** con endpoints:
  - `POST /lanzar` — recibe `featureId`.
  - `POST /reanudar` — recibe `thread_id` + `Command(resume=...)`.
- [ ] **Checkpointer PostgreSQL**: `thread_id = featureId`.
- [ ] **Nodos LangGraph**:
  - `orquestador`: Lee GI_FINAL via MCP. Delega al Sub Planificador (secuencial). Persiste plan. Evalúa plan aprobado para producir plan de activación. Despacha workers ACTIVOS via Send API. Gestiona los 2 interrupts HITL. Itera selectivamente sobre HUs EN_ITERACION.
  - `sub_planificador`: Solo corre secuencial. Descompone GI en objetivos + componentes por dominio. **No genera HUs.** Si el PO solicita ajuste: refina y vuelve a presentar el plan.
  - `worker_dev_backend`: Siempre activo. Genera HUs de API endpoints, lógica de negocio, acceso a datos, integraciones. `workerResponsable: "Sub Dev Backend"`.
  - `worker_qa`: Siempre activo. **Propietario exclusivo de criterios Gherkin**. Completa/genera Gherkin de TODAS las HUs (no solo las propias). Mínimo 3 por HU (EXITOSO + ERROR + REGLA_NEGOCIO). Marca `criterioPendiente` si la HU es ambigua.
  - `worker_dev_frontend`, `worker_ux`, `worker_seguridad`, `worker_devops`, `worker_datos`: Condicionales según plan de activación.
  - `sub_critico`: Verifica 11 criterios de completitud. Detecta HUs duplicadas. Bloquea hasta que todos los criterios de workers ACTIVOS estén cerrados.
  - Nodo de pausa `PLAN_REVISION`: `interrupt()` de LangGraph.
  - Nodo de pausa `HU_REVISION`: `interrupt()` de LangGraph.

**Invariante Gherkin (validado por Sub QA antes del interrupt HU_REVISION):**

Toda HU en estado `PENDIENTE_REVISION` que llega al interrupt **debe tener exactamente 3 o más criterios Gherkin verificables**. Si Sub QA no puede producirlos porque la HU es ambigua, la marca `EN_ITERACION` con comentario al worker propietario.

**Criterios de completitud del Sub Crítico (11 ítems):**

| # | Criterio | Propietario | Si excluido |
|---|---|---|---|
| 1 | Plan aprobado por PO con objetivos y componentes persistido en MCP | Sub Planificador | — (siempre) |
| 2 | Cada requisito funcional del GI Final cubierto por al menos 1 HU de backend | Sub Dev Backend | — (siempre) |
| 3 | Cada HU tiene mínimo 3 Gherkin verificables (EXITOSO + ERROR + REGLA_NEGOCIO) | Sub QA | — (siempre) |
| 4 | Todos los `Entonces` Gherkin son verificables (no ambiguos ni subjetivos) | Sub QA | — (siempre) |
| 5 | HUs de componentes UI cubren estados de carga, error y vacío | Sub Dev Frontend | N/A |
| 6 | Flujos de usuario, accesibilidad y estados de interacción cubiertos | Sub UX | N/A |
| 7 | HUs de autenticación, autorización y validaciones de seguridad incluidas | Sub Seguridad | N/A |
| 8 | HUs de pipelines CI/CD, configuración de infra y monitoreo incluidas | Sub DevOps | N/A |
| 9 | HUs de migraciones de BD, seeds e integridad de datos incluidas | Sub Datos | N/A |
| 10 | Sin HUs duplicadas entre workers — cada HU tiene trazabilidad a un componente del plan | — (siempre) | — |
| 11 | Formato HU completo: titulo, como, quiero, para, criteriosAceptacion[], componente, dependencias, workerResponsable | — (siempre) | — |

### 5. Frontend Angular — Pantallas S8, S9

**Servicios:**
- [ ] `HuService` — CRUD de PlanDesarrollo, HistoriaUsuario, CriterioGherkin.
- [ ] `HitlService` — SSE a `/features/{fid}/hitl/stream`; `POST /hitl/responder`.

**Pantalla S8 — GENERANDO_HU (Frame `8g0b2`)**

_Fase 1: Plan en revisión (interrupt PLAN_REVISION)_
- [ ] Al llegar el interrupt `PLAN_REVISION` via SSE: mostrar el plan de desarrollo generado por Sub Planificador.
  - Lista de objetivos funcionales.
  - Árbol de componentes por dominio con dependencias.
- [ ] Botón "Solicitar ajuste": input de texto libre → `POST /hitl/responder { ajuste: "..." }`.
- [ ] Botón "Aprobar Plan": `POST /hitl/responder { plan_aprobado: true }`.

_Fase 2: HUs en generación (workers corriendo)_
- [ ] Monitor en tiempo real: eventos SSE muestran avance ("Sub Dev Backend: generando HU para endpoint POST /items...", "Sub QA: completando Gherkin de 'HU-03'...").
- [ ] Las HUs aparecen en tiempo real via polling o evento SSE `on_tool_end`.

_Fase 3: HUs en revisión (interrupt HU_REVISION)_
- [ ] Al llegar el interrupt `HU_REVISION` via SSE: mostrar lista interactiva de HUs con estado `PENDIENTE_REVISION`.
  - Cada HU: título, descripción `Como/Quiero/Para`, worker responsable, lista de Gherkin con escenario/dado/cuando/entonces.
  - Toggle: `APROBADA` / `EN_ITERACION`.
  - Si `EN_ITERACION`: textarea de comentario para el worker.
- [ ] El PO puede editar HUs directamente via `PATCH /historias/{hid}` (estado y comentario).
- [ ] Botón "Enviar revisión" → `POST /hitl/responder { revisiones[] }`.

**Pantalla S9 — HU_APROBADAS (Frame `VxzXZ`)**
- [ ] Lista completa de HUs aprobadas con badge de estado.
- [ ] Expansor por HU: muestra criterios Gherkin completos.
- [ ] Editor de HU: formulario reactivo para editar titulo/descripcion via `PUT /planes/{pid}/hus/{huid}`.
- [ ] Editor de Gherkin: añadir/modificar/eliminar criterios via CRUD `/hus/{huid}/gherkins/{gid}`.
- [ ] Botón "Generar PRD" (visible para LT): `POST /features/{fid}/prds/generar { huIds[] }` (inicia Grafo 4, no cambia estadoFlujoFeature).

---

## Operaciones API Backend

| Endpoint | Quién lo llama | Qué hace |
|---|---|---|
| `PATCH /features/{fid}/estado` → `GENERANDO_HU` | Portal (PO) | Lanza Grafo 3 via BackgroundTasks |
| `GET /features/{fid}/hitl/stream` | Portal (SSE) | Relay de `PLAN_REVISION`, `HU_REVISION`, `HU_SET_LISTO` |
| `POST /features/{fid}/hitl/responder` | Portal (PO) | Persiste respuesta via MCP; reanuda grafo via `ainvoke(Command(resume=...))` |
| `PATCH /historias/{hid}` | Portal (PO) | Actualiza estado (`APROBADA`/`EN_ITERACION`) y comentario directamente en BD (canal aplicación) |
| `PATCH /features/{fid}/estado` → `HU_APROBADAS` | Portal (PO, tras HU_SET_LISTO) | Verifica todas HUs en `APROBADA`; si no → 422 con HUs pendientes |

---

## Operaciones SQL (vía API Backend — los agentes nunca acceden a SQL directamente)

| Operación SQL | Cuándo |
|---|---|
| `UPDATE feature SET estadoFlujo=GENERANDO_HU` | Al recibir `PATCH /estado` del portal (PO) |
| `INSERT plan_desarrollo(featureId, titulo, ...)` | Via MCP Tool Plan y HU al persistir plan del Sub Planificador |
| `UPDATE plan_desarrollo SET aprobado_por='PO'` | Via MCP Tool Plan y HU al aprobar el PO |
| `INSERT historia_usuario(planId, titulo, ...)` | Via MCP Tool Plan y HU (batch) tras validación del Sub Crítico |
| `UPDATE historia_usuario SET estado='EN_ITERACION', comentario_po=...` | Via `PATCH /historias/{hid}` del portal (canal aplicación directo) |
| `UPDATE historia_usuario SET estado='APROBADA'` | Via `PATCH /historias/{hid}` del portal |
| `UPDATE feature SET estadoFlujo=HU_APROBADAS` | Al recibir `PATCH /estado` del portal con todas HUs en APROBADA |

---

## Checklist de Verificación

- [ ] Grafo 3 arranca en puerto 8004 sin errores.
- [ ] Sub Planificador corre secuencial y produce plan estructurado (objetivos + componentes por dominio).
- [ ] `POST /hitl/responder { plan_aprobado: true }` reanuda el grafo y activa el plan de activación de workers.
- [ ] SSE relay: portal S8 recibe interrupts `PLAN_REVISION` y `HU_REVISION` desde `/features/{fid}/hitl/stream`.
- [ ] Sub QA completa Gherkin de HUs de todos los workers — exactamente 3 por HU (mínimo).
- [ ] Sub Crítico detecta y bloquea HUs con Gherkin incompleto antes del interrupt HU_REVISION.
- [ ] PO puede marcar `EN_ITERACION` con comentario; solo el worker propietario vuelve a ejecutar.
- [ ] HU refinadas reemplazadas correctamente en MCP y en BD.
- [ ] Tras todas `APROBADAS`, `PATCH HU_APROBADAS` funciona. Retorna 422 si alguna HU no tiene estado `APROBADA`.
- [ ] CRUD de HU y Gherkin via Main API es funcional (portal S9).

---

## Evaluación de Viabilidad

**Veredicto: Viable con consideraciones de estado**

- **Múltiples interrupts HITL** sucesivos en LangGraph: un `interrupt()` para el plan, múltiples `interrupt()` potenciales en el loop de revisión de HUs — LangGraph maneja esto sin problema con el checkpointer PostgreSQL.
- **Map-Reduce dinámico**: Sub Planificador genera lista de componentes. Send API de LangGraph instancia un worker paralelo por cada componente del plan ACTIVO.
- **Contexto dual en TOON**: `leer_gi_y_componentes` es un JOIN de GI_FINAL + NFRs + ADRs + ComponentesTécnicos en un único string TOON — patrón estándar de MCP para optimizar el límite de contexto.
- **Iteración selectiva**: al reanudar con `Command(resume=revisiones)`, el Orquestador filtra `workerResponsable` de HUs `EN_ITERACION` y usa Send API para despachar solo los workers pertinentes.
- **Sub QA como propietario exclusivo de Gherkin**: simplifica el modelo de ownership — cualquier ambigüedad de Gherkin es responsabilidad de Sub QA, no del worker que generó la HU.
