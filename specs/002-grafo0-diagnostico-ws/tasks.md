# Tasks: Grafo 0 — Diagnóstico y Comprensión con WebSocket

**Input**: Design documents from `/specs/002-grafo0-diagnostico-ws/`  
**Prerequisites**: `plan.md` ✅ | `spec.md` ✅ | `research.md` ✅ | `data-model.md` ✅ | `contracts/` ✅

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: User story this task belongs to (US1–US5)
- Paths are relative to `grafo_0_diagnostico/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project scaffold and cross-cutting tooling — no functional logic yet.

- [X] T001 Update `pyproject.toml` with all runtime and dev dependencies from `plan.md` Technical Context; verify `uv sync` completes without errors
- [X] T002 [P] Create `grafo_0/config.py` — `Settings(BaseSettings)` with all env vars; verify `get_settings()` loads from `.env` and `mypy --strict` passes
- [X] T003 [P] Create `grafo_0/observabilidad/logging.py` — `configure_logging()` emitting structured JSON with `feature_id`, `grafo`, `nodo` context fields
- [X] T004 [P] Create `grafo_0/observabilidad/metricas.py` — 6 Prometheus counters/histograms; `GET /metrics` returns Prometheus text format
- [X] T005 [P] Create `grafo_0/observabilidad/trazas.py` — `configure_tracing()` initializing OTel SDK; graceful no-op when OTLP endpoint is absent
- [X] T006 Create `grafo_0/app.py` — FastAPI app with lifespan, `GET /health` → 200 `{"status":"ok"}`, `GET /ready` → 200 with PostgreSQL and MCP checks; includes routers
- [X] T007 Add `AsyncPostgresSaver.setup()` call inside `app.py` lifespan — LangGraph tables created on startup; index `idx_langgraph_checkpoints_thread` created; `compile_graph(saver)` + `set_graph(graph)` called so saver stays open for full app lifetime

**Checkpoint**: `uv run uvicorn grafo_0.app:app` starts; `/health` and `/ready` respond.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core shared types, transport layer, and MCP client — must be complete before any user story implementation.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T008 [P] Create `grafo_0/estado.py` — `Grafo0Estado(TypedDict)` with all fields from `data-model.md`; zero LangGraph imports in this file; includes two new optional fields `titulo_idea_actualizado: Optional[str]` and `descripcion_idea_actualizada: Optional[str]` (populated by T028 when PO's CORRECCION payload modifies the idea, consumed by T041 before signaling ELICITANDO)
- [X] T009 [P] Create `grafo_0/prompts/orquestador.py` — `SYSTEM_PROMPT` constant; verify < 2000 tokens; includes mission, domain, and tools sections
- [X] T010 [P] Create `grafo_0/transporte/evento_ws.py` — `TipoEventoWS` enum (12 types), `EventoWS` Pydantic model, `build_evento(tipo, feature_id, payload)` → JSON-serializable dict
- [X] T011 Create `grafo_0/transporte/ws_manager.py` — `WebSocketManager`: `connect()`, `disconnect()`, `broadcast(feature_id, evento)`, `push_interrupt_activo(feature_id, ws)`; thread-safe with asyncio locks; depends on T010
- [X] T012 [P] Create `grafo_0/herramientas/mcp_cliente.py` — `MCPClient` singleton connecting to MCP Server via SSE transport; tool list returns Tool Contexto, ADR, Sesión, InterruptHITL

**Checkpoint**: Foundation ready — `Grafo0Estado`, `EventoWS`, `WebSocketManager`, and `MCPClient` all importable without errors.

---

## Phase 3: User Story 1 — Inicio del diagnóstico (Priority: P1) 🎯 MVP

**Goal**: A feature in `DIAGNOSTICANDO` triggers Grafo 0; PO receives real-time diagnosis events via WebSocket before the first HITL pause.

**Independent Test**: Start grafo for a feature with valid content; connect WebSocket; verify `DIAGNOSTICO_LISTO` event and `SE_DIAG` artefact arrive before any HITL interrupt.

### Tests for User Story 1 ⚠️ — Write FIRST, ensure they FAIL before implementation

- [X] T013 [P] [US1] Write unit tests for `validar_contenido` — 15+ cases: empty string → INVALIDO; greeting → INVALIDO; no-meaning text → INVALIDO; vague software idea → VALIDO; short string with technical verb → VALIDO; in `tests/unit/test_validar_contenido.py`

### Implementation for User Story 1

- [X] T014 [P] [US1] Create `grafo_0/herramientas/mcp_contexto.py` — `leer_contexto_feature(feature_id)` → `titulo_idea`, `descripcion_idea`, `proyecto_id`, `lt_responsable_id` via Tool Contexto; depends on T012
- [X] T015 [P] [US1] Create `grafo_0/herramientas/mcp_sesion.py` — `upsert_se_diag(feature_id, payload)` idempotent upsert; depends on T012
- [X] T016 [P] [US1] Create `grafo_0/herramientas/mcp_interrupt.py` — `crear_interrupt(feature_id, tipo, payload)` → interrupt_id; `leer_interrupt_activo(feature_id)` → interrupt or None; `marcar_procesado(interrupt_id)` atomic; depends on T012
- [X] T017 [US1] Create `grafo_0/nodos/leer_contexto.py` — populates `titulo_idea`, `descripcion_idea`, `proyecto_id`, `lt_responsable_id` in state; depends on T008, T014
- [X] T018 [US1] Create `grafo_0/nodos/validar_contenido.py` — deterministic classifier: regex layer first, LLM classifier fallback; sets `contenido_valido: bool`; NO routing logic delegated to LLM; depends on T008, T009
- [X] T019 [US1] Create `grafo_0/nodos/contenido_invalido.py` — `interrupt()` with `CONTENIDO_INVALIDO` payload; increments `intentos_contenido_invalido`; conditional edge handles ABANDONO response and 3-attempt limit; depends on T008
- [X] T020 [US1] Create `grafo_0/nodos/analizar_idea.py` — LLM call with `SYSTEM_PROMPT` + TOON payload; produces `se_diag` validated by `SeDiag` Pydantic schema; `RetryPolicy(max_attempts=3)`; depends on T008, T009
- [X] T021 [US1] Create `grafo_0/nodos/persistir_se_diag.py` — upsert `SE_DIAG` via `mcp_sesion`; create `DIAGNOSTICO_REVISION` InterruptHITL via `mcp_interrupt`; populate `interrupt_id_diag`; broadcast `DIAGNOSTICO_LISTO` via ws_manager; depends on T011, T015, T016
- [X] T022 [US1] Create `grafo_0/routers/websocket.py` — `@router.websocket("/ws/features/{feature_id}")`: accept connection, register in ws_manager, push active interrupt if exists (FR-023), consumer loop; WS close code 1000 on clean termination; depends on T011, T016
- [X] T023 [US1] Create `grafo_0/servicios/lanzador.py` — `lanzar_grafo_0(feature_id)`: runs `graph.astream_events(version="v2")`, maps LangGraph events to `EventoWS`, calls `ws_manager.broadcast()` per event; `asyncio.create_task` for non-blocking launch; also implements `reanudar_grafo_0()` for HITL resume; depends on T010, T011
- [X] T024 [US1] Create `grafo_0/grafo.py` — `compile_graph(checkpointer)`: `StateGraph(Grafo0Estado)` with nodes `leer_contexto → validar_contenido → (conditional) → analizar_idea → persistir_se_diag → revisar_diagnostico`; compile with `AsyncPostgresSaver`; `graph.get_graph().print_ascii()` shows correct partial flow (leer_adrs and Fase 1 nodes will be added in T051 and T042 respectively); depends on T008, T017–T021
- [X] T025 [P] [US1] Write integration test: 3 consecutive invalid reformulations → `GRAFO_TERMINADO_SIN_ARTEFACTOS`; no SE_DIAG/SE_COMP written; feature stays in `DIAGNOSTICANDO`; in `tests/integration/test_grafo_contenido_invalido.py`; uses InMemorySaver + MCP mock
- [X] T026 [P] [US1] Write integration test: LLM fails 3× with retries → `GRAFO_ERROR` emitted via WS; feature remains in `DIAGNOSTICANDO`; in `tests/integration/test_grafo_llm_error.py`

**Checkpoint**: US1 fully functional — Grafo 0 starts, validates content, generates SE_DIAG, pauses at HITL.

---

## Phase 4: User Story 2 — Revisión iterativa del diagnóstico (Priority: P1)

**Goal**: PO receives HITL interrupt, sends corrections, grafo updates SE_DIAG and re-presents; loop ends on CONFIRMACION.

**Independent Test**: Simulate `DIAGNOSTICO_REVISION` interrupt; send `CORRECCION` response; verify grafo resumes, emits `DIAGNOSTICO_ACTUALIZADO`; send `CONFIRMACION`; verify grafo advances to Fase 1.

### Tests for User Story 2 ⚠️ — Write FIRST, ensure they FAIL before implementation

- [X] T027 [P] [US2] Write integration test: HITL correction loop Fase 0 — `DIAGNOSTICO_LISTO` → CORRECCION → `DIAGNOSTICO_ACTUALIZADO` → CONFIRMACION → `COMPRENSION_LISTA`; in `tests/integration/test_grafo_hitl_correcciones.py`

### Implementation for User Story 2

- [X] T028 [P] [US2] Create `grafo_0/nodos/revisar_diagnostico.py` — `interrupt()` with interrupt_id; reads PO response from resumed state; populates `correcciones_diag` (CORRECCION) or `diagnostico_confirmado` (CONFIRMACION); if CORRECCION payload contains `titulo_idea` or `descripcion_idea` keys, write those values to `titulo_idea_actualizado` and `descripcion_idea_actualizada` in state respectively (FR-020; consumed later by T041); ignores irrelevant messages with reminder event; depends on T008
- [X] T029 [P] [US2] Create `grafo_0/nodos/aplicar_corr_diag.py` — LLM call incorporating `correcciones_diag` into `se_diag`; updates `correccionesPO` field; `RetryPolicy(max_attempts=3)`; depends on T008, T009
- [X] T030 [US2] Create `grafo_0/routers/hitl.py` — `POST /features/{feature_id}/hitl/responder`: validate `RespuestaHITLRequest` (Pydantic v2); call `mcp_interrupt.marcar_procesado()` atomically; return 200 or DUPLICADO_IGNORADO; depends on T016
- [X] T031 [US2] Add resume logic in `routers/hitl.py` — after marking interrupt processed, `asyncio.create_task(reanudar_grafo_0(feature_id, interrupt_id, respuesta))` without blocking HTTP response; depends on T023, T030
- [X] T032 [US2] Update `grafo_0/grafo.py` — add `revisar_diagnostico` and `aplicar_corr_diag` nodes with correct conditional edges (CORRECCION → aplicar_corr_diag → persistir_se_diag; CONFIRMACION → elaborar_comprension); depends on T024, T028, T029

**Checkpoint**: US2 independently testable — HITL correction loop for Fase 0 complete.

---

## Phase 5: User Story 3 — Elaboración y aprobación de la comprensión (Priority: P1)

**Goal**: After confirming diagnosis, grafo elaborates SE_COMP; PO can correct or approve; on approval, signals ELICITANDO and Grafo 0 terminates.

**Independent Test**: Start grafo from a confirmed diagnosis checkpoint; verify SE_COMP emitted with 5 dimensions; send APROBACION; verify `/internal/features/{fid}/estado` called with ELICITANDO and `GRAFO_COMPLETADO` WS event emitted.

### Tests for User Story 3 ⚠️ — Write FIRST, ensure they FAIL before implementation

- [X] T033 [P] [US3] Write integration test: happy path — feature → `GRAFO_COMPLETADO`; SE_DIAG and SE_COMP written to MCP mock; `/internal/` called with service token; in `tests/integration/test_grafo_flujo_feliz.py`; uses InMemorySaver + MCP mock + API mock; asserts elapsed time from `lanzar_grafo_0()` invocation to receipt of `DIAGNOSTICO_LISTO` WS event < 30s (mock LLM configured with fixed 100ms latency; real-LLM benchmarking is a staging concern, not CI)
- [X] T034 [P] [US3] Write integration test: HITL correction loop Fase 1 — `COMPRENSION_LISTA` → CORRECCION → `COMPRENSION_ACTUALIZADA` → APROBACION → `GRAFO_COMPLETADO`; extends `test_grafo_hitl_correcciones.py`

### Implementation for User Story 3

- [X] T035 [P] [US3] Create `grafo_0/nodos/elaborar_comprension.py` — LLM call produces `se_comp` validated by `SeComp` Pydantic schema; all 5 dimensions non-empty enforced by validators (SC-010); `RetryPolicy(max_attempts=3)`; depends on T008, T009
- [X] T036 [P] [US3] Update `grafo_0/herramientas/mcp_sesion.py` — add `upsert_se_comp(feature_id, payload)` idempotent upsert alongside existing `upsert_se_diag`; depends on T012
- [X] T037 [US3] Create `grafo_0/nodos/persistir_se_comp.py` — upsert `SE_COMP` via `mcp_sesion.upsert_se_comp`; create `COMPRENSION_REVISION` InterruptHITL; populate `interrupt_id_comp`; broadcast `COMPRENSION_LISTA` via ws_manager; depends on T011, T016, T035, T036
- [X] T038 [P] [US3] Create `grafo_0/nodos/revisar_comprension.py` — `interrupt()` with interrupt_id; reads PO response; populates `correcciones_comp` (CORRECCION) or `comprension_aprobada` (APROBACION); ignores irrelevant messages with reminder; depends on T008
- [X] T039 [P] [US3] Create `grafo_0/nodos/aplicar_corr_comp.py` — LLM call incorporating `correcciones_comp` into `se_comp`; `RetryPolicy(max_attempts=3)`; depends on T008, T009
- [X] T040 [US3] Create `grafo_0/servicios/cliente_interno.py` — two methods: (1) `señalizar_estado_elicitando(feature_id)`: `httpx.AsyncClient POST /internal/features/{fid}/estado` with `X-Service-Token`; tenacity retry 3× exponential backoff; handles 401, 422, 503; emits `GRAFO_ERROR` via WS on persistent failure; (2) `actualizar_idea_feature(feature_id, titulo_idea, descripcion_idea)`: `httpx.AsyncClient PATCH /internal/features/{fid}/idea` with `X-Service-Token` and body `{"titulo_idea": ..., "descripcion_idea": ...}`; tenacity retry 3× exponential backoff; handles 401, 404, 422, 503; emits `GRAFO_ERROR` via WS on persistent failure (FR-020); depends on T011
- [X] T041 [US3] Create `grafo_0/nodos/señalizar_elicitando.py` — (1) if `titulo_idea_actualizado` or `descripcion_idea_actualizada` are non-null in state, calls `cliente_interno.actualizar_idea_feature()` first (FR-020); (2) calls `cliente_interno.señalizar_estado_elicitando()`; emits `GRAFO_COMPLETADO` or `GRAFO_ERROR` via ws_manager; closes WS connections for feature; depends on T011, T040
- [X] T042 [US3] Complete `grafo_0/grafo.py` — add elaborar_comprension, persistir_se_comp, revisar_comprension, aplicar_corr_comp, señalizar_elicitando nodes; all conditional edges correct; full StateGraph compiles; depends on T032, T035–T041

**Checkpoint**: Full Grafo 0 pipeline functional — Fase 0 + Fase 1 + signaling ELICITANDO end-to-end.

---

## Phase 6: User Story 4 — Comunicación en tiempo real vía WebSocket (Priority: P2)

**Goal**: WebSocket channel delivers all 12 event types reliably; multi-client; reconnection pushes active interrupt; duplicate HITL responses are deduplicated.

**Independent Test**: Connect `websocat` to `/ws/features/{id}`; trigger full execution; verify all 12 event types received in order; disconnect mid-execution; reconnect; verify active interrupt pushed immediately.

### Tests for User Story 4 ⚠️ — Write FIRST, ensure they FAIL before implementation

- [X] T043 [P] [US4] Write unit tests for `EventoWS` serialization — `to_json()` for all 12 event types produces valid JSON with required fields; timestamp in ISO 8601; in `tests/unit/test_evento_ws.py`
- [X] T044 [P] [US4] Write unit tests for `WebSocketManager` — connect/disconnect/broadcast correct; multi-client: event reaches all sockets; reconnect push of active interrupt; in `tests/unit/test_ws_manager.py`
- [X] T045 [P] [US4] Write integration test: PO abandonment during HITL — `ABANDONO` response → grafo terminates; no artefacts written; `/internal/` never called; in `tests/integration/test_grafo_abandono_po.py`
- [X] T046 [P] [US4] Write integration test: two concurrent POST to same interrupt → first accepted, second returns `DUPLICADO_IGNORADO`; `RESPUESTA_DUPLICADA_IGNORADA` WS event emitted; in `tests/integration/test_grafo_hitl_correcciones.py` (extend)

### Implementation for User Story 4

- [X] T047 [US4] Implement deduplication policy in `grafo_0/routers/hitl.py` — atomic `UPDATE ... WHERE estado='ESPERANDO_RESPUESTA' RETURNING interrupt_id` via MCP; on conflict emit `RESPUESTA_DUPLICADA_IGNORADA` via ws_manager to late client; FR-024; depends on T030
- [X] T048 [US4] Verify SC-004 latency: add timestamp logging in `servicios/lanzador.py`; integration test measures event emission → WS receipt < 2s under normal load; update `lanzador.py` if buffering detected; depends on T023
- [X] T063 [P] [US4] Write integration test: 10 concurrent feature executions — launch 10 simultaneous `lanzar_grafo_0()` calls with distinct `feature_id`s using InMemorySaver + MCP mock; assert no state bleed (each feature's `se_diag` contains only its own `feature_id`); SC-005; in `tests/integration/test_grafo_concurrencia.py`; depends on T023

**Checkpoint**: US4 WebSocket transport fully verified — latency, multi-client, reconnection, deduplication.

---

## Phase 7: User Story 5 — Consulta de ADRs globales y de proyecto (Priority: P2)

**Goal**: On startup, grafo reads GLOBAL and PROYECTO ADRs from MCP (read-only) and uses them to enrich the diagnosis.

**Independent Test**: Load test ADRs in MCP mock before starting grafo; verify SE_DIAG references conflicts with those ADRs; verify no ADR write calls are made.

### Implementation for User Story 5

- [X] T049 [P] [US5] Create `grafo_0/herramientas/mcp_adr.py` — `leer_adrs(proyecto_id)` returns list of ADRs with `alcance IN (GLOBAL, PROYECTO)` and `estado IN (APROBADO, VIGENTE)` in TOON format; strictly read-only; depends on T012
- [X] T050 [US5] Create `grafo_0/nodos/leer_adrs.py` — calls `mcp_adr.leer_adrs(proyecto_id)` once; populates `adrs_contexto` in state; NO re-reads in subsequent nodes; depends on T008, T049
- [X] T051 [US5] Update `grafo_0/grafo.py` — insert `leer_adrs` node after `leer_contexto` and before `validar_contenido` in the StateGraph; depends on T042, T050

**Checkpoint**: US5 functional — ADRs loaded once at startup and inform diagnosis without write side effects.

---

## Phase 8: Observabilidad (Cross-Cutting)

**Purpose**: Logs, metrics, and distributed traces across all phases — required by FR-022 and SC-011.

- [X] T052 [P] Add `structlog.get_logger()` context binding in every node file — bind `feature_id`, `nodo`, `fase`; log `INICIADO`, `COMPLETADO`, `ERROR` events; in all `grafo_0/nodos/*.py`
- [X] T053 [P] Add OTel spans in LLM nodes — `analizar_idea.py`, `elaborar_comprension.py`, `aplicar_corr_diag.py`, `aplicar_corr_comp.py`; attributes: `llm.model`, `llm.tokens_used`, `llm.duration_ms`
- [X] T054 [P] Add OTel spans in MCP tool functions — `herramientas/mcp_contexto.py`, `mcp_adr.py`, `mcp_sesion.py`, `mcp_interrupt.py`; attribute `mcp.tool`, `mcp.duration_ms`
- [X] T055 [P] Add OTel span per WS broadcast in `transporte/ws_manager.py` — span `ws.broadcast` with `ws.tipo_evento`, `ws.feature_id`, `ws.num_clients`
- [X] T056 Update Prometheus metrics in key locations — `servicios/lanzador.py`, LLM nodes, `routers/hitl.py`; all 6 required metrics update correctly during execution
- [X] T057 Verify SC-011 — run a complete execution; confirm OTel trace shows all spans: leer_contexto → leer_adrs → validar → analizar → persist_diag → interrupt → elaborar → persist_comp → interrupt → señalizar; depends on T052–T056

---

## Phase 9: Polish & Code Quality

**Purpose**: CI-ready tooling and coverage gate.

- [X] T058 [P] Configure `[tool.ruff]`, `[tool.mypy]`, `[tool.pytest.ini_options]` sections in `pyproject.toml`; CI-ready without extra config
- [X] T059 [P] Run `ruff check grafo_0/ tests/` and fix all warnings to zero
- [X] T060 [P] Run `mypy --strict grafo_0/` and fix all type errors to zero
- [X] T061 Run `pytest --cov=grafo_0 --cov-fail-under=80`; add missing tests until coverage > 80%
- [X] T062 Run `quickstart.md` validation end-to-end — `uv sync`, start service, run E2E test script from quickstart; all steps pass cleanly

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies — start immediately
- **Phase 2 (Foundational)**: Depends on Phase 1 — **BLOCKS all user stories**
- **Phase 3 (US1)**: Depends on Phase 2 — first story to implement
- **Phase 4 (US2)**: Depends on Phase 3 (needs grafo StateGraph scaffold from T024)
- **Phase 5 (US3)**: Depends on Phase 4 (needs complete Fase 0 graph to build Fase 1)
- **Phase 6 (US4)**: Depends on Phase 3+ (needs lanzador.py and ws_manager in place)
- **Phase 7 (US5)**: T049/T050 depend only on Phase 2 (T012 for MCPClient singleton, T008 for Grafo0Estado) — they may run in parallel with Phase 3; T051 depends on Phase 5 (T042 — full StateGraph must exist before the `leer_adrs` node can be inserted)
- **Phase 8 (Observabilidad)**: Depends on Phases 3–7 (all files must exist)
- **Phase 9 (Polish)**: Depends on all phases complete

### Within Each User Story

- Tests MUST be written and FAIL before implementation begins
- MCP tool files before node files (nodes import tools)
- Node files before grafo.py updates (grafo composes nodes)
- `grafo.py` updates before router/lanzador tests (needs compiled graph)

### Parallel Opportunities

All tasks marked `[P]` can run in parallel within their phase.  
Phases 3 and 7 can overlap after Phase 2 (different nodes, no shared files).  
Phases 6 and 7 can run in parallel after Phase 5.  
Phases 8 and 9 tasks marked `[P]` are independent within their phase.

---

## Traceability: FR/SC → Tasks

| FR / SC | Key Tasks |
|---|---|
| FR-001 (launch in DIAGNOSTICANDO) | T023 |
| FR-002 (WebSocket endpoint) | T022, T043, T044 |
| FR-003 (read payload via MCP Contexto) | T014, T017 |
| FR-004 (read ADRs at startup) | T049, T050, T051 |
| FR-005 (validate content) | T018, T013 |
| FR-006 (3 invalid → auto-terminate) | T019, T025 |
| FR-007 (SE_DIAG with 4 dimensions) | T020, T015 |
| FR-008 (interrupt DIAGNOSTICO_REVISION) | T021, T016 |
| FR-009 (correction loop Fase 0) | T028, T029, T032, T027 |
| FR-010 (SE_COMP with 5 dimensions) | T035, T036, SC-010) |
| FR-011 (interrupt COMPRENSION_REVISION) | T037, T016 |
| FR-012 (correction loop Fase 1) | T038, T039, T042, T034 |
| FR-013 (signal ELICITANDO) | T040, T041 |
| FR-014 (ignore irrelevant messages) | T028, T038 |
| FR-015 (HITL responder endpoint) | T030, T031 |
| FR-016 (ACL — only SE_DIAG, SE_COMP, InterruptHITL) | T014–T016, T036, T049 |
| FR-017 (PostgreSQL checkpointer) | T007, T024 |
| FR-018 (emit SE_DIAG updated via WS) | T021 |
| FR-019 (emit SE_COMP updated via WS) | T037 |
| FR-020 (update idea if PO corrects) | T028, T040, T041 |
| FR-021 (LLM retry 3× + GRAFO_ERROR) | T020, T035, T039, T026 |
| FR-022 (full observability) | T052–T057 |
| FR-023 (push active interrupt on connect) | T022, T044 |
| FR-024 (first-wins deduplication) | T047, T046 |
| SC-004 (WS latency < 2s) | T048 |
| SC-005 (no state bleed between concurrent features) | T063 |
| SC-006 (reconnect < 5s) | T022, T044 |
| SC-007 (100% state in PostgreSQL) | T007, T024 |
| SC-008 (ACL 100% verifiable) | T014–T016, T033 |
| SC-010 (SE_COMP always 5 dimensions) | T035, T033 |
| SC-011 (100% distributed traces) | T053–T057 |
