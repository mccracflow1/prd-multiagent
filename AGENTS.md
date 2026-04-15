# AGENTS.md — botsquad-studio

> Architecture fully defined in `docs/` as Mermaid diagrams. Mockup complete in `frontend.pen` (13 screens S0–S12). No backend code yet. Update this file as each layer is built.

---

## Installed agent skills

These skills are active globally and provide specialized context for this project. Use them by referencing their domain expertise when building each layer of the system.

### When to use these skills

**During Portal (Angular) development:**
- Use **Angular skills** when building components, services, routing, forms, DI, HTTP clients
- Use **UI/UX skills** when working with `frontend.pen` mockup, implementing screen designs, user flows
- Use **Design System skills** when creating reusable components, defining design tokens, building component libraries
- Use **Accessibility skills** when implementing WCAG compliance, ARIA attributes, keyboard navigation, screen reader support
- Use **CSS skills** when implementing layouts, responsive breakpoints, theming

**During API Backend (FastAPI) development:**
- Use **FastAPI skills** when building routers, endpoints, background tasks, dependency injection
- Use **Python skills** when writing business logic, performance optimization, testing patterns

**During LangGraph/LangChain (Agent Graphs) development:**
- Use **LangGraph skills** when implementing graph orchestration, HITL interrupts, persistence with PostgreSQL checkpointer
- Use **LangChain skills** when building sub-agents, tool calling, prompt engineering, memory management

**During MCP Server development:**
- Use **Python MCP skills** when implementing MCP tools, ACL governance, SSE event emission

---

### Installed skills by domain

| Domain | Skill | When to use |
|---|---|---|
| **Pencil/Penpot (.pen)** | | |
| UI/UX Design | `github/awesome-copilot@penpot-uiux-design` | Working with `frontend.pen` mockup; reading/updating screen designs |
| **Angular (Portal Frontend)** | | |
| Architecture | `jeffallan/claude-skills@angular-architect` | Portal architecture decisions, module structure |
| Best Practices | `alfredoperez/angular-best-practices@angular-best-practices` | Code quality, patterns, conventions |
| Components | `analogjs/angular-skills@angular-component` | Building standalone components, lifecycle hooks |
| Signals | `analogjs/angular-skills@angular-signals` | Reactive state management with signals |
| Forms | `analogjs/angular-skills@angular-forms` | Template-driven & reactive forms, validations |
| Routing | `analogjs/angular-skills@angular-routing` | Router config, lazy loading, guards, resolvers |
| HTTP | `analogjs/angular-skills@angular-http` | API calls, interceptors, error handling |
| DI | `analogjs/angular-skills@angular-di` | Dependency injection, providers, injection tokens |
| **Python (API Backend & Graphs)** | | |
| Best Practices | `0xbigboss/claude-code@python-best-practices` | Code quality, typing, patterns |
| Performance | `wshobson/agents@python-performance-optimization` | Profiling, optimization, async patterns |
| Testing | `wshobson/agents@python-testing-patterns` | Unit tests, integration tests, fixtures, mocking |
| **LangChain & LangGraph (Agent Graphs)** | | |
| LangChain Fundamentals | `langchain-ai/langchain-skills@langchain-fundamentals` | Core LangChain patterns, chains, agents |
| LangChain Templates | `davila7/claude-code-templates@langchain` | Pre-built patterns, common workflows |
| LangGraph Fundamentals | `langchain-ai/langchain-skills@langgraph-fundamentals` | Graph orchestration, nodes, edges, state |
| LangGraph HITL | `langchain-ai/langchain-skills@langgraph-human-in-the-loop` | HITL interrupts, `Command(resume=...)`, SSE integration |
| LangGraph Persistence | `langchain-ai/langchain-skills@langgraph-persistence` | PostgreSQL checkpointer, `thread_id`, state recovery |
| Deep Agents Memory | `langchain-ai/langchain-skills@deep-agents-memory` | Agent memory layer, context management |
| LangGraph Patterns | `sickn33/antigravity-awesome-skills@langgraph` | Advanced patterns, multi-agent systems |
| LangGraph Templates | `davila7/claude-code-templates@langgraph` | Pre-built graph templates |
| **FastAPI (API Backend)** | | |
| Official | `fastapi/fastapi@fastapi` | Core FastAPI patterns, official docs reference |
| Expert | `jezweb/claude-skills@fastapi` | Advanced patterns, best practices |
| Templates | `wshobson/agents@fastapi-templates` | Project templates, boilerplate generation |
| **MCP Server (Agent Memory)** | | |
| MCP Generator | `github/awesome-copilot@python-mcp-server-generator` | Generating MCP servers, tool definitions, SSE endpoints |
| **UI/UX Design** | | |
| UI/UX Pro Max | `kimny1143/claude-code-template@ui-ux-pro-max` | Advanced UI/UX patterns, interaction design |
| User Interface Wiki | `raphaelsalaja/userinterface-wiki@userinterface-wiki` | UI best practices, component patterns |
| **Design Systems** | | |
| Extract Design System | `arvindrk/extract-design-system@extract-design-system` | Analyzing and documenting existing design systems |
| Tailwind Design System | `wshobson/agents@tailwind-design-system` | Building design systems with Tailwind CSS |
| Design System Patterns | `wshobson/agents@design-system-patterns` | Reusable component patterns, token management |
| **Accessibility (a11y)** | | |
| Web Accessibility | `addyosmani/web-quality-skills@accessibility` | WCAG compliance, ARIA, semantic HTML |
| Fixing Accessibility | `ibelick/ui-skills@fixing-accessibility` | Diagnosing and fixing a11y issues |
| **CSS & Responsive Design** | | |
| CSS Architecture | `aj-geddes/useful-ai-prompts@css-architecture` | CSS organization, naming conventions, scalability |
| CSS Styling Expert | `cin12211/orca-q@css-styling-expert` | Advanced CSS techniques, animations, layouts |
| Responsive Design | `manutej/luxor-claude-marketplace@responsive-design` | Mobile-first design, breakpoints, fluid layouts |

---

## Tech stack

| Layer | Technology |
|---|---|
| Portal (frontend) | Angular |
| API Backend | FastAPI (Python) |
| Agent graphs | LangGraph (Python) with PostgreSQL checkpointer |
| Agent framework | LangChain (Python) |
| Agent memory layer | MCP Server (Python) |
| Database | PostgreSQL (via SQLAlchemy) |
| Real-time transport | SSE (relay via API Backend) |
| Styling | CSS (architecture + responsive) |

---

## Inviolable architectural rules

**Two channels to PostgreSQL — never cross them.**

| Channel | Who uses it | What goes through it |
|---|---|---|
| Application | Frontend ↔ API Backend | Domain CRUD, state transitions |
| Agent | LangGraph / Sub-agents ↔ MCP Server | Agent memory, GI drafts, ADRs, NFRs, HUs, PRDs, session context |

- **Agents never call the API or query SQL directly.** All agent persistence goes through governed MCP tools.
- **The frontend never calls MCP.** State transitions are always a `PATCH` to the API backend.
- Graphs are launched as FastAPI BackgroundTasks by the API. Graph resumption after HITL is via LangGraph `ainvoke` with `Command(resume=...)` and `thread_id`.
- Internal state transitions (Grafo 0 → ELICITANDO, Grafo 2 → GI_FINAL_PENDIENTE) are signaled via HTTP POST to `/internal/features/{fid}/estado` with service token.

---

## Domain language

All domain entities, field names, and states are in **Spanish**. Follow this in code.

---

## Artefact flow (confirmed)

```
Idea (PO) → Diagnóstico + Comprensión (Grafo 0) → GI Borrador (Grafo 1) → GI Final (Grafo 2) → HUs (Grafo 3) → PRDs (Grafo 4)
```

- The **GI (General de Ingeniería)** is the central specification artefact — equivalent to the PRD técnico in BotSquad SDD v1.2.
- The **PRDs** generated in Grafo 4 are the implementation-ready specs per HU batch — equivalent to `spec.md` in Spectra.
- The **LT (Líder Técnico)** is the Lead Orchestrator for this system. LT = LO. Same person, same role.
- **Fast Lane is out of scope** for this portal.

---

## Feature state machine (`EstadoFlujoFeature`)

```
BORRADOR → DIAGNOSTICANDO → ELICITANDO → ELICITACION_COMPLETADA → GI_BORRADOR
  → DEFINIENDO_REQ_TECNICOS → GI_FINAL_PENDIENTE → REQ_TECNICOS_APROBADOS
  → GENERANDO_HU → HU_APROBADAS → LISTA_PARA_DESARROLLO
```

| State | Trigger | HITL actor | Graph fired |
|---|---|---|---|
| `BORRADOR` | PO creates feature | — | — |
| `DIAGNOSTICANDO` | PO confirms feature created | PO | Grafo 0 (diagnóstico + comprensión) |
| `ELICITANDO` | Grafo 0 signals via HTTP call to API (service token) | — (auto) | Grafo 1 (elicitation loop) |
| `ELICITACION_COMPLETADA` | PO closes elicitation session | PO | — |
| `GI_BORRADOR` | Auto-advance on session close + giArtefactoId | — | — |
| `DEFINIENDO_REQ_TECNICOS` | LT starts technical definition | LT | Grafo 2 |
| `GI_FINAL_PENDIENTE` | Triggered by Grafo 2 itself via HTTP call to API (service token, not by human) | — | — |
| `REQ_TECNICOS_APROBADOS` | LT completes **DSR checklist** (6 items, blocking) | LT | — |
| `GENERANDO_HU` | PO button | PO | Grafo 3 |
| `HU_APROBADAS` | PO approves all HUs | PO | Grafo 4 (N times) |
| `LISTA_PARA_DESARROLLO` | LT triggers when all HUs have `CON_PRD` | LT | — |

### DSR checklist (blocks `GI_FINAL_PENDIENTE → REQ_TECNICOS_APROBADOS`)

All 6 items must be green. The portal returns HTTP 422 with the failing item if any is false.

1. GI Final complete with NFRs with numeric values (p95, uptime %, TPS, security)
2. ADRs approved with explicit tradeoffs (minimum 2 alternatives per ADR)
3. ComponentesTécnicos defined with responsibilities
4. No TBDs without owner and deadline
5. Elicitation session formally closed
6. Sub Crítico of Grafo 2 approved closure

API: `PATCH /features/{id}/estado` with body `{ estado: "REQ_TECNICOS_APROBADOS", dsr_checklist: { gi_final_con_nfrs_numericos: bool, adrs_con_tradeoffs: bool, componentes_con_responsabilidades: bool, sin_tbds_sin_responsable: bool, sesion_elicitacion_cerrada: bool, sub_critico_grafo2_aprobo: bool } }`

---

## Grafo 0 — Diagnóstico y Comprensión

State: `DIAGNOSTICANDO`. HITL actor: PO. Single actor: Orchestrator only (no parallel workers).
Output: `ArtefactoMemoriaAgente { DIAGNOSTICO }` + `ArtefactoMemoriaAgente { COMPRENSION }` in MCP.
On completion, signals `PATCH ELICITANDO` via HTTP call to API with service token — no human triggers this.

**ADR — read only:** At startup, the Orchestrator queries ADRs (`alcance = GLOBAL` or `PROYECTO`, `estado IN (APROBADO, VIGENTE)`). This provides context about existing company standards when diagnosing whether the idea contradicts prior decisions. Grafo 0 does **not** write ADRs.

### Fase 0 — Diagnóstico
- Orchestrator reads idea (nombre + descripción) via MCP Tool Contexto
- Loads ADRs GLOBAL + PROYECTO via Tool ADR for informed diagnosis
- Generates diagnosis: gaps, implicit assumptions, contradictions, ambiguous scope — including conflicts with existing ADRs
- HITL interrupt (SSE): PO confirms or corrects diagnosis

### Fase 1 — Comprensión y validación
- Orchestrator presents complete feature understanding: what is being built, business objective, value delivered, scope, known dependencies
- HITL interrupt (SSE): PO approves comprehension
- On approval: graph signals `PATCH ELICITANDO` via HTTP call to API → Grafo 1 fires

---

## Grafo 1 — Elicitación (Phase 1)

State: `ELICITANDO`. Starts after Grafo 0 is complete. Reads `DIAGNOSTICO` + `COMPRENSION` from MCP directly — no Fase 0/1 in this graph.

**ADR — read only:** At startup, the Orchestrator loads ADRs (`alcance IN (GLOBAL, PROYECTO, FEATURE)`, `estado IN (APROBADO, VIGENTE)`). Each worker filters by its `capa` before acting. If a relevant ADR already covers a decision, the worker applies it without generating a HITL question. Grafo 1 does **not** write ADRs. Sub Crítico validates that any omitted question is correctly justified by an existing ADR — not silencing a genuine gap.

### Elicitation loop

HITL actor: PO. Output: `SesionElicitacion`, `TandaPreguntas`, `RespuestaHumano`.

| Sub-agent | Exclusive actionable |
|---|---|
| Sub Funcional | Business rules, use cases, acceptance criteria, functional ambiguities |
| Sub UX | Screen flows, error/loading/empty states, interactions, accessibility |
| Sub Datos | New/modified entities, data ownership, lifecycle, what is stored and for how long |
| Sub Impacto | Affected features and modules, regression surface |
| Sub Legal | Privacy, consent, retention, audit, applicable regulations |
| Sub PO | Coherence with product vision, priority, MVP proposal, scope: feature vs epic |
| Sub Contexto | External dependencies, integrations, end-to-end flows, edge cases |
| **Sub Crítico** | Completeness check after every round; blocks closure while open items exist; validates ADR-suppressed questions are justified |

---

## Grafo 2 — Definición Técnica (Phase 2)

HITL actor: LT. Two interrupt points: question loop + final GI revision before DSR. Output: GI Final (including **NFRs with numeric values**), `ComponenteTecnico`, `Tecnologia`, `ADR`.

**ADR — read and write:** At startup, the Orchestrator loads ADRs (all scopes: `GLOBAL`, `PROYECTO`, `FEATURE`; `estado IN (APROBADO, VIGENTE)`). Each worker filters by its `capa` before acting and applies covered decisions without asking. Sub Arquitecto writes `FORMAL` ADRs (minimum 2 alternatives + explicit tradeoffs). All other specialized workers can write `DECISION_IMPLEMENTACION` ADRs. Sub Crítico verifies every `FORMAL` ADR has the required tradeoffs and that omitted questions are correctly justified by existing ADRs.

| Sub-agent | Exclusive actionable |
|---|---|
| Sub Arquitecto | Components, patterns, technologies, ADRs with explicit tradeoffs, **NFRs with numeric values (p95 latency, uptime %, TPS, security thresholds)** |
| Sub Funcional | Verify no business rule regressions; all ACs still covered |
| Sub Datos | Schema changes, migration scripts, compatibility, indexes, query patterns |
| Sub Integraciones | API/event contracts, message schemas, backward compatibility |
| Sub Performance | Load estimates, cache strategy, slow queries, bottlenecks |
| Sub DevOps | Deploy impact, infra changes, env vars, scalability, rollback plan |
| Sub Riesgos | Security implications, failure modes, testability, observability, SLOs |
| Sub Deuda | Design shortcuts, pending refactoring, urgency of introduced debt |
| **Sub Crítico** | GI completeness: every component justified, every ADR with tradeoffs, NFRs have numeric values, no undefined interfaces, no TBD without owner |

### GI Final required sections
1. Descripción funcional
2. Componentes técnicos (with responsibilities)
3. ADRs (minimum 2 alternatives + tradeoffs per ADR)
4. **NFRs** — numeric values required: `{ metrica, valor, unidad, tipo }` (latency/availability/security/throughput)

---

## Grafo 3 — Generación HU (Phase 3)

HITL actor: PO. Two interrupt points: plan approval + iterative HU review. Output: `PlanDesarrollo`, `HistoriaUsuario[]` in JSON **with Gherkin acceptance criteria**.

**ADR — read and write:** At startup, the Orchestrator loads ADRs (all scopes, filtered by each worker's `capa`). Workers apply covered decisions without asking. Any specialized sub-agent can write `DECISION_IMPLEMENTACION` ADRs. Sub Crítico validates that any omitted question is correctly justified by an existing ADR — not silencing a genuine gap.

**Key difference from Phases 1 & 2:** Sub Planificador runs first sequentially; PO approves the plan before workers generate stories.

| Sub-agent | Exclusive actionable |
|---|---|
| **Sub Planificador** *(sequential, before workers)* | Decomposes GI into functional goals and dev components; plan shown to PO for approval |
| Sub Dev Backend | Stories for API endpoints, business logic, data access, integrations |
| Sub Dev Frontend | Stories for UI components, navigation flows, state management, user interactions |
| Sub QA | Stories for test scenarios, edge cases; **generates Gherkin acceptance criteria (minimum 3 per HU: happy path + error + business rule)** |
| Sub UX | Stories for usability, accessibility, error/loading/empty states |
| Sub Seguridad | Stories for auth, authorization, security validations, encryption |
| Sub DevOps | Stories for CI/CD pipelines, infra configuration, monitoring, alerts |
| Sub Datos | Stories for DB migrations, schema initialization, data validation, seeds |
| **Sub Crítico** | Full GI coverage: every GI requirement has ≥1 story, no duplicates, correct HU format, **every HU has ≥3 Gherkin criteria (happy path + error + business rule)**, all ACs verifiable |

### HU Gherkin requirement
Each `HistoriaUsuario` must contain `criteriosAceptacion: CriterioGherkin[]` with minimum 3 scenarios:
- `EXITOSO` — happy path: `dado`, `cuando`, `entonces`
- `ERROR` — error scenario: `dado`, `cuando`, `entonces`
- `REGLA_NEGOCIO` — business rule: `dado`, `cuando`, `entonces`

**HU iteration loop:** PO marks each story `APROBADA` or `EN_ITERACION` with a comment. Only workers owning marked stories re-run. Loop continues until all stories are `APROBADA`.

---

## Grafo 4 — Generación PRD (Phase 4)

HITL actor: LT. **Invocable N times per feature** (LT selects 1+ HUs per invocation). One interrupt: LT reviews Markdown PRD. Output: `PRD` in Markdown saved to MCP; covered HUs transition to `CON_PRD`.

**ADR — read and write:** At startup, loads ADRs (all scopes, all layers). Workers apply covered decisions without asking. Sub Consistencia also checks PRD content against existing ADRs to detect contradictions, not just PRD-vs-PRD conflicts. Sub Redactor ensures consistent terminology aligned with active ADRs. Any specialized sub-agent can write `DECISION_IMPLEMENTACION` ADRs. Sub Crítico blocks if a PRD section contradicts an ADR without explicit justification.

**LT has three feedback routes:**
- **Approve**: PRD saved; covered HUs → `CON_PRD`.
- **Revision puntual**: per-section comments; only owning workers re-run.
- **Reconstruir**: general notes; all workers regenerate from scratch.

| Sub-agent | Exclusive actionable |
|---|---|
| Sub Arquitecto | Architectural consistency, integration points, applicable design patterns |
| Sub Backend | API spec (endpoints, schemas, errors), business logic detail, edge cases |
| Sub Frontend | Component spec, screen flows, state management, props/events |
| Sub QA | Acceptance criteria per HU (Gherkin), test scenarios, verifiable Definition of Done |
| Sub UX | Step-by-step user flows, wireframe descriptions, all UI states |
| Sub Datos | Schema changes, migration scripts, validations, integrity constraints |
| Sub Seguridad | Auth/authz rules per resource, input validation, sensitive data handling |
| **Sub Consistencia** *(parallel with workers)* | Reads all existing PRDs and all HUs; detects duplications, contract contradictions, boundary overlaps; produces conflict map |
| **Sub Crítico** | Zero TBD, zero ambiguity, zero undefined interfaces; verifies all conflicts resolved or explicitly excluded |
| **Sub Redactor** *(sequential, final pass)* | Coherence across sections, precise language, consistent terminology, well-structured Markdown |

---

## Core domain entities

See `docs/dominio/modelo-dominio.mmd` for the full model. Key relationships:

```
Proyecto (1) → (*) Feature
Proyecto (0..1) → (*) ADR  [alcance PROYECTO o GLOBAL]    ← updated
Feature → EstadoFlujoFeature (enum)
Feature (1) → (*) SesionElicitacion → (*) TandaPreguntas → (0..1) RespuestaHumano
Feature (1) → (*) ComponenteTecnico → (*) Tecnologia
Feature (0..1) → (*) ADR  [alcance FEATURE]               ← updated
Feature (1) → (*) NFR
Feature (1) → (0..1) PlanDesarrollo → (*) HistoriaUsuario → (*) CriterioGherkin
Feature (1) ..> (*) ArtefactoMemoriaAgente  [via MCP only]
```

### New entities (added in last architecture pass)

**NFR** — Non-Functional Requirement
```
id, featureId, metrica, valor, unidad, tipo (LATENCIA | DISPONIBILIDAD | SEGURIDAD | THROUGHPUT)
```
Generated by Sub Arquitecto in Grafo 2. Required in GI Final. Exposed in `GET /features/{id}/gi` response.

**CriterioGherkin** — Acceptance criterion per HU
```
id, huId, escenario (EXITOSO | ERROR | REGLA_NEGOCIO), dado, cuando, entonces
```
Generated by Sub QA in Grafo 3. Required: minimum 3 per HU. Stored in MCP as part of HU JSON payload.

**ADR (updated) — Biblioteca de Decisiones multi-alcance**

ADRs are no longer exclusive to Grafo 2. Any specialized sub-agent in Grafos 2, 3, and 4 can record decisions. All graphs (0–4) read ADRs at the start of each round to reduce HITL questions and enforce company standards.

```
id
featureId    (nullable — null if alcance = PROYECTO or GLOBAL)
proyectoId   (nullable — null if alcance = GLOBAL)
titulo
contexto
alternativas (required if tipoADR = FORMAL; optional if DECISION_IMPLEMENTACION)
decisionElegida
consecuencias
tipoADR      (FORMAL | DECISION_IMPLEMENTACION)
alcance      (GLOBAL | PROYECTO | FEATURE)
capa         (FRONTEND | BACKEND | BFF | MCP | INFRA | BASE_DE_DATOS | INTEGRACIONES | TRANSVERSAL)
grafoOrigen  (GRAFO_0 .. GRAFO_4)
subagente    (name of the sub-agent that created it)
estado       (BORRADOR | APROBADO | VIGENTE | OBSOLETO)
creadoEn
```

**ADR types:**
- `FORMAL` — full ADR with minimum 2 alternatives and explicit tradeoffs. Created exclusively by Sub Arquitecto in Grafo 2. Required for DSR checklist item 2.
- `DECISION_IMPLEMENTACION` — lighter decision captured during execution. Created by any specialized sub-agent in Grafos 2, 3, and 4. No minimum alternatives required.

**ADR scope:**
- `GLOBAL` — company-wide standard. No `featureId` or `proyectoId`. Applies to all projects.
- `PROYECTO` — project-level decision. Has `proyectoId`, no `featureId`. Applies to all features in the project.
- `FEATURE` — decision specific to one feature. Has both `featureId` and `proyectoId`.

**ADR layer tags (`capa`)** — determines which sub-agents query each ADR:
- `FRONTEND` → Sub UX, Sub Dev Frontend, Sub Frontend (PRD)
- `BACKEND` → Sub Arquitecto, Sub Dev Backend, Sub Datos, Sub Integraciones, Sub Performance, Sub Riesgos
- `BFF` → Sub Dev Frontend, Sub Integraciones, Sub Contexto
- `MCP` → Sub Arquitecto
- `INFRA` → Sub DevOps, Sub Performance, Sub Riesgos
- `BASE_DE_DATOS` → Sub Datos, Sub Dev Backend, Sub Performance
- `INTEGRACIONES` → Sub Integraciones, Sub Contexto, Sub Dev Backend
- `TRANSVERSAL` → Sub Funcional, Sub Legal, Sub PO, Sub Seguridad, Sub QA, Sub Impacto, Sub Riesgos, Sub Deuda

**ADR promotion:** The LT can promote a `FEATURE`-scoped ADR to `PROYECTO` or `GLOBAL` via `PATCH /adrs/{id}` from the portal. This converts a one-off decision into a reusable company standard.

**Rule — ADR suppresses HITL:** If a relevant ADR with `estado IN (APROBADO, VIGENTE)` already covers a decision, the sub-agent must apply it without asking. It must **not** silence a genuine gap by misapplying an ADR — Sub Crítico validates this.

---

## MCP Server responsibilities

Single agent memory layer. Must provide governed tools for:
- **Tool ADR** — Read ADRs by scope (GLOBAL + PROYECTO + FEATURE) and layer tag (`capa`); write new ADRs (FORMAL or DECISION_IMPLEMENTACION); all graphs read, Grafos 2/3/4 write
- Read GI (draft and final) — response includes `nfrs[]`
- Write GI draft, components, ADRs, **NFRs**
- Read/write plan de desarrollo and HU JSON — HU payload includes `criteriosAceptacion: CriterioGherkin[]`
- Read/write PRD Markdown and version history
- Read/write session context and `ArtefactoMemoriaAgente`
- Read/write diagnosis and feature comprehension artefacts (Grafo 0 — `SE_DIAG`, `SE_COMP`)
- Read/write HITL interrupts (`InterruptHITL`) — emits SSE to portal on each new pending interrupt
- ACL, auditing, and versioning on all writes

**Gobierno ACL matrix** — each graph type can only write specific `tipoArtefacto` values:
- Grafo 0: `SE_DIAG`, `SE_COMP`, `InterruptHITL` (tipos: `DIAGNOSTICO_REVISION`, `COMPRENSION_REVISION`) — **READ ADR only**
- Grafo 1: `GI_BORRADOR`, `SESION_ELICITACION`, `InterruptHITL` (tipo: `TANDA_PREGUNTAS`) — **READ ADR only**
- Grafo 2: `GI_FINAL`, `COMPONENTE_TECNICO`, `ADR` (FORMAL + DECISION_IMPLEMENTACION), `NFR`, `InterruptHITL`
- Grafo 3: `PLAN_DESARROLLO`, `HISTORIA_USUARIO` (with `criteriosAceptacion`), `ADR` (DECISION_IMPLEMENTACION only), `InterruptHITL`
- Grafo 4: `PRD`, `ADR` (DECISION_IMPLEMENTACION only), `InterruptHITL`

---

## Real-time transport

Portal ↔ LangGraph graphs communicate via **SSE relay through API Backend** — not plain HTTP polling.

- MCP Server emits SSE events when a graph writes a pending `InterruptHITL`.
- API Backend relays SSE events to Portal via `/features/{fid}/hitl/stream` endpoint.
- Portal calls `POST /features/{fid}/hitl/responder` on the API backend when the actor responds.
- API Backend resumes the paused graph via LangGraph `ainvoke(Command(resume=...))` with the stored `thread_id`.
- Graphs signal internal state transitions (no human actor) via HTTP POST to `/internal/features/{fid}/estado` with service token.

---

## Mockup — frontend.pen

Complete mockup with 13 screens (S0–S12) at `C:\Users\hfrodrigueac\Desktop\botsquad-studio\frontend.pen`.

### Main screens (y=0)

| Frame ID | Screen | State | Actor | Key elements |
|---|---|---|---|---|
| N91mg | S0 | DASHBOARD PROYECTOS | PO / LT | Sidebar projects + 3 feature cards |
| Gy4qX | S1 | BORRADOR | PO | Create feature form: name, description, project, LT |
| lfTAM | S2 | DIAGNOSTICANDO | PO | Diagnosis (Fase 0) + comprehension (Fase 1) — agent presents understanding, PO confirms |
| O81eT | S3 | ELICITANDO | PO | Chat left panel (sub-agents + PO) + GI Borrador right panel |
| 1yvU1 | S4 | ELICITACION_COMPLETADA | PO | Sub Crítico closure + PO confirm + action zone |
| HIyB0 | S5 | DEFINIENDO_REQ_TECNICOS | LT | Sub Arquitecto + Sub Datos + LT tanda + GI Final with ADRs |
| vT7t7 | S6 | GI_FINAL_PENDIENTE | LT | GI Final review + DSR checklist (6 blocking items) + Aprobar / Solicitar ajustes |
| fwZNY | S7 | REQ_TECNICOS_APROBADOS | PO | GI Final read-only + DSR all-green + prominent "Generar Historias de Usuario" button |
| 8g0b2 | S8 | GENERANDO_HU | PO | Sub Planificador + Sub Crítico + 3 HU cards (APROBADA/EN_ITERACION) with Gherkin |
| VxzXZ | S9 | HU_APROBADAS | LT | HU list with checkboxes + filters (Sin PRD / Con PRD) + "Generar PRD para batch" button |
| 6gdTc | S10 | PRD VIEWER | LT | Chat Grafo 4 + API Spec + Aprobar / Revisión puntual / Reconstruir |
| 0cs8x | S11 | LISTA_PARA_DESARROLLO | LT | Stats + GI Final + ADRs + action zone + 11-HU table with CON_PRD badges + AC indicator |
| np5P0 | S12 | VISOR_ARTEFACTOS | PO / LT | Sidebar nav + GI Final (NFRs section) + HU→PRD grouping with Gherkin per HU |

### Variant screens (tab views, y≥1000, same x as parent)

| Frame ID | Parent | y | Description |
|---|---|---|---|
| L9NY7 | S4 | 1000 | S4 · Sesión de Elicitación tab |
| Rq4Qg | S4 | 2000 | S4 · Contexto tab |
| 0KMZm | S5 | 1000 | S5 · Componentes tab |
| ycr3N | S5 | 2000 | S5 · ADRs tab |
| euJ0A | S5 | 3000 | S5 · NFRs tab |
| OhdfV | S6 | 1000 | S6 · NFRs (all CONFIRMADO) tab |
| bKHEs | S6 | 2000 | S6 · DSR Modal |
| cDPUp | S8 | 1000 | S8 · Plan de Desarrollo tab |
| o4TO9 | S10 | 1000 | S10 · PRD VIEWER — Criterios AC tab |
| 0aRRZ | S10 | 2000 | S10 · PRD VIEWER — Flujos UX tab |
| aZNOq | S10 | 3000 | S10 · PRD VIEWER — Conflictos tab |

### Screen positions on canvas

| Frame ID | x | y |
|---|---|---|
| N91mg | 0 | 0 |
| Gy4qX | 1540 | 0 |
| lfTAM | 3080 | 0 |
| O81eT | 4620 | 0 |
| 1yvU1 | 6160 | 0 |
| HIyB0 | 7700 | 0 |
| vT7t7 | 9240 | 0 |
| fwZNY | 10780 | 0 |
| 8g0b2 | 12320 | 0 |
| VxzXZ | 13860 | 0 |
| 6gdTc | 15400 | 0 |
| 0cs8x | 16940 | 0 |
| np5P0 | 18480 | 0 |

---

## Architecture diagrams

### C4 model — Structurizr (interactive)

The canonical C4 source of truth is `structurizr/workspace.dsl`. Rendered via Structurizr Lite.

**To run locally (requires Docker):**
```
docker compose up
```
Then open `http://localhost:8080`.

**Views defined in `workspace.dsl`:**

| View key | Level | What it shows |
|---|---|---|
| `Contexto` | 1 — System Context | Actors (PO, LT, BPA), botsquad-studio, LLM provider |
| `Contenedores` | 2 — Container | Portal, API (+ Cola Celery/Redis), 5 LangGraph grafos, MCP Server, PostgreSQL |
| `ComponentesGrafo0` | 3 — Component | Grafo 0: Orquestador único (diagnóstico + comprensión, sin workers paralelos) |
| `ComponentesGrafo1` | 3 — Component | Grafo 1: Orquestador + 7 workers + Sub Crítico |
| `ComponentesGrafo2` | 3 — Component | Grafo 2: Orquestador + 8 workers + Sub Crítico |
| `ComponentesGrafo3` | 3 — Component | Grafo 3: Orquestador + Sub Planificador + 7 workers + Sub Crítico |
| `ComponentesGrafo4` | 3 — Component | Grafo 4: Orquestador + 7 workers + Sub Consistencia + Sub Crítico + Sub Redactor |
| `ComponentesPortal` | 3 — Component | Portal web Angular: AppModule, 6 feature modules (incl. Diagnóstico), ApiService, HitlService, AuthService |
| `ComponentesAPI` | 3 — Component | API backend FastAPI: 4 routers (incl. Router HITL), FeatureService, GrafoDispatcher, Cola, SQLAlchemyRepository, AuthDependency |
| `ComponentesMCP` | 3 — Component | Servidor MCP: 7 tools (incl. Tool ADR, Tool InterruptHITL + SSE endpoint), Gobierno (ACL/audit/versioning), MCPRepository |

### C4 model — Mermaid (static reference)

Files in `docs/c4/` — static, diff-friendly. Structurizr DSL is authoritative.

### API Backend — operations per phase

| File | What it shows |
|---|---|
| `docs/api/operaciones.mmd` | All API endpoints and SQL operations grouped by state transition |

Key rules:
- `BORRADOR → DIAGNOSTICANDO`: `PATCH /features/{id}/estado` + dispatch Grafo 0 (`INICIAR_DIAGNOSTICO`)
- `DIAGNOSTICANDO → ELICITANDO`: triggered by Grafo 0 via internal queue with service token (not by PO)
- `GET /features/{id}/diagnostico`: portal reads agent-generated diagnosis
- `ELICITANDO` transition: INSERT `SesionElicitacion` + Grafo 1 continues elicitation loop
- `ELICITACION_COMPLETADA` + `giArtefactoId`: closes session + auto-advances to `GI_BORRADOR`
- `GI_FINAL_PENDIENTE`: only transition triggered by the graph itself (not by a human actor)
- `REQ_TECNICOS_APROBADOS`: requires `dsr_checklist` object in body; returns HTTP 422 with `item_fallido` if any is false
- `LISTA_PARA_DESARROLLO`: validates all `HistoriaUsuario.estado = CON_PRD` before accepting
- `GENERANDO_HU` dispatch: Grafo 4 is **not** dispatched here — dispatched by `POST /prds/generar`
- `GET /features/{id}/gi`: response includes `nfrs[]` field
- API reads agent artefacts from PostgreSQL but **never writes** them — writes belong to MCP

### MCP Server — tool operations per phase

| File | What it shows |
|---|---|
| `docs/mcp/operaciones.mmd` | All MCP tool operations grouped by tool and graph |

Key rules:
- **Tool ADR**: all graphs read at startup (GLOBAL + PROYECTO + FEATURE scopes, filtered by `capa`); Grafos 2/3/4 write; Grafos 0/1 read-only
- **Tool GI**: Grafo 1 writes `GI_BORRADOR`; Grafo 2 writes `GI_FINAL` (payload includes `nfrs[]`); Grafos 3/4 read-only
- **Tool Sesión Elicitación**: Grafo 0 writes `SE_DIAG` and `SE_COMP`; Grafo 1 writes elicitation rounds. Grafo 0 owns diagnosis and comprehension artefacts exclusively
- **Tool Plan y HU**: Grafo 3 full lifecycle; HU payload includes `criteriosAceptacion: CriterioGherkin[]`; Grafo 4 reads HU batch + updates `CON_PRD`
- **Tool PRD**: exclusively Grafo 4
- **Tool Contexto**: all graphs. Full accumulated context each round

### Domain

| File | What it shows |
|---|---|
| `docs/dominio/casos-de-uso.mmd` | Use cases by actor — includes DSR checklist, diagnosis confirmation, feature comprehension approval |
| `docs/dominio/modelo-dominio.mmd` | Full domain model — includes NFR and CriterioGherkin entities |
| `docs/dominio/maquina-estados.mmd` | Complete feature state machine — includes DIAGNOSTICANDO state and DSR guard |
| `docs/dominio/flujo-global-fases.mmd` | End-to-end phase flow — includes DIAGNOSTICANDO subgraph and DSR gate node |

### Architecture

| File | What it shows |
|---|---|
| `docs/arquitectura/despliegue-logico.mmd` | Service topology |
| `docs/arquitectura/canales-app-vs-agente.mmd` | Two-channel rule: API vs MCP |

### Patterns (apply to all graphs)

| File | What it shows |
|---|---|
| `docs/patrones/ejecucion-paralela.mmd` | Per-round execution pattern with Sub Crítico |
| `docs/patrones/catalogo-subagentes.mmd` | Quick-reference catalog — includes NFR actionable for Sub Arquitecto and Gherkin actionable for Sub QA |

### Grafo 0 — Diagnóstico y Comprensión

| File | What it shows |
|---|---|
| `docs/grafos/00-diagnostico/grafo.mmd` | Grafo 0 completo — Orquestador único, Fase 0 (diagnóstico) + Fase 1 (comprensión), dos interrupts HITL |
| `docs/grafos/00-diagnostico/actividad.mmd` | Diagrama de actividad Grafo 0 |
| `docs/grafos/00-diagnostico/secuencia-hitl.mmd` | Secuencia HITL completa Grafo 0 (SSE + POST /hitl/responder + cola) |

### Grafo 1 — Elicitación

| File | What it shows |
|---|---|
| `docs/grafos/01-elicitacion/grafo.mmd` | Grafo 1 internals — arranca desde ELICITANDO, lee DIAGNOSTICO+COMPRENSION de MCP, loop de elicitación con 7 workers + Sub Crítico |
| `docs/grafos/01-elicitacion/secuencia-hitl.mmd` | Phase 1 HITL sequence — canal InterruptHITL completo |
| `docs/grafos/01-elicitacion/actividad.mmd` | Phase 1 activity flow — arranca desde ELICITANDO directamente |

### Grafo 2 — Definición Técnica

| File | What it shows |
|---|---|
| `docs/grafos/02-definicion-tecnica/grafo.mmd` | Phase 2 internals — Sub Arquitecto generates NFRs with numeric values |
| `docs/grafos/02-definicion-tecnica/secuencia-hitl.mmd` | Phase 2 HITL sequence — includes NFR validation and DSR checklist before LT approval |
| `docs/grafos/02-definicion-tecnica/actividad.mmd` | Phase 2 activity flow — includes NFR generation and DSR check activities |

### Grafo 3 — Generación HU

| File | What it shows |
|---|---|
| `docs/grafos/03-generacion-hu/grafo.mmd` | Phase 3 internals — Sub QA generates Gherkin criteria; Sub Crítico verifies ≥3 per HU |
| `docs/grafos/03-generacion-hu/secuencia-hitl.mmd` | Phase 3 HITL sequence — includes Gherkin iteration loop |
| `docs/grafos/03-generacion-hu/actividad.mmd` | Phase 3 activity flow — includes Gherkin generation and verifiability check |

### Grafo 4 — Generación PRD

| File | What it shows |
|---|---|
| `docs/grafos/04-generacion-prd/grafo.mmd` | Phase 4 internals (Sub Consistencia + 7 workers + Sub Crítico + Sub Redactor) |
| `docs/grafos/04-generacion-prd/secuencia-hitl.mmd` | Phase 4 HITL sequence (3 LT routes: approve / revision puntual / rebuild) |
| `docs/grafos/04-generacion-prd/actividad.mmd` | Phase 4 activity flow |
