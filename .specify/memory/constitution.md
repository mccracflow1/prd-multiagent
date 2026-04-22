<!--
SYNC IMPACT REPORT
==================
Version change: (blank template) → 1.0.0
Source document: CONSTITUCION.md v2.0 — Edición Extendida (project root)

Added sections:
  - Core Principles (7 foundational laws, Chapters I–VII of CONSTITUCION.md)
  - Technical Architecture & Patterns (condensed from Chapters VIII–XII)
  - Quality, Security & Operational Standards (condensed from Chapters XIII–XXI)
  - Governance

Modified principles: N/A — first fill from blank template.
Removed sections: N/A

Templates checked:
  - .specify/templates/plan-template.md        ✅ Constitution Check gate present; no update required
  - .specify/templates/spec-template.md        ✅ FR/Gherkin structure aligns with Art. 3.2 / HU criteria; no update required
  - .specify/templates/tasks-template.md       ✅ Phase structure covers security, observability, testing as required; no update required
  - .specify/extensions/git/commands/*.md      ✅ No outdated agent-specific (CLAUDE-only) references found

Deferred items:
  - TODO(RATIFICATION_DATE): Exact project ratification date unknown.
    Check project inception records or git initial commit date.
-->

# BotSquad Studio Constitution

Este documento es la copia condensada y procesable de la constitución del proyecto
para uso por agentes y verificaciones de conformidad. La fuente canónica extendida
es `CONSTITUCION.md` en la raíz del repositorio.

## Core Principles

### I. La Regla de los Dos Canales (Two-Channel Rule)

Two strictly isolated channels MUST exist and MUST never cross:

- **Canal de la Aplicación** — Angular Portal ↔ FastAPI Backend ↔ PostgreSQL.
  The Portal MUST only call the API Backend. All `Feature` state changes MUST
  use `PATCH /features/{fid}/estado`. The Portal MUST NOT call MCP directly.
- **Canal del Agente** — LangGraph Grafos ↔ MCP Server ↔ PostgreSQL.
  Agents MUST only access the database through governed MCP Tools. Agents MUST
  NOT execute raw SQL or call the Main API endpoints.
- **Señalización interna** — Graphs signal completed state transitions via
  `POST /internal/features/{fid}/estado` with a service token only. This
  endpoint MUST NOT be exposed publicly.
- **Lanzamiento de grafos** — Graphs are launched exclusively as FastAPI
  `BackgroundTask`s. Graphs MUST NOT invoke other graphs directly.

### II. Soberanía Humana — HITL como Primera Clase

Humans (PO and LT) MUST retain final decision authority at every critical
state transition. Agents propose; humans dispose.

- Graphs MUST use `interrupt(payload)` before any critical state transition,
  where `payload` is JSON-serializable and describes the expected human action.
- Three feedback routes are supported: approve (graph advances), edit artifacts
  via API CRUD (graph reads updated state on resume), or reject with free text
  (graph regenerates only affected components).
- `EstadoFlujoFeature` governs which graph may run. State MUST only be mutated
  by humans via `PATCH /features/{fid}/estado`.
- Graph resumption MUST use:
  `ainvoke(Command(resume=value), config={"configurable": {"thread_id": fid}})`
  where `thread_id` is always the Feature UUID.
- All writes that occur **before** `interrupt()` in a node MUST be idempotent
  (prefer `upsert` over `insert`) to prevent duplicates on resume.
- All graphs using `interrupt()` MUST compile with `AsyncPostgresSaver` as
  checkpointer.

### III. Persistencia Selectiva y Validación Estricta

Business rules and database constraints MUST be enforced algorithmically in
code — not delegated to LLMs.

- Out-of-domain ideas (marked `NO_VIABLE`) MUST be rejected via Conditional
  Edges before any MCP save tool is invoked.
- State transition validations MUST be performed by FastAPI code. Invalid
  transitions MUST return HTTP 422.
- The DSR Checklist (all 6 items) MUST be green before the
  `GI_FINAL_PENDIENTE → REQ_TECNICOS_APROBADOS` transition is permitted:
  1. GI Final has NFRs with numeric values (p95, uptime %, TPS, security)
  2. ADRs approved with explicit tradeoffs (minimum 2 alternatives per ADR)
  3. `ComponentesTécnicos` defined with responsibilities
  4. No TBDs without owner and deadline
  5. Elicitation session formally closed
  6. Sub Crítico of Grafo 2 approved closure
- All FastAPI input models MUST use Pydantic v2 with explicit validators.
  Models MUST NOT reach business logic without validation.

### IV. Economía de Contexto — Patrón TOON

LLM token budget is the scarcest resource and MUST be managed proactively.

- Raw database JSON containing UUIDs, audit metadata (`created_at`,
  `updated_at`, `version`), or agent-irrelevant fields MUST NOT be injected
  into prompts.
- The MCP Server MUST format all artifacts in TOON (Token Optimized Object
  Notation): dense Markdown, flat semantic lists, no audit metadata, no
  internal IDs before returning to any agent.
- System prompts MUST stay below 2,000 tokens per sub-agent call. Injected
  context (GI, ADRs, etc.) MUST NOT exceed 4,000 tokens per call.
- Artifacts that do not change between rounds of the same graph (e.g., GLOBAL
  ADRs in Grafo 0) MUST be cached in graph state and NOT re-fetched from MCP
  in each node.

### V. Desacoplamiento y Enjambres (Swarm Architecture)

Each graph is an independent processing unit. Parallelism MUST use the
LangGraph `Send` API.

- Each Graph (0–4) MUST operate as an independent process with its own
  `StateGraph` and `TypedDict` state definition.
- Inter-graph communication MUST happen only via state transitions through the
  API (`POST /internal/features/{fid}/estado`). Direct graph-to-graph
  invocations are prohibited.
- Parallel sub-agents MUST be instantiated using LangGraph's `Send` API.
  Sequential workers (e.g., Sub Planificador in Grafo 3) run before fan-out.
- The `Sub Crítico` node MUST receive all parallel worker outputs and holds
  veto power to redirect specific workers before any `interrupt()` is emitted.

### VI. Observabilidad y Transparencia en Vivo

The user MUST never face a static loading screen. All graph progress MUST be
streamed in real time.

- All graphs MUST emit progress via `astream_events(version="v2")`.
- The API Backend MUST relay graph events to the Portal via SSE at
  `GET /features/{fid}/stream`.
- The Angular Portal MUST multiplex SSE events, showing each sub-agent's
  active panel. Reconnection MUST be handled automatically via `EventSource`.
- SSE events MUST follow the granularity taxonomy:
  `NODO_INICIADO`, `NODO_COMPLETADO`, `HERRAMIENTA_LLAMADA`,
  `HERRAMIENTA_RESULTADO`, `TOKEN_LLM`, `INTERRUPT_PENDIENTE`,
  `ERROR_RECUPERABLE`, `ERROR_FATAL`.

### VII. Lenguaje Ubicuo del Dominio (Español)

All domain concepts MUST be in Spanish. Infrastructure identifiers MUST be in
English. The two layers MUST never be mixed within the same namespace.

- **Spanish** (domain layer): entities (`Feature`, `HistoriaUsuario`,
  `PlanDesarrollo`), states (`BORRADOR`, `ELICITANDO`, `CON_PRD`), roles
  (`PO`, `LT`), business fields (`titulo`, `descripcion_funcional`,
  `criterios_aceptacion`), enums (`EstadoFlujoFeature`, `TipoADR`, `TipoNFR`).
- **English** (infrastructure layer): framework variables (`thread_id`,
  `AuthDependency`), infrastructure class names (`BaseRepository`,
  `AsyncSessionLocal`), decorators and generic utilities.
- LangGraph node names MUST be in Spanish for domain coherence
  (`"orquestador"`, `"sub_funcional"`, not `"orchestrator"`).

## Technical Architecture & Patterns

**Angular Portal (v20+):**

- All components MUST be standalone; `standalone: true` MUST NOT be declared
  explicitly (it is the default in v20+).
- State MUST use Signals: `signal()` (mutable private), `computed()` (derived,
  lazy), `linkedSignal()` (source-dependent reset), `effect()` (side effects).
  `mutate()` is PROHIBITED; use `update()` or `set()`.
- Templates MUST use native control flow syntax: `@if`, `@for`, `@switch`.
  `*ngIf` and `*ngFor` are PROHIBITED.
- Dependency injection MUST use `inject()`. Constructor injection is PROHIBITED.
- Routes MUST use `loadComponent` lazy loading with `estadoGuard` where needed.
- All components MUST use `ChangeDetectionStrategy.OnPush`.
- Inputs/outputs MUST use signal-based `input.required<T>()` / `output<T>()`.

**FastAPI Backend:**

- Routers MUST use `APIRouter` with prefix, tags, and auth dependency applied
  at router level.
- DB access MUST use SQLAlchemy 2.0 async syntax (`Mapped`, `mapped_column`).
- The state machine MUST be enforced in `core/machine_estado.py`; invalid
  transitions return HTTP 422.
- The `BaseRepository[M]` pattern with `upsert` as the primary write method
  MUST be used for all domain repositories.
- Configuration MUST use `pydantic-settings` loaded from environment variables.

**LangGraph Graphs:**

- Graph state MUST be a `TypedDict`. Parallel worker results MUST use
  `Annotated[list, operator.add]` reducer to prevent last-writer-wins bugs.
- Worker nodes MUST be created via `WorkerFactory`. Prompts MUST be built via
  `PromptBuilder` using TOON-formatted context only.
- All graphs with HITL MUST compile with `AsyncPostgresSaver`; `thread_id`
  equals the Feature UUID.
- Error handling MUST follow the 4-tier strategy:
  1. Retry (`RetryPolicy(max_attempts=3)`)
  2. LLM self-correction (`ToolNode(handle_tool_errors=True)`)
  3. Human interrupt (`interrupt({"error": msg})`)
  4. Fatal escalation (raise → API marks feature as `ERROR_GRAFO`)

**MCP Server (FastMCP):**

- Middleware pipeline MUST include `ACLMiddleware`, `TOONFormatterMiddleware`,
  and `AuditMiddleware` in that order.
- All writes MUST pass ACL validation per the graph origin matrix in
  `AGENTS.md`. Unauthorized writes MUST raise `ToolError` with ACL message.
- All Tool responses MUST be TOON-formatted strings; raw JSON with UUIDs is
  PROHIBITED.
- ADR of type `FORMAL` MUST require ≥ 2 alternatives with explicit tradeoffs.

**DDD & Clean Architecture:**

- Domain entities MUST have zero framework dependencies (no FastAPI,
  SQLAlchemy, or LangGraph imports at the entity layer).
- Dependency Rule MUST point inward: Frameworks → Interface Adapters →
  Use Cases → Entities.
- Aggregate roots: `Feature`, `Proyecto`, `PlanDesarrollo`.
- The MCP Server acts as the Anti-Corruption Layer between the two bounded
  contexts (Canal de la Aplicación / Canal del Agente).

## Quality, Security & Operational Standards

**Testing Pyramid (non-negotiable proportions):**

- 70% unit tests (pytest, Jest/Jasmine) — pure, isolated, fast.
- 25% integration tests (FastAPI TestClient, LangGraph `InMemorySaver`,
  Angular TestBed).
- 5% E2E tests (Cypress/Playwright) — complete user flows only.
- LangGraph tests MUST use `InMemorySaver`; never the real PostgreSQL
  checkpointer.
- MCP tests MUST use `MCPTestClient` and cover the full ACL matrix per graph.
- Tests MUST NOT call real LLM APIs or production databases.

**Security:**

- Two JWT token types: `USUARIO` (PO/LT) and `SERVICIO` (graph → internal
  API). Service tokens MUST NOT access user-facing endpoints.
- MCP Server MUST operate on a private Docker network only; MUST NOT be
  publicly exposed.
- Secrets MUST be loaded from environment variables via `pydantic-settings`.
  `.env` MUST NOT be committed. `DATABASE_URL` MUST NOT appear in logs.
- `SERVICE_TOKEN` MUST be rotated on every production deployment.
- RBAC: PO creates features, closes elicitation, approves HUs; LT initiates
  technical definition, approves DSR checklist, reviews PRDs.

**Performance & Scalability:**

- Parallel workers via `Send` API achieve `max(latency_worker_i)`, not `sum`.
- SSE token streaming target: < 100 ms to first token.
- DB connection pool: `pool_size=20`, `max_overflow=40`, `pool_recycle=3600`.
- Required DB indexes: `features(estado)`, `features(proyecto_id, estado)`,
  `adrs(alcance, estado)`, `adrs(feature_id)`, `historias_usuario(feature_id)`,
  `langgraph_checkpoints(thread_id, checkpoint_ns)`.

**CI/CD (GitHub Actions):**

- All PRs MUST pass: `pytest`, `ng test`, `ruff check`, `mypy --strict`,
  `ng lint`, `ng build --configuration=production`.
- Integration tests MUST run via `docker compose up --build`.
- PR checklist MUST verify: Two-Channel Rule compliance, state transition
  tests, MCP ACL tests, no raw JSON in prompts, idempotent pre-HITL writes.

**Observability:**

- All logs MUST be structured JSON via `structlog`, bound with `feature_id`,
  graph name, and node name.
- Required metrics: `grafo.duracion_segundos`, `grafo.tokens_total`,
  `feature.transicion`, `mcp.tool.latencia_ms`,
  `hitl.tiempo_respuesta_humano`, `sse.conexiones_activas`.
- Health endpoints: `GET /health` (liveness) and `GET /ready` (readiness with
  DB connectivity check) are MANDATORY.

**Prohibited Anti-Patterns (MUST be rejected in any PR review):**

| ID    | Anti-Pattern                                          | Violated Principle |
|-------|-------------------------------------------------------|--------------------|
| AP-01 | Portal calls MCP Server directly                      | Art. 1.1           |
| AP-02 | Graph calls API Backend directly                      | Art. 1.2           |
| AP-03 | Graph executes raw SQL                                | Art. 1.2           |
| AP-04 | Two graphs invoke each other directly                 | Art. 5.1           |
| AP-05 | Raw DB JSON injected into prompts                     | Art. 4.1           |
| AP-06 | LLM delegated with business rule validation           | Art. 3.2           |
| AP-07 | Non-idempotent `insert` before `interrupt()`          | Art. 2.5           |
| AP-08 | Missing `Annotated[list, operator.add]` for parallel worker results | Art. 5.3 |
| AP-09 | `BehaviorSubject`/`Observable` for local Angular state | Art. 8.1          |
| AP-10 | `*ngIf` / `*ngFor` in Angular templates               | Art. 8.1           |
| AP-11 | Constructor injection in Angular components            | Art. 8.1           |
| AP-12 | Components without `OnPush` change detection           | Art. 8.1           |
| AP-13 | Hardcoded secrets or API keys in code                  | Art. 13            |
| AP-14 | Exposing `/internal` endpoint without service token    | Art. 13            |
| AP-15 | Logging user data (emails, feature descriptions)       | Art. 13            |
| AP-16 | Tests with execution-order dependencies                | Art. 14            |
| AP-17 | Tests calling real LLM APIs or production databases    | Art. 14            |

## Governance

This constitution is the **absolute source of truth** for BotSquad Studio.
All technical decisions, PRs, and code reviews MUST be evaluated against it.
The full extended reference is `CONSTITUCION.md` in the repository root.

**Amendment procedure:**

1. Identify the article(s) affected by the proposed change.
2. Determine version bump type:
   - **MAJOR** — removes or redefines an existing principle.
   - **MINOR** — adds a principle, section, or materially expands guidance.
   - **PATCH** — clarifies wording, fixes typos, or makes non-semantic refinements.
3. Update `LAST_AMENDED_DATE` to the ISO date of the change (YYYY-MM-DD).
4. Update `CONSTITUCION.md` (extended source) and this file in the same commit.
5. Propagate changes to dependent templates if the amendment affects:
   - Constitution Check gates in `.specify/templates/plan-template.md`
   - Scope/requirement constraints in `.specify/templates/spec-template.md`
   - Task categories in `.specify/templates/tasks-template.md`

**Compliance review:**

- Every PR MUST verify compliance with Core Principles I–VII and the
  Anti-Patterns table before merge.
- Every plan (`plan.md`) MUST include a `Constitution Check` gate that passes
  before Phase 0 research begins.
- Any deviation from a principle MUST explicitly reference the article number,
  justify the exception, and be approved by the LT.
- `EstadoFlujoFeature` transitions MUST have corresponding integration tests.

**Version**: 1.0.0 | **Ratified**: TODO(RATIFICATION_DATE): Exact ratification date unknown — check project inception records or first git commit | **Last Amended**: 2026-04-21

---

## Documented Deviations

This section records approved deviations from constitution principles. Each deviation requires explicit LT approval and must be re-evaluated at each major version bump.

### DEV-01 — SQLAlchemy ORM Models as Domain Entities (Art. DDD)

**Principle affected**: DDD & Clean Architecture — "Domain entities MUST have zero framework dependencies (no FastAPI, SQLAlchemy, or LangGraph imports at the entity layer)."

**Deviation**: `shared_core/models/` uses SQLAlchemy 2.0 `Mapped`/`mapped_column` ORM classes as the canonical domain entity definition. No separate pure-entity layer exists.

**Justification**:
- SQLAlchemy 2.0's `Mapped` type annotations are dataclass-compatible and declarative, making them a pragmatic entity representation in a Python monorepo.
- The Anti-Corruption Layer boundary between the two bounded contexts (Canal de la Aplicación / Canal del Agente) is enforced via the MCP Server ACL governance layer — not via entity-layer purity.
- Introducing a separate `domain/` entity layer would add 2× the entity definitions with no behavioral benefit at this project scale.

**Conditions for re-evaluation**:
- If a graph or sub-agent begins importing `shared_core.models` directly (bypassing the MCP ACL), this deviation must be revoked and a pure entity layer added.
- If a second bounded context requires entity semantics divergent from the DB schema.

**Approved by**: LT (recorded in `plan.md` Constitution Check)
**Date**: 2026-04-21
