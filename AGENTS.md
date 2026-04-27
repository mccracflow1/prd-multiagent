# AGENTS.md — botsquad-studio

> Architecture fully defined in `docs/` as Mermaid diagrams. Mockup complete in `frontend.pen` (13 screens S0–S12). **Implementation plan defined in `plan/` with 7 MVPs (MVP-00 to MVP-06)**. Update this file as each layer is built.

---

## Session Progress — What Has Been Built

### MVP-00: Foundation — ✅ COMPLETO

- Docker Compose con todos los servicios: `postgres`, `api` (8000), `mcp` (8001), `grafo0` (8002), `mcp-inspector` (5173)
- Base de datos `botsquad_grafo0` creada manualmente (el volumen ya existía, `init-dbs.sh` no corrió)
- `.env` en raíz con `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT`, `OPENAI_API_VERSION`, `SECRET_KEY`, `SERVICE_TOKEN`
- Usuarios fijos en BD: PO `María García` (`d0e1f4db-3d1c-4d48-a15d-511095073b92`), LT `Carlos Mendiola` (`28101c20-6916-4e89-ada2-4504cf1c2564`)
- `AuthService` Angular con `usuarioActual` signal (PO por defecto)
- Modelos `Feature`/`FeatureCreate`/`ProyectoCreate` con campo correcto `titulo_idea` y `propietario_id`
- Compilación TypeScript sin errores

### MVP-01: Grafo 0 — Diagnóstico — ✅ COMPLETO (flujo end-to-end verificado)

**Backend (grafo_0_diagnostico/):**
- Grafo 0 compila y ejecuta: `validar_contenido` → `leer_adrs` → `leer_contexto` → `analizar_idea` → `persistir_se_diag` → `revisar_diagnostico` (HITL Fase 0) → `aplicar_corr_diag` (si corrección) → `elaborar_comprension` → `persistir_se_comp` → `revisar_comprension` (HITL Fase 1) → `aplicar_corr_comp` (si corrección) → `señalizar_elicitando` → `GRAFO_COMPLETADO`
- WS Manager emite eventos tipados: `DIAGNOSTICO_LISTO`, `DIAGNOSTICO_ACTUALIZADO`, `COMPRENSION_LISTA`, `COMPRENSION_ACTUALIZADA`, `INTERRUPT_HITL`, `GRAFO_COMPLETADO`, `ANALIZANDO`, `CONTENIDO_INVALIDO`, `GRAFO_ERROR`, `RESPUESTA_DUPLICADA_IGNORADA`
- Endpoint `POST /features/{id}/hitl/responder` — deduplicación FR-024, reanuda grafo en background
- Endpoint `GET /features/{id}/hitl/activo` — retorna interrupt en `ESPERANDO_RESPUESTA`
- `señalizar_elicitando.py` — llama `PATCH /internal/features/{id}/estado` con `ELICITANDO` + cierra WS
- Azure OpenAI (gpt-4o) integrado vía LangChain
- **Checkpointer resiliente**: `AsyncConnectionPool` (psycopg_pool) con reconexión automática — NO usar `AsyncPostgresSaver.from_conn_string()` porque no sobrevive reinicios de Postgres (`AdminShutdown`)
- **Dependencia requerida**: `psycopg[binary,pool]>=3.1` — el extra `pool` instala `psycopg_pool` que no viene con `binary` solo

**Frontend (portal/):**
- Pantalla S2 `DIAGNOSTICANDO` — `/diagnostico/:id`
- Chat tipo conversación: burbujas agente, PO, sistema
- `DiagCard` con secciones: info presente, vacíos (amarillo), supuestos (rojo), contradicciones
- `Fase1Card` — bloque comprensión del agente
- `InterruptCard` — tarjeta de interrupt con preguntas y botones HITL
- Modo corrección inline: textarea con `flex:1`, botones "Enviar →" y "Cancelar" en la misma fila
- `WebSocketService` — conecta a `ws://localhost:8002/ws/features/{id}`, retry automático
- `procesarMensajeWS` — switch por `tipo_evento`, actualiza signals, llama `cargarInterruptPorId`
- `confirmar()` — envía `CONFIRMACION` (Fase 0) o `APROBACION` (Fase 1)
- `solicitarAjuste()` — envía `CORRECCION` con payload `{ correcciones: texto }`
- `GRAFO_COMPLETADO` — muestra mensaje de sistema, recarga feature via `featureSvc.obtener()`
- **Layout chat fijo**: `.shell { height: 100vh; overflow: hidden }`, `.left { height: 100%; overflow: hidden }`, `.chat { flex: 1; overflow-y: auto }`, `.input-area { flex-shrink: 0; margin-top: auto }` — el scroll es solo en el chat, el input-area queda anclado al fondo
- **Panel derecho — sistema de tabs con cards**:
  - Tab "Idea Original" — datos del PO
  - Tab "Artefacto Diagnóstico" `[Fase 0]` — cards individuales por sección: evaluación de alcance (azul), vacíos detectados (ámbar, sub-cards con pill de área), supuestos implícitos (rojo, supuesto + riesgo), contradicciones (rojo), corrección PO aplicada (índigo)
  - Tab "Comprensión" `[Fase 1]` — aparece solo cuando `comprension()` tiene datos; cards: objetivo de negocio (azul), qué se va a construir (índigo), valor entregado (verde), alcance (slate), fuera de alcance (ámbar), dependencias conocidas (slate, sub-cards con pill tipo + nombre + descripción)
  - Las tabs se activan automáticamente al llegar `DIAGNOSTICO_LISTO` → tab artefacto; `COMPRENSION_LISTA` → tab comprensión
- **Sistema de cards CI** (`.ci-card`): borde izquierdo de color por semántica, ícono, label uppercase 11px, valor 13px — reutilizable en grafos futuros

### MVP-02: Grafo 1 — Elicitación — ⏳ PENDIENTE

- Pantalla S3 `ELICITANDO` no implementada aún
- Después de `GRAFO_COMPLETADO` en S2, el frontend muestra mensaje de sistema y permanece en la pantalla de diagnóstico
- **Próximo paso**: navegar a `/elicitando/:id` al recibir `GRAFO_COMPLETADO` en S2, o al hacer clic en la feature desde el dashboard cuando `estado === 'ELICITANDO'`

---

## Known Issues / Decisions

| # | Issue | Decisión |
|---|-------|----------|
| 1 | `init-dbs.sh` no corre si el volumen Postgres ya existe | Crear DBs manualmente: `docker exec botsquad-studio-postgres-1 psql -U postgres -c "CREATE DATABASE botsquad_grafo0;"` |
| 2 | Campo WS es `tipo_evento`, no `tipo` | Usar `msg['tipo_evento']` en `procesarMensajeWS` |
| 3 | `ArtefactoMemoria` del WS no tiene `id`/`feature_id` | Usar `{ contenido: seDiag } as any` para poblar el signal |
| 4 | `cargarInterruptPorId` hace GET aunque ya tengamos el `interrupt_id` | Necesario porque el signal `interrupt` requiere el objeto completo con `estado` |
| 5 | Modo corrección usa mismo `input-area` (128px) | No expande verticalmente — fiel al mockup del pen |
| 6 | `AsyncPostgresSaver.from_conn_string()` no sobrevive reinicios de Postgres | Usar `AsyncConnectionPool` con `open=False` + `await pool.open()` + `reconnect_failed` callback; `psycopg[binary,pool]` en pyproject.toml |
| 7 | `{ }` en texto de template Angular rompe el parser | Usar texto alternativo (`JSON`, `·`, etc.) — nunca poner llaves sueltas en contenido de elemento |
| 8 | Los íconos emoji en `.ci-icon` (`⋯`, `✦`, `◎`) pueden no renderizar en algunos OS | Aceptable para uso interno; si hay reporte, reemplazar con SVG icons o text |
| 9 | `tabActivo` debe incluir el nuevo literal en su tipo al agregar tabs | Actualizar `signal<'idea' \| 'artefacto' \| 'comprension'>` antes de usarlo en el template |
| 10 | `COMPRENSION_LISTA` y carga de historial deben activar la tab comprensión | Agregar `this.tabActivo.set('comprension')` en ambos paths (WS y `cargarArtefactos`) |

---

## Lecciones Aprendidas — Patrones Establecidos

### Backend — LangGraph / FastAPI

**Checkpointer PostgreSQL resiliente:**
```python
# ✅ CORRECTO — sobrevive reinicios de Postgres
pool = AsyncConnectionPool(
    conninfo=settings.database_url,
    min_size=2,
    max_size=settings.db_pool_size,
    reconnect_failed=lambda exc: logger.error("pool.reconexion_fallida", error=str(exc)),
    open=False,
)
await pool.open()
saver = AsyncPostgresSaver(pool)
await saver.setup()
# ... yield ... await pool.close()

# ❌ INCORRECTO — pool interno sin reconexión automática
async with AsyncPostgresSaver.from_conn_string(settings.database_url) as saver:
    ...
```

**Dependencia correcta:**
```toml
"psycopg[binary,pool]>=3.1"   # ✅ instala psycopg_pool
"psycopg[binary]>=3.1"         # ❌ no incluye psycopg_pool
```

**WS Manager — campo correcto:**
- El servidor emite `{ tipo_evento, feature_id, timestamp, payload }` — no `tipo`
- Siempre usar `msg['tipo_evento']` en el switch del frontend

**Señalización interna entre grafos:**
- `señalizar_elicitando.py` llama `PATCH /internal/features/{id}/estado` con `SERVICE_TOKEN`
- El API backend verifica el token en el header `X-Service-Token`
- El grafo cierra el WS tras señalizar — el frontend debe reconectar en la nueva pantalla

### Frontend — Angular / CSS

**Layout de pantalla split con input fijo al fondo:**
```css
.shell { height: 100vh; overflow: hidden; display: flex; flex-direction: column; }
.main  { flex: 1; display: flex; overflow: hidden; min-height: 0; }
.left  { display: flex; flex-direction: column; height: 100%; overflow: hidden; }
.chat  { flex: 1; overflow-y: auto; }
.input-area { flex-shrink: 0; margin-top: auto; }  /* anclado al fondo */
```

**Sistema de cards CI (reutilizar en todos los grafos futuros):**
```css
.ci-card            /* base: flex row, gap, border-radius, border-left 3px */
.ci-card-blue       /* evaluación de alcance, objetivo de negocio */
.ci-card-indigo     /* qué se construye, correcciones PO */
.ci-card-green      /* valor entregado, sin observaciones */
.ci-card-amber      /* fuera de alcance, vacíos */
.ci-card-red        /* supuestos, contradicciones, conflictos ADR */
.ci-card-slate      /* neutro: alcance, dependencias, raw */
```

**Estructura de card:**
```html
<div class="ci-card ci-card-[color]">
  <span class="ci-icon">🎯</span>
  <div class="ci-body">
    <span class="ci-label">Label uppercase <span class="ci-tag ci-tag-blue">TIPO</span></span>
    <p class="ci-value">Contenido principal</p>
    <!-- sub-items para listas -->
    <div class="ci-item ci-item-amber">
      <span class="ci-item-tag">ÁREA</span>
      <p class="ci-item-desc">descripción</p>
    </div>
  </div>
</div>
```

**Tabs con badges de fase:**
```html
<button class="rtab rtab-comprension" [class.rtab-active]="tabActivo() === 'tab'">
  Label <span class="rtab-badge rtab-badge-blue">Fase 0</span>
</button>
```
- `rtab-badge` = púrpura (Fase 1 — Comprensión)
- `rtab-badge-blue` = azul (Fase 0 — Diagnóstico)

**Parsers de artefactos — estructura real del backend:**

`SE_DIAG` (Fase 0):
```typescript
{
  version, feature_id, tipo_artefacto: "SE_DIAG",
  evaluacionAlcance: { tipo, justificacion, recomendacion },
  vaciosDetectados: [{ area, descripcion }],
  supuestosImplicitos: [{ supuesto, riesgo }],
  contradiccionesDetectadas: [],
  conflictosADR: [],
  correccionesPO: string   // presente en versiones corregidas
}
```

`SE_COMP` (Fase 1):
```typescript
{
  version, feature_id, tipo_artefacto: "SE_COMP",
  objetivoNegocio: string,
  queSeVaAConstruir: string,
  valorEntregado: string,
  alcance: string,
  fueraDeAlcance: string,
  dependenciasConocidas: [{ tipo, nombre, descripcion }],
  // campos legacy posibles: resumen, objetivos[], restricciones[]
}
```

**Pitfall — llaves en templates Angular:**
- `{ }` sueltas en texto de elemento rompen el parser (`NG5002: Invalid ICU message`)
- Usar texto plano (`JSON`, `·`) o `{{ '{' }}`

**Auto-activación de tabs:**
```typescript
case 'DIAGNOSTICO_LISTO':   this.tabActivo.set('artefacto');   break;
case 'COMPRENSION_LISTA':   this.tabActivo.set('comprension'); break;
case 'COMPRENSION_ACTUALIZADA': this.tabActivo.set('comprension'); break;
// También en cargarArtefactos() al reconstruir historial
```

---

## Implementation Plan Overview

The project is organized into **7 sequential MVPs**, each corresponding to a major functional phase. Each MVP has an independent agent definition in `plan/agents/`.

```mermaid
graph TD
    MVP00["MVP-00: Foundation<br/>⏱ 80-105h | 🔴 MEDIO"] --> MVP01["MVP-01: Grafo 0<br/>Diagnóstico<br/>⏱ 40-55h"]
    MVP01 --> MVP02["MVP-02: Grafo 1<br/>Elicitación<br/>⏱ 50-65h | 🔴 ALTO"]
    MVP02 --> MVP03["MVP-03: Grafo 2<br/>Definición Técnica<br/>⏱ 60-75h | 🔴 ALTO"]
    MVP03 --> MVP04["MVP-04: Grafo 3<br/>Generación HU<br/>⏱ 55-70h"]
    MVP04 --> MVP05["MVP-05: Grafo 4<br/>Generación PRD<br/>⏱ 65-80h | 🔴 ALTO"]
    MVP05 --> MVP06["MVP-06: Visor<br/>Artefactos<br/>⏱ 30-40h | 🟢 BAJO"]
```

| MVP | Nombre | Agent File | Estado Entrada | Estado Salida | Estimación |
|-----|--------|------------|----------------|---------------|------------|
| MVP-00 | Foundation Infrastructure | [`AGENT-MVP-00-FOUNDATION.md`](plan/agents/AGENT-MVP-00-FOUNDATION.md) | — | `BORRADOR` | 80-105h |
| MVP-01 | Grafo 0 — Diagnóstico | [`AGENT-MVP-01-GRAFO-0-DIAGNOSTICO.md`](plan/agents/AGENT-MVP-01-GRAFO-0-DIAGNOSTICO.md) | `BORRADOR` | `ELICITANDO` | 40-55h |
| MVP-02 | Grafo 1 — Elicitación | [`AGENT-MVP-02-GRAFO-1-ELICITACION.md`](plan/agents/AGENT-MVP-02-GRAFO-1-ELICITACION.md) | `ELICITANDO` | `GI_BORRADOR` | 50-65h |
| MVP-03 | Grafo 2 — Definición Técnica | [`AGENT-MVP-03-GRAFO-2-DEFINICION-TECNICA.md`](plan/agents/AGENT-MVP-03-GRAFO-2-DEFINICION-TECNICA.md) | `GI_BORRADOR` | `REQ_TECNICOS_APROBADOS` | 60-75h |
| MVP-04 | Grafo 3 — Generación HU | [`AGENT-MVP-04-GRAFO-3-GENERACION-HU.md`](plan/agents/AGENT-MVP-04-GRAFO-3-GENERACION-HU.md) | `REQ_TECNICOS_APROBADOS` | `HU_APROBADAS` | 55-70h |
| MVP-05 | Grafo 4 — Generación PRD | [`AGENT-MVP-05-GRAFO-4-GENERACION-PRD.md`](plan/agents/AGENT-MVP-05-GRAFO-4-GENERACION-PRD.md) | `HU_APROBADAS` | `LISTA_PARA_DESARROLLO` | 65-80h |
| MVP-06 | Visor Artefactos | [`AGENT-MVP-06-VISOR-ARTEFACTOS.md`](plan/agents/AGENT-MVP-06-VISOR-ARTEFACTOS.md) | `LISTA_PARA_DESARROLLO` | Final | 30-40h |

**Planning Documents:**
- [`plan/MASTER-PLANNING-PROMPT.md`](plan/MASTER-PLANNING-PROMPT.md) — Prompt maestro para generación de planes
- [`plan/MAPA-DEPENDENCIAS.md`](plan/MAPA-DEPENDENCIAS.md) — Diagrama de dependencias entre MVPs
- [`plan/CHECKLIST-GLOBAL.md`](plan/CHECKLIST-GLOBAL.md) — Checklist de verificación por MVP

---

## Feature State Machine (`EstadoFlujoFeature`)

```
BORRADOR → DIAGNOSTICANDO → ELICITANDO → ELICITACION_COMPLETADA → GI_BORRADOR
  → DEFINIENDO_REQ_TECNICOS → GI_FINAL_PENDIENTE → REQ_TECNICOS_APROBADOS
  → GENERANDO_HU → HU_APROBADAS → LISTA_PARA_DESARROLLO
```

| State | Trigger | HITL actor | Graph fired | Screen |
|---|---|---|---|---|
| `BORRADOR` | PO creates feature | — | — | S1 |
| `DIAGNOSTICANDO` | PO confirms feature created | PO | Grafo 0 | S2 |
| `ELICITANDO` | Grafo 0 signals via HTTP call (service token) | — (auto) | Grafo 1 | S3 |
| `ELICITACION_COMPLETADA` | PO closes elicitation session | PO | — | S4 |
| `GI_BORRADOR` | Auto-advance on session close + giArtefactoId | — | — | S4 |
| `DEFINIENDO_REQ_TECNICOS` | LT starts technical definition | LT | Grafo 2 | S5 |
| `GI_FINAL_PENDIENTE` | Triggered by Grafo 2 itself via HTTP call | — | — | S6 |
| `REQ_TECNICOS_APROBADOS` | LT completes **DSR checklist** (6 items) | LT | — | S7 |
| `GENERANDO_HU` | PO button | PO | Grafo 3 | S8 |
| `HU_APROBADAS` | PO approves all HUs | PO | Grafo 4 (N times) | S9 |
| `LISTA_PARA_DESARROLLO` | LT triggers when all HUs have `CON_PRD` | LT | — | S10-S11 |

### DSR Checklist (blocks `GI_FINAL_PENDIENTE → REQ_TECNICOS_APROBADOS`)

All 6 items must be green:

1. GI Final complete with NFRs with numeric values (p95, uptime %, TPS, security)
2. ADRs approved with explicit tradeoffs (minimum 2 alternatives per ADR)
3. ComponentesTécnicos defined with responsibilities
4. No TBDs without owner and deadline
5. Elicitation session formally closed
6. Sub Crítico of Grafo 2 approved closure

---

## Artefact Flow

```
Idea (PO) → Diagnóstico + Comprensión (Grafo 0) → GI Borrador (Grafo 1) → GI Final (Grafo 2) → HUs (Grafo 3) → PRDs (Grafo 4)
```

- **GI (General de Ingeniería)**: Central specification artefact — equivalent to PRD técnico in BotSquad SDD v1.2
- **PRDs**: Implementation-ready specs per HU batch — equivalent to `spec.md` in Spectra
- **LT (Líder Técnico)**: Lead Orchestrator for this system (LT = LO)
- **Fast Lane**: Out of scope for this portal

---

## Installed Agent Skills

These skills are active globally and provide specialized context for this project.

### When to use these skills

**During Portal (Angular) development:**
- Use **Angular skills** when building components, services, routing, forms, DI, HTTP clients
- Use **UI/UX skills** when working with `frontend.pen` mockup, implementing screen designs
- Use **Design System skills** when creating reusable components, defining design tokens
- Use **Accessibility skills** when implementing WCAG compliance, ARIA, keyboard navigation
- Use **CSS skills** when implementing layouts, responsive breakpoints, theming

**During API Backend (FastAPI) development:**
- Use **FastAPI skills** when building routers, endpoints, background tasks, DI
- Use **Python skills** when writing business logic, performance optimization, testing

**During LangGraph/LangChain (Agent Graphs) development:**
- Use **LangGraph skills** when implementing graph orchestration, HITL interrupts, persistence
- Use **LangChain skills** when building sub-agents, tool calling, prompt engineering

**During MCP Server development:**
- Use **Python MCP skills** when implementing MCP tools, ACL governance, SSE emission

---

### Installed Skills by Domain

| Domain | Skill | When to use |
|---|---|---|
| **Pencil/Penpot (.pen)** | | |
| UI/UX Design | `github/awesome-copilot@penpot-uiux-design` | Working with `frontend.pen` mockup |
| **Angular (Portal Frontend)** | | |
| Architecture | `jeffallan/claude-skills@angular-architect` | Portal architecture decisions |
| Best Practices | `alfredoperez/angular-best-practices@angular-best-practices` | Code quality, patterns |
| Components | `analogjs/angular-skills@angular-component` | Building standalone components |
| Signals | `analogjs/angular-skills@angular-signals` | Reactive state management |
| Forms | `analogjs/angular-skills@angular-forms` | Template-driven & reactive forms |
| Routing | `analogjs/angular-skills@angular-routing` | Router config, lazy loading, guards |
| HTTP | `analogjs/angular-skills@angular-http` | API calls, interceptors |
| DI | `analogjs/angular-skills@angular-di` | Dependency injection, providers |
| **Python (API Backend & Graphs)** | | |
| Best Practices | `0xbigboss/claude-code@python-best-practices` | Code quality, typing |
| Performance | `wshobson/agents@python-performance-optimization` | Profiling, async patterns |
| Testing | `wshobson/agents@python-testing-patterns` | Unit/integration tests |
| **LangChain & LangGraph** | | |
| LangChain Fundamentals | `langchain-ai/langchain-skills@langchain-fundamentals` | Core patterns, chains |
| LangGraph Fundamentals | `langchain-ai/langchain-skills@langgraph-fundamentals` | Graph orchestration |
| LangGraph HITL | `langchain-ai/langchain-skills@langgraph-human-in-the-loop` | Interrupts, SSE |
| LangGraph Persistence | `langchain-ai/langchain-skills@langgraph-persistence` | PostgreSQL checkpointer |
| Deep Agents Memory | `langchain-ai/langchain-skills@deep-agents-memory` | Memory layer |
| **FastAPI** | | |
| Templates | `wshobson/agents@fastapi-templates` | Project templates |
| **MCP Server** | | |
| MCP Generator | `github/awesome-copilot@python-mcp-server-generator` | Generating MCP servers |
| **UI/UX Design** | | |
| UI/UX Pro Max | `kimny1143/claude-code-template@ui-ux-pro-max` | Advanced patterns |
| User Interface Wiki | `raphaelsalaja/userinterface-wiki@userinterface-wiki` | Best practices |
| **Design Systems** | | |
| Tailwind Design System | `wshobson/agents@tailwind-design-system` | Design systems |
| Design System Patterns | `wshobson/agents@design-system-patterns` | Reusable patterns |
| **Accessibility (a11y)** | | |
| Web Accessibility | `addyosmani/web-quality-skills@accessibility` | WCAG compliance |
| Fixing Accessibility | `ibelick/ui-skills@fixing-accessibility` | Diagnosing issues |
| **CSS & Responsive** | | |
| CSS Architecture | `aj-geddes/useful-ai-prompts@css-architecture` | Organization |
| Responsive Design | `manutej/luxor-claude-marketplace@responsive-design` | Mobile-first |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Portal (frontend) | Angular v20+ |
| API Backend | FastAPI (Python) |
| Agent graphs | LangGraph (Python) with PostgreSQL checkpointer |
| Agent framework | LangChain (Python) |
| Agent memory layer | MCP Server (Python) |
| Database | PostgreSQL (via SQLAlchemy) |
| Real-time transport | SSE (relay via API Backend) |
| Styling | CSS (architecture + responsive) |

---

## Inviolable Architectural Rules

**Two channels to PostgreSQL — never cross them.**

| Channel | Who uses it | What goes through it |
|---|---|---|
| Application | Frontend ↔ API Backend | Domain CRUD, state transitions |
| Agent | LangGraph / Sub-agents ↔ MCP Server | Agent memory, GI drafts, ADRs, NFRs, HUs, PRDs |

- **Agents never call the API or query SQL directly.** All agent persistence goes through governed MCP tools.
- **The frontend never calls MCP.** State transitions are always a `PATCH` to the API backend.
- Graphs are launched as FastAPI BackgroundTasks by the API.
- Graph resumption after HITL is via LangGraph `ainvoke` with `Command(resume=...)` and `thread_id`.
- Internal state transitions are signaled via HTTP POST to `/internal/features/{fid}/estado` with service token.

---

## Domain Language

All domain entities, field names, and states are in **Spanish**. Follow this in code.

---

## Grafo 0 — Diagnóstico y Comprensión

State: `DIAGNOSTICANDO`. HITL actor: PO. Single actor: Orchestrator only (no parallel workers).
Output: `ArtefactoMemoriaAgente { DIAGNOSTICO }` + `ArtefactoMemoriaAgente { COMPRENSION }` in MCP.

**ADR — read only:** At startup, queries ADRs (`alcance = GLOBAL` or `PROYECTO`, `estado IN (APROBADO, VIGENTE)`).

### Fase 0 — Diagnóstico
- Orchestrator reads idea via MCP Tool Contexto
- Loads ADRs GLOBAL + PROYECTO via Tool ADR
- Generates diagnosis: gaps, assumptions, contradictions, ambiguous scope
- HITL interrupt (SSE): PO confirms or corrects diagnosis

### Fase 1 — Comprensión
- Orchestrator presents complete feature understanding
- HITL interrupt (SSE): PO approves comprehension
- On approval: signals `PATCH ELICITANDO` → Grafo 1 fires

---

## Grafo 1 — Elicitación

State: `ELICITANDO`. Reads `DIAGNOSTICO` + `COMPRENSION` from MCP directly.

**ADR — read only:** Loads ADRs (all scopes). Each worker filters by `capa`. Grafo 1 does **not** write ADRs.

### Elicitation Loop (7 Workers Parallel)

| Sub-agent | Exclusive Actionable |
|---|---|
| Sub Funcional | Business rules, use cases, acceptance criteria |
| Sub UX | Screen flows, error/loading/empty states, accessibility |
| Sub Datos | New/modified entities, data ownership, lifecycle |
| Sub Impacto | Affected features, regression surface |
| Sub Legal | Privacy, consent, retention, audit, regulations |
| Sub PO | Coherence with product vision, priority, MVP proposal |
| Sub Contexto | External dependencies, integrations, edge cases |
| **Sub Crítico** | Completeness check; blocks closure while open items exist |

---

## Grafo 2 — Definición Técnica

HITL actor: LT. Two interrupt points. Output: GI Final, ComponentesTécnicos, ADRs, NFRs.

**ADR — read and write:** Sub Arquitecto writes `FORMAL` ADRs (2+ alternatives + tradeoffs). Others write `DECISION_IMPLEMENTACION`.

### Technical Definition (8 Workers)

| Sub-agent | Exclusive Actionable |
|---|---|
| Sub Arquitecto | Components, patterns, technologies, **NFRs with numeric values** |
| Sub Funcional | Verify no business rule regressions |
| Sub Datos | Schema changes, migrations, indexes |
| Sub Integraciones | API/event contracts, backward compatibility |
| Sub Performance | Load estimates, cache strategy, bottlenecks |
| Sub DevOps | Deploy impact, infra changes, rollback plan |
| Sub Riesgos | Security, failure modes, observability, SLOs |
| Sub Deuda | Design shortcuts, pending refactoring |
| **Sub Crítico** | GI completeness, ADR tradeoffs, NFR numeric values |

### GI Final Required Sections
1. Descripción funcional
2. Componentes técnicos (with responsibilities)
3. ADRs (minimum 2 alternatives + tradeoffs)
4. **NFRs** — numeric values: `{ metrica, valor, unidad, tipo }`

---

## Grafo 3 — Generación HU

HITL actor: PO. Two interrupt points. Output: `PlanDesarrollo`, `HistoriaUsuario[]` with Gherkin criteria.

**Key difference:** Sub Planificador runs first sequentially; PO approves plan before workers generate stories.

### HU Generation (7 Workers)

| Sub-agent | Exclusive Actionable |
|---|---|
| **Sub Planificador** *(sequential)* | Decomposes GI into goals and components |
| Sub Dev Backend | API endpoints, business logic, data access |
| Sub Dev Frontend | UI components, navigation, state management |
| Sub QA | Test scenarios, **Gherkin criteria (min 3 per HU)** |
| Sub UX | Usability, accessibility, error/loading states |
| Sub Seguridad | Auth, authorization, encryption |
| Sub DevOps | CI/CD, infra, monitoring |
| Sub Datos | DB migrations, validations, seeds |
| **Sub Crítico** | GI coverage, no duplicates, Gherkin completeness |

### Gherkin Requirement per HU
- `EXITOSO` — happy path
- `ERROR` — error scenario
- `REGLA_NEGOCIO` — business rule

---

## Grafo 4 — Generación PRD

HITL actor: LT. **Invocable N times per feature**. Output: PRD Markdown.

### PRD Generation (7 Workers + 3 Special Agents)

| Sub-agent | Exclusive Actionable |
|---|---|
| Sub Arquitecto | Architectural consistency, integration points |
| Sub Backend | API spec, business logic detail |
| Sub Frontend | Component spec, screen flows, state management |
| Sub QA | Acceptance criteria, test scenarios, DoD |
| Sub UX | User flows, wireframe descriptions |
| Sub Datos | Schema changes, migrations, validations |
| Sub Seguridad | Auth/authz rules, input validation |
| **Sub Consistencia** *(parallel)* | Detects duplications, contradictions, overlaps |
| **Sub Crítico** | Zero TBD, zero ambiguity |
| **Sub Redactor** *(sequential)* | Coherence, precise language, Markdown structure |

### LT Feedback Routes
- **Approve**: PRD saved; HUs → `CON_PRD`
- **Revision puntual**: per-section comments; only selected workers re-run
- **Reconstruir**: general notes; all workers regenerate

---

## Core Domain Entities

```
Proyecto (1) → (*) Feature
Proyecto (0..1) → (*) ADR  [alcance PROYECTO o GLOBAL]
Feature → EstadoFlujoFeature (enum)
Feature (1) → (*) SesionElicitacion → (*) TandaPreguntas → (0..1) RespuestaHumano
Feature (1) → (*) ComponenteTecnico → (*) Tecnologia
Feature (0..1) → (*) ADR  [alcance FEATURE]
Feature (1) → (*) NFR
Feature (1) → (0..1) PlanDesarrollo → (*) HistoriaUsuario → (*) CriterioGherkin
Feature (1) ..> (*) ArtefactoMemoriaAgente  [via MCP only]
```

### Key Entities

**NFR** — Non-Functional Requirement
```
id, featureId, metrica, valor, unidad, tipo (LATENCIA|DISPONIBILIDAD|SEGURIDAD|THROUGHPUT)
```

**CriterioGherkin** — Acceptance criterion
```
id, huId, escenario (EXITOSO|ERROR|REGLA_NEGOCIO), dado, cuando, entonces
```

**ADR** — Architecture Decision Record
```
id, featureId, proyectoId, titulo, contexto, alternativas, decisionElegida,
consecuencias, tipoADR (FORMAL|DECISION_IMPLEMENTACION),
alcance (GLOBAL|PROYECTO|FEATURE), capa, grafoOrigen, subagente, estado
```

**ADR Types:**
- `FORMAL`: Full ADR with 2+ alternatives (Sub Arquitecto in Grafo 2)
- `DECISION_IMPLEMENTACION`: Lighter decision (any sub-agent in Grafos 2-4)

---

## MCP Server Responsibilities

Single agent memory layer with governed tools:

| Tool | Capabilities |
|---|---|
| **ADR** | Read by scope/layer; write FORMAL or DECISION_IMPLEMENTACION |
| **GI** | Read draft/final (includes NFRs); write draft/final |
| **Plan/HU** | Full lifecycle; HU includes `criteriosAceptacion` |
| **PRD** | Read/write Markdown; version history |
| **Contexto** | Accumulated context per round |
| **InterruptHITL** | Create/resolve; emits SSE |

### ACL Matrix by Graph

| Graph | Write Permissions |
|---|---|
| Grafo 0 | `SE_DIAG`, `SE_COMP`, `InterruptHITL` — **READ ADR only** |
| Grafo 1 | `GI_BORRADOR`, `SESION_ELICITACION`, `InterruptHITL` — **READ ADR only** |
| Grafo 2 | `GI_FINAL`, `COMPONENTE_TECNICO`, `ADR` (FORMAL+DECISION), `NFR`, `InterruptHITL` |
| Grafo 3 | `PLAN_DESARROLLO`, `HISTORIA_USUARIO`, `ADR` (DECISION only), `InterruptHITL` |
| Grafo 4 | `PRD`, `ADR` (DECISION only), `InterruptHITL` |

---

## Real-time Transport (SSE)

Portal ↔ LangGraph via **SSE relay through API Backend**:

1. MCP emits SSE when graph writes pending `InterruptHITL`
2. API relays to Portal via `/features/{fid}/hitl/stream`
3. Portal calls `POST /features/{fid}/hitl/responder` on API
4. API resumes graph via `ainvoke(Command(resume=...))` with `thread_id`
5. Graphs signal internal transitions via `POST /internal/features/{fid}/estado`

---

## Mockup — frontend.pen

Complete mockup with 13 screens at `frontend.pen`:

| Frame ID | Screen | State | Actor | Key Elements |
|---|---|---|---|---|
| N91mg | S0 | DASHBOARD | PO/LT | Sidebar + feature cards |
| Gy4qX | S1 | BORRADOR | PO | Create feature form |
| lfTAM | S2 | DIAGNOSTICANDO | PO | Diagnosis + comprehension |
| O81eT | S3 | ELICITANDO | PO | Chat + GI Borrador panel |
| 1yvU1 | S4 | ELICITACION_COMPLETADA | PO | Sub Crítico closure |
| HIyB0 | S5 | DEFINIENDO_REQ_TECNICOS | LT | Technical definition |
| vT7t7 | S6 | GI_FINAL_PENDIENTE | LT | DSR checklist |
| fwZNY | S7 | REQ_TECNICOS_APROBADOS | PO | Generate HU button |
| 8g0b2 | S8 | GENERANDO_HU | PO | HU cards with Gherkin |
| VxzXZ | S9 | HU_APROBADAS | LT | PRD generation |
| 6gdTc | S10 | PRD VIEWER | LT | PRD review |
| 0cs8x | S11 | LISTA_PARA_DESARROLLO | LT | Final stats |
| np5P0 | S12 | VISOR_ARTEFACTOS | PO/LT | Full artefacts view |

---

## Architecture Diagrams

### C4 Model — Structurizr

Canonical source: `structurizr/workspace.dsl`

```bash
podman compose up
# Open http://localhost:8080
```

| View | Level | Shows |
|---|---|---|
| `Contexto` | 1 — System Context | Actors, botsquad-studio, LLM provider |
| `Contenedores` | 2 — Container | Portal, API, 5 LangGraphs, MCP, PostgreSQL |
| `ComponentesGrafo0-4` | 3 — Component | Each graph's internal structure |
| `ComponentesPortal` | 3 — Component | Angular modules, services |
| `ComponentesAPI` | 3 — Component | FastAPI routers, services |
| `ComponentesMCP` | 3 — Component | MCP tools, ACL, repository |

### Documentation Structure

```
docs/
├── dominio/
│   ├── modelo-dominio.mmd      # 15+ entities
│   ├── maquina-estados.mmd     # State machine
│   ├── flujo-global-fases.mmd  # End-to-end flow
│   └── casos-de-uso.mmd        # Use cases
├── arquitectura/
│   ├── canales-app-vs-agente.mmd  # Two-channel rule
│   └── despliegue-logico.mmd      # Service topology
├── api/
│   └── operaciones.mmd         # REST endpoints
├── mcp/
│   └── operaciones.mmd         # MCP tools + ACL
├── patrones/
│   ├── ejecucion-paralela.mmd  # Send API pattern
│   └── catalogo-subagentes.mmd # Sub-agent catalog
└── grafos/
    ├── 00-diagnostico/         # Grafo 0 docs
    ├── 01-elicitacion/         # Grafo 1 docs
    ├── 02-definicion-tecnica/  # Grafo 2 docs
    ├── 03-generacion-hu/       # Grafo 3 docs
    └── 04-generacion-prd/      # Grafo 4 docs
```

---

## Checklist Global (Summary)

See full checklist in [`plan/CHECKLIST-GLOBAL.md`](plan/CHECKLIST-GLOBAL.md).

### Infrastructure
- [ ] podman compose up --build without errors
- [ ] All services healthy
- [ ] PostgreSQL accessible
- [ ] API and Frontend accessible

### Per MVP Verification
Each MVP has specific verifiable criteria in the checklist covering:
- Database tables and constraints
- API endpoints returning correct status codes
- MCP tools responding to calls
- LangGraph compilation and execution
- Frontend rendering and SSE subscriptions

---

*Last updated: Post-planning phase — 7 MVP agents defined, MAPA-DEPENDENCIAS and CHECKLIST-GLOBAL complete.*
