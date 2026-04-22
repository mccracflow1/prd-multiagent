# Implementation Plan: Grafo 0 — Diagnóstico y Comprensión con WebSocket

**Branch**: `master` | **Date**: 2026-04-22 | **Spec**: [`spec.md`](spec.md)  
**Input**: Feature specification from `/specs/002-grafo0-diagnostico-ws/spec.md`

---

## Summary

Implementar el Grafo 0 (Diagnóstico y Comprensión) como servicio FastAPI independiente (`grafo_0_diagnostico/`) con un `StateGraph` de LangGraph que ejecuta dos fases secuenciales (diagnóstico + comprensión), dos puntos de pausa HITL con el PO, persistencia de estado via `AsyncPostgresSaver`, y comunicación en tiempo real vía WebSocket. El servicio expone `WS /ws/features/{feature_id}` y `POST /features/{feature_id}/hitl/responder`. Al completar, señaliza la transición a `ELICITANDO` al API backend via `POST /internal/features/{fid}/estado` con service token.

---

## Technical Context

**Language/Version**: Python 3.12 (definido en `.python-version`)  
**Primary Dependencies**:
- `langgraph>=0.4` — StateGraph, AsyncPostgresSaver, astream_events v2
- `langchain>=0.3`, `langchain-openai>=0.2` — LLM binding, PromptTemplate
- `langchain-mcp-adapters>=0.1` — MCP tool loading via SSE transport
- `langgraph-checkpoint-postgres>=2.0` — AsyncPostgresSaver estable
- `fastapi>=0.115`, `uvicorn[standard]>=0.30` — WebSocket + REST server
- `pydantic>=2.9`, `pydantic-settings>=2.6` — schemas y configuración
- `httpx>=0.27`, `tenacity>=9.0` — cliente HTTP async + retry MCP calls
- `structlog>=24.4` — logs estructurados JSON
- `opentelemetry-sdk>=1.27`, `opentelemetry-exporter-otlp>=1.27` — trazas distribuidas
- `prometheus-client>=0.21` — métricas

**Storage**:
- PostgreSQL via `AsyncPostgresSaver` (checkpointer LangGraph — tablas auto-gestionadas)
- MCP Server (artefactos SE_DIAG, SE_COMP, InterruptHITL — acceso via tools)
- Sin ORM propio en este servicio

**Testing**: `pytest>=8.3`, `pytest-asyncio>=0.24`, `pytest-httpx>=0.33`, `langgraph[inmemory]`

**Target Platform**: Linux server (Docker container), puerto 8002

**Project Type**: Web service FastAPI + LangGraph background async task

**Performance Goals**:
- SC-001: Diagnóstico inicial < 30s desde trigger
- SC-002/003: Ciclo corrección HITL < 15s/iteración
- SC-004 / US4-AC2: Evento WS < 2s desde generación
- SC-009: Transición ELICITANDO registrada en BD < 3s desde aprobación

**Constraints**:
- SC-005: 10 features simultáneas sin interferencia
- SC-006: Reconexión WS + recepción interrupt activo < 5s
- SC-007: 100% transiciones del grafo en checkpointer PostgreSQL
- SC-008: ACL — solo SE_DIAG, SE_COMP e InterruptHITL autorizados para Grafo 0
- SC-011: 100% llamadas LLM + ops MCP + mensajes WS capturados en trazas

**Scale/Scope**: 10 features simultáneas, 1 grafo por feature, 2 puntos HITL por ejecución, N ciclos de corrección por HITL, 12 tipos de evento WebSocket

---

## Constitution Check

*GATE: Verificación pre-implementación. Re-verificar post-diseño.*

| Artículo | Verificación | Estado |
|---|---|---|
| **Art. I — Two-Channel Rule** | Portal → grafo service (via API gateway) ✓ Grafo → MCP solo (no SQL directo) ✓ Transición via `/internal/` con service token ✓ Sin invocación grafo-a-grafo ✓ | **PASS** |
| **Art. II — HITL como Primera Clase** | `interrupt()` en `revisar_diagnostico` y `revisar_comprension` ✓ Resume via `ainvoke(Command(resume=...))` con `thread_id=feature_id` ✓ Writes antes de interrupt son idempotentes (upsert MCP) ✓ `AsyncPostgresSaver` como checkpointer ✓ | **PASS** |
| **Art. III — Validación Estricta** | `validar_contenido` usa clasificador determinista (regex + LLM fallback) ✓ El routing de la arista condicional NO delega al LLM ✓ Pydantic v2 en todos los schemas de request ✓ | **PASS** |
| **Art. IV — Economía de Contexto** | ADRs leídos una vez al inicio (`leer_adrs`) y cacheados en state ✓ MCP formatea en TOON (responsabilidad del MCP Server) ✓ System prompt < 2000 tokens (prompt.md existente auditado) ✓ | **PASS** |
| **Art. V — Desacoplamiento** | Grafo 0 es un `StateGraph` independiente ✓ Sin `Send` API (no hay workers paralelos — intencional) ✓ Sin invocación directa a Grafo 1 ✓ | **PASS** |
| **Art. VI — Observabilidad** | `astream_events(version="v2")` para streaming ✓ Eventos WS siguen taxonomía definida en `contracts/websocket-protocol.md` ✓ Reconexión WS con push de interrupt activo ✓ La taxonomía SSE de Art. VI no aplica: cubierto en DEV-G0-01 ✓ Métrica `ws.conexiones_activas` en lugar de `sse.conexiones_activas`: cubierto en DEV-G0-01 ✓ | **PASS (con DEV-G0-01)** |
| **Art. VII — Lenguaje Ubicuo** | Nodos en español (`leer_contexto`, `analizar_idea`, etc.) ✓ Entidades de dominio en español (`titulo_idea`, `estado_flujo_feature`) ✓ Variables infra en inglés (`thread_id`, `feature_id`) ✓ | **PASS** |
| **AP-06 (Anti-pattern)** | Validación de contenido NO delegada a LLM — clasificador determinista ✓ | **PASS** |
| **AP-07 (Anti-pattern)** | Upsert (no insert) antes de interrupt ✓ | **PASS** |
| **LangGraph 4-tier error** | Tier 1 (RetryPolicy) aplicado en nodos LLM ✓ Tiers 2 y 3 omitidos intencionalmente (DEV-G0-03) ✓ Tier 4 (GRAFO_ERROR + terminar) implementado en `lanzador.py` ✓ | **PASS (con DEV-G0-03)** |
| **DEV-01 — SQLAlchemy ORM** | Este servicio no tiene ORM — no aplica. | **N/A** |

**Deviación documentada**:

| ID | Artículo afectado | Descripción | Justificación | Estado |
|---|---|---|---|---|
| DEV-G0-01 | Art. VI (SSE relay via API Backend) | WebSocket en `grafo_0_diagnostico` directamente (no SSE relay del API Backend). Esta desviación cubre tres sub-aspectos: **(a) Transporte**: WebSocket en lugar de SSE relay. **(b) Taxonomía de eventos**: La taxonomía de eventos SSE de Art. VI (`NODO_INICIADO`, `NODO_COMPLETADO`, `HERRAMIENTA_LLAMADA`, `HERRAMIENTA_RESULTADO`, `TOKEN_LLM`, `INTERRUPT_PENDIENTE`, `ERROR_RECUPERABLE`, `ERROR_FATAL`) **no aplica** a los eventos WebSocket de este servicio. Los 12 tipos de evento WS definidos en `contracts/websocket-protocol.md` la reemplazan por completo para Grafo 0. **(c) Métrica de conexiones**: La métrica `sse.conexiones_activas` mandatada por la constitución se expone como `ws.conexiones_activas` en este servicio dado que el transporte es WebSocket, no SSE. | La spec `002-grafo0-diagnostico-ws` requiere WebSocket explícitamente. La granularidad de eventos WS (fase-level) es suficiente para la UX del PO en S2 — el token streaming (TOKEN_LLM) se resolverá al consolidar la arquitectura de transporte en Grafo 2. | **Aprobada en spec** |
| DEV-G0-02 | Art. I (BackgroundTask del API Backend) | El grafo corre como `asyncio.Task` en el proceso `grafo_0_diagnostico`, no como `BackgroundTask` del API Backend | El servicio `grafo_0_diagnostico` es autónomo con su propio FastAPI. El BackgroundTask del API Backend lanzará grafos 1-4. | **Aprobada en spec** |
| DEV-G0-03 | Technical Architecture — LangGraph 4-tier error handling | La estrategia de 4 niveles mandatada por la constitución (Tier 1: Retry → Tier 2: LLM self-correction `ToolNode(handle_tool_errors=True)` → Tier 3: Human interrupt → Tier 4: Fatal escalation) se reduce en Grafo 0 a **2 niveles**: Tier 1 (Retry `RetryPolicy(max_attempts=3)`) → Tier 4 (Fatal: `GRAFO_ERROR` + terminar + feature en `DIAGNOSTICANDO`). Los Tiers 2 y 3 se omiten intencionalmente. | **Justificación**: (a) Tier 2 (LLM self-correction) no aplica a fallos del modelo mismo — si el LLM falla, el auto-correction también fallaría. (b) Tier 3 (human interrupt por error) añadiría complejidad de UX significativa en Fase 0: el PO ya está esperando el diagnóstico; un interrupt de error seguido de re-trigger manual cumple el mismo objetivo con menos estados. FR-021 lo confirma explícitamente. (c) La feature queda en `DIAGNOSTICANDO` — el PO puede re-disparar el análisis manualmente, equivalente funcional de Tier 3. | **Aprobada por LT en spec clarification session 2026-04-22** |

**Constitution Check post-diseño**: ✅ Ninguna violación sin justificación. Las tres desviaciones (DEV-G0-01, DEV-G0-02, DEV-G0-03) están documentadas, justificadas y alineadas con el spec.

---

## Project Structure

### Documentation (this feature)

```text
specs/002-grafo0-diagnostico-ws/
├── spec.md              # Feature specification
├── plan.md              # Este archivo
├── research.md          # Phase 0 output — 12 decisiones técnicas
├── data-model.md        # Phase 1 output — Grafo0Estado, SE_DIAG, SE_COMP, EventoWS
├── quickstart.md        # Phase 1 output — Setup, run, test
├── contracts/
│   ├── websocket-protocol.md  # WebSocket events (12 tipos, dirección, garantías)
│   └── rest-api.md            # REST endpoints propios + consumidos
└── tasks.md             # Phase 2 output (generado por /speckit.tasks)
```

### Source Code

```text
grafo_0_diagnostico/
├── .python-version              # 3.12
├── pyproject.toml               # Dependencias + herramientas (ruff, mypy, pytest)
├── .env                         # Local only — NO commitar
├── README.md
├── grafo_0/
│   ├── __init__.py
│   ├── app.py                   # FastAPI app: incluye routers, lifespan, middleware
│   ├── config.py                # Settings(BaseSettings) via pydantic-settings
│   ├── estado.py                # Grafo0Estado TypedDict
│   ├── grafo.py                 # compile_graph() → CompiledStateGraph con AsyncPostgresSaver
│   ├── nodos/
│   │   ├── __init__.py
│   │   ├── leer_contexto.py         # Node 1
│   │   ├── leer_adrs.py             # Node 2
│   │   ├── validar_contenido.py     # Node 3 (deterministic classifier)
│   │   ├── contenido_invalido.py    # Node 4 (interrupt loop)
│   │   ├── analizar_idea.py         # Node 5 (LLM Fase 0, RetryPolicy)
│   │   ├── persistir_se_diag.py     # Node 6 (upsert + interrupt)
│   │   ├── revisar_diagnostico.py   # Node 7 (interrupt HITL)
│   │   ├── aplicar_corr_diag.py     # Node 8 (LLM correcciones Fase 0)
│   │   ├── elaborar_comprension.py  # Node 9 (LLM Fase 1, RetryPolicy)
│   │   ├── persistir_se_comp.py     # Node 10 (upsert + interrupt)
│   │   ├── revisar_comprension.py   # Node 11 (interrupt HITL)
│   │   ├── aplicar_corr_comp.py     # Node 12 (LLM correcciones Fase 1)
│   │   └── señalizar_elicitando.py  # Node 13 (HTTP interno)
│   ├── herramientas/
│   │   ├── mcp_cliente.py       # MCPClient setup (langchain-mcp-adapters)
│   │   ├── mcp_contexto.py      # leer_contexto_feature()
│   │   ├── mcp_adr.py           # leer_adrs()
│   │   ├── mcp_sesion.py        # upsert_se_diag() / upsert_se_comp()
│   │   └── mcp_interrupt.py     # crear/leer/marcar interrupt HITL
│   ├── prompts/
│   │   └── orquestador.py       # SYSTEM_PROMPT constante (TOON, < 2000 tokens)
│   ├── transporte/
│   │   ├── ws_manager.py        # WebSocketManager (connect/disconnect/broadcast/push_interrupt)
│   │   └── evento_ws.py         # EventoWS, TipoEventoWS, build_evento()
│   ├── routers/
│   │   ├── websocket.py         # WS /ws/features/{feature_id}
│   │   └── hitl.py              # POST /features/{feature_id}/hitl/responder
│   ├── servicios/
│   │   ├── lanzador.py          # lanzar_grafo_0() / reanudar_grafo_0()
│   │   └── cliente_interno.py   # señalizar_estado_elicitando() → httpx
│   └── observabilidad/
│       ├── logging.py           # configure_logging() → structlog JSON
│       ├── metricas.py          # Prometheus metrics
│       └── trazas.py            # OTel SDK setup
└── tests/
    ├── conftest.py
    ├── unit/
    │   ├── test_validar_contenido.py
    │   ├── test_evento_ws.py
    │   ├── test_ws_manager.py
    │   └── test_estado_grafo.py
    └── integration/
        ├── test_grafo_flujo_feliz.py
        ├── test_grafo_hitl_correcciones.py
        ├── test_grafo_contenido_invalido.py
        ├── test_grafo_abandono_po.py
        └── test_grafo_llm_error.py
```

**Structure Decision**: Servicio FastAPI autónomo. El paquete Python es `grafo_0` (importable), con `grafo_0_diagnostico/` como directorio raíz del proyecto. Sin mezcla con API Backend — cada servicio tiene su propio `pyproject.toml`.

---

## Complexity Tracking

*No hay violaciones de la constitución que requieran justificación adicional — las desviaciones DEV-G0-01 y DEV-G0-02 están pre-aprobadas en el spec.*

---

## Implementation Phases

### Fase A — Infraestructura del servicio

| # | Tarea atómica | Archivo(s) | Criterio de done |
|---|---|---|---|
| A-01 | Actualizar `pyproject.toml` con todas las dependencias runtime y dev | `pyproject.toml` | `uv sync` sin errores; `uv run pytest --collect-only` funciona |
| A-02 | Crear `grafo_0/config.py` con `Settings(BaseSettings)` | `grafo_0/config.py` | `get_settings()` carga todas las vars desde `.env`; `mypy --strict` sin errores |
| A-03 | Crear `grafo_0/observabilidad/logging.py` | `grafo_0/observabilidad/logging.py` | `configure_logging()` emite JSON estructurado con contexto `feature_id`, `grafo`, `nodo` |
| A-04 | Crear `grafo_0/observabilidad/metricas.py` | `grafo_0/observabilidad/metricas.py` | 6 métricas Prometheus registradas; `GET /metrics` responde con formato Prometheus |
| A-05 | Crear `grafo_0/observabilidad/trazas.py` | `grafo_0/observabilidad/trazas.py` | `configure_tracing()` inicializa OTel SDK; sin error si OTLP endpoint está vacío |
| A-06 | Crear `grafo_0/app.py` con FastAPI lifespan, health y ready endpoints | `grafo_0/app.py` | `GET /health` → 200 `{"status":"ok"}`; `GET /ready` → 200 con checks PostgreSQL y MCP |
| A-07 | Inicialización de DB del checkpointer (`AsyncPostgresSaver.setup()`) | `grafo_0/app.py` lifespan | Al arrancar, tablas LangGraph creadas; índice `idx_langgraph_checkpoints_thread` creado |

### Fase B — Herramientas MCP

| # | Tarea atómica | Archivo(s) | Criterio de done |
|---|---|---|---|
| B-01 | Crear `grafo_0/herramientas/mcp_cliente.py` | `mcp_cliente.py` | `MCPClient` conecta al MCP Server; tool list retorna Tool Contexto, ADR, Sesión, InterruptHITL |
| B-02 | Crear `grafo_0/herramientas/mcp_contexto.py` | `mcp_contexto.py` | `leer_contexto_feature(feature_id)` retorna `titulo_idea`, `descripcion_idea`, `proyecto_id`, `lt_responsable_id` en TOON |
| B-03 | Crear `grafo_0/herramientas/mcp_adr.py` | `mcp_adr.py` | `leer_adrs(proyecto_id)` retorna lista de ADRs `GLOBAL`+`PROYECTO` con estado `APROBADO`/`VIGENTE` en TOON |
| B-04 | Crear `grafo_0/herramientas/mcp_sesion.py` | `mcp_sesion.py` | `upsert_se_diag(feature_id, payload)` y `upsert_se_comp(feature_id, payload)` son idempotentes (upsert, no insert) |
| B-05 | Crear `grafo_0/herramientas/mcp_interrupt.py` | `mcp_interrupt.py` | `crear_interrupt(feature_id, tipo, payload)` → interrupt_id; `leer_interrupt_activo(feature_id)` → interrupt o None; `marcar_procesado(interrupt_id)` atómico |

### Fase C — Estado y nodos del grafo

| # | Tarea atómica | Archivo(s) | Criterio de done |
|---|---|---|---|
| C-01 | Crear `grafo_0/estado.py` con `Grafo0Estado(TypedDict)` | `estado.py` | TypedDict con todos los campos documentados en `data-model.md`; sin imports de framework LangGraph |
| C-02 | Crear `grafo_0/prompts/orquestador.py` con `SYSTEM_PROMPT` | `prompts/orquestador.py` | Prompt < 2000 tokens; contiene las 3 secciones clave (misión, dominio, tools); tokenización verificada |
| C-03 | Crear nodo `leer_contexto` | `nodos/leer_contexto.py` | Llama Tool Contexto; popula `titulo_idea`, `descripcion_idea`, `proyecto_id`, `lt_responsable_id` en estado |
| C-04 | Crear nodo `leer_adrs` | `nodos/leer_adrs.py` | Llama Tool ADR una vez; popula `adrs_contexto` en estado; NO se vuelve a llamar en nodos posteriores |
| C-05 | Crear nodo `validar_contenido` | `nodos/validar_contenido.py` | Regex layer primero; LLM clasificador si pasa regex; popula `contenido_valido: bool` en estado; `mypy --strict` |
| C-06 | Crear nodo `contenido_invalido` | `nodos/contenido_invalido.py` | `interrupt()` con payload `CONTENIDO_INVALIDO`; incrementa `intentos_contenido_invalido`; edge condicional maneja ABANDONO/límite-3 |
| C-07 | Crear nodo `analizar_idea` | `nodos/analizar_idea.py` | LLM call con `SYSTEM_PROMPT` + payload TOON; produce `Grafo0Estado.se_diag` validado por `SeDiag`; `RetryPolicy(max_attempts=3)` |
| C-08 | Crear nodo `persistir_se_diag` | `nodos/persistir_se_diag.py` | Upsert SE_DIAG via Tool Sesión; crea InterruptHITL DIAGNOSTICO_REVISION via Tool InterruptHITL; popula `interrupt_id_diag` |
| C-09 | Crear nodo `revisar_diagnostico` | `nodos/revisar_diagnostico.py` | `interrupt()` con interrupt_id; lee respuesta del PO del estado resumido; popula `correcciones_diag` o `diagnostico_confirmado`; ignora mensajes irrelevantes |
| C-10 | Crear nodo `aplicar_corr_diag` | `nodos/aplicar_corr_diag.py` | LLM call incorpora `correcciones_diag` al `se_diag`; actualiza `correccionesPO`; `RetryPolicy` |
| C-11 | Crear nodo `elaborar_comprension` | `nodos/elaborar_comprension.py` | LLM call produce `se_comp` validado por `SeComp`; las **5 dimensiones** obligatorias son no-vacías (SC-010): `que_se_va_a_construir`, `objetivo_negocio`, `valor_entregado`, `alcance`, `dependencias_conocidas`; `RetryPolicy` |
| C-12 | Crear nodo `persistir_se_comp` | `nodos/persistir_se_comp.py` | Upsert SE_COMP; crea InterruptHITL COMPRENSION_REVISION; popula `interrupt_id_comp` |
| C-13 | Crear nodo `revisar_comprension` | `nodos/revisar_comprension.py` | `interrupt()` con interrupt_id; lee respuesta PO; popula `correcciones_comp` o `comprension_aprobada`; ignora mensajes irrelevantes |
| C-14 | Crear nodo `aplicar_corr_comp` | `nodos/aplicar_corr_comp.py` | LLM call incorpora correcciones al `se_comp`; `RetryPolicy` |
| C-15 | Crear nodo `señalizar_elicitando` | `nodos/señalizar_elicitando.py` | `httpx.AsyncClient.post("/internal/features/{fid}/estado")` con `X-Service-Token`; 3 reintentos con tenacity; emite GRAFO_COMPLETADO o GRAFO_ERROR |
| C-16 | Compilar `StateGraph` en `grafo_0/grafo.py` | `grafo.py` | `compile_graph(checkpointer)` retorna grafo compilado; todas las aristas condicionales correctas; `graph.get_graph().print_ascii()` muestra flujo correcto |

### Fase D — WebSocket y transport layer

| # | Tarea atómica | Archivo(s) | Criterio de done |
|---|---|---|---|
| D-01 | Crear `grafo_0/transporte/evento_ws.py` | `evento_ws.py` | `EventoWS`, `TipoEventoWS`, `build_evento(tipo, feature_id, payload)` — serialización JSON correcta para todos los 12 tipos |
| D-02 | Crear `grafo_0/transporte/ws_manager.py` | `ws_manager.py` | `connect()` acepta WS, añade a lista, empuja interrupt activo si existe (FR-023); `broadcast()` envía a todos los sockets de la feature; `disconnect()` limpia; thread-safe con asyncio |
| D-03 | Crear `grafo_0/routers/websocket.py` | `routers/websocket.py` | `@router.websocket("/ws/features/{feature_id}")`: acepta conexión, registra en manager, consumer loop mientras grafo activo; cierre WS correcto con código 1000 al terminar |
| D-04 | Crear integración astream_events → ws_manager en `servicios/lanzador.py` | `servicios/lanzador.py` | `lanzar_grafo_0(feature_id)` corre `graph.astream_events(v2)`, mapea eventos LangGraph a `EventoWS`, llama `ws_manager.broadcast()` por cada evento |
| D-05 | Verificar SC-004: latencia de eventos WS < 2s | `servicios/lanzador.py` | Test de integración mide timestamp emisión → recepción WS; pasa bajo carga normal |

### Fase E — Endpoint HITL y deduplicación

| # | Tarea atómica | Archivo(s) | Criterio de done |
|---|---|---|---|
| E-01 | Crear `grafo_0/routers/hitl.py` | `routers/hitl.py` | `POST /features/{feature_id}/hitl/responder` valida `RespuestaHITLRequest` con Pydantic v2; llama `mcp_interrupt.marcar_respondido()` atómico |
| E-02 | Implementar política primera-en-llegar-gana (FR-024) | `routers/hitl.py` + `mcp_interrupt.py` | Si interrupt ya está RESPONDIDO → `status: "DUPLICADO_IGNORADO"` + emite `RESPUESTA_DUPLICADA_IGNORADA` por WS; test: dos requests concurrentes → solo una reanuda el grafo |
| E-03 | Crear `grafo_0/servicios/cliente_interno.py` | `cliente_interno.py` | `señalizar_estado_elicitando(feature_id)` → `httpx.AsyncClient POST /internal/`; manejo de 401, 422, 503; emite GRAFO_ERROR si falla tras 3 reintentos |
| E-04 | Reanudar grafo en endpoint HITL | `routers/hitl.py` | Tras marcar interrupt RESPONDIDO → `asyncio.create_task(reanudar_grafo_0(feature_id, interrupt_id, respuesta))` sin bloquear la respuesta HTTP |

### Fase F — Observabilidad y resiliencia

| # | Tarea atómica | Archivo(s) | Criterio de done |
|---|---|---|---|
| F-01 | Añadir structlog context binding en cada nodo | Todos los `nodos/*.py` | Cada nodo bindea `feature_id`, `nodo`, `fase`; logs JSON con `structlog.get_logger()` en eventos INICIADO, COMPLETADO, ERROR |
| F-02 | Añadir OTel spans en nodos LLM | `analizar_idea.py`, `elaborar_comprension.py`, `aplicar_corr_*.py` | Span por llamada LLM con atributos `llm.model`, `llm.tokens_used`, `llm.duration_ms` |
| F-03 | Añadir OTel spans en herramientas MCP | `herramientas/*.py` | Span por operación MCP con atributo `mcp.tool`, `mcp.duration_ms` |
| F-04 | Añadir OTel span por mensaje WS enviado | `transporte/ws_manager.py` | Span `ws.broadcast` con atributo `ws.tipo_evento`, `ws.feature_id`, `ws.num_clients` |
| F-05 | Actualizar métricas Prometheus en puntos clave | `servicios/lanzador.py`, nodos LLM, `routers/hitl.py` | Las 6 métricas requeridas en constitución se actualizan correctamente durante la ejecución |
| F-06 | Verificar SC-011: trazas completas end-to-end | `observabilidad/trazas.py` | Trace de una ejecución completa muestra spans: leer_contexto → leer_adrs → validar → analizar → persist → interrupt → elaborar → persist → interrupt → señalizar |

### Fase G — Tests

| # | Tarea atómica | Archivo(s) | Criterio de done |
|---|---|---|---|
| G-01 | Tests unitarios `validar_contenido` (15+ casos) | `tests/unit/test_validar_contenido.py` | Vacío, saludo, texto sin significado → INVALIDO; idea vaga de software → VALIDO; borde: texto corto con verbo técnico → VALIDO |
| G-02 | Tests unitarios `EventoWS` serialización | `tests/unit/test_evento_ws.py` | `to_json()` para los 12 tipos produce JSON válido con campos requeridos; timestamp en ISO 8601 |
| G-03 | Tests unitarios `WebSocketManager` | `tests/unit/test_ws_manager.py` | connect/disconnect/broadcast correcto; multi-client: evento llega a todos los sockets; push en reconexión si interrupt activo |
| G-04 | Test integración: flujo feliz completo | `tests/integration/test_grafo_flujo_feliz.py` | InMemorySaver + mock MCP + mock API backend; feature → GRAFO_COMPLETADO; SE_DIAG y SE_COMP escritos en MCP mock; `/internal/` llamado con service token |
| G-05 | Test integración: loop CORRECCION en Fase 0 | `tests/integration/test_grafo_hitl_correcciones.py` | DIAGNOSTICO_LISTO → CORRECCION → DIAGNOSTICO_ACTUALIZADO → CONFIRMACION → COMPRENSION_LISTA |
| G-06 | Test integración: loop CORRECCION en Fase 1 | `tests/integration/test_grafo_hitl_correcciones.py` | COMPRENSION_LISTA → CORRECCION → COMPRENSION_ACTUALIZADA → APROBACION → GRAFO_COMPLETADO |
| G-07 | Test integración: contenido inválido 3 intentos | `tests/integration/test_grafo_contenido_invalido.py` | 3 reformulaciones inválidas → GRAFO_TERMINADO_SIN_ARTEFACTOS; sin SE_DIAG ni SE_COMP escritos en MCP |
| G-08 | Test integración: abandono PO | `tests/integration/test_grafo_abandono_po.py` | ABANDONO en pre-validación → grafo termina; ningún artefacto escrito; `/internal/` nunca llamado |
| G-09 | Test integración: error LLM → GRAFO_ERROR | `tests/integration/test_grafo_llm_error.py` | Mock LLM falla 3 veces → GRAFO_ERROR emitido por WS; feature queda en DIAGNOSTICANDO |
| G-10 | Test deduplicación HITL (FR-024) | `tests/integration/test_grafo_hitl_correcciones.py` | Dos POST concurrentes al mismo interrupt → primer acepta, segundo retorna DUPLICADO_IGNORADO; evento WS emitido al segundo cliente |

### Fase H — Calidad de código

| # | Tarea atómica | Criterio de done |
|---|---|---|
| H-01 | `ruff check grafo_0/ tests/` sin errores | Cero warnings de linting |
| H-02 | `mypy --strict grafo_0/` sin errores | Cero errores de tipo |
| H-03 | Coverage > 80% en `grafo_0/` | `pytest --cov=grafo_0 --cov-fail-under=80` pasa |
| H-04 | `pyproject.toml` con `[tool.ruff]`, `[tool.mypy]`, `[tool.pytest.ini_options]` configurados | Herramientas de CI listas sin configuración adicional |

---

## Acceptance Criteria Traceability

| FR / SC | Implementación | Test |
|---|---|---|
| FR-001 (lanzar grafo en DIAGNOSTICANDO) | `servicios/lanzador.py: lanzar_grafo_0()` | G-04 |
| FR-002 (endpoint WebSocket) | `routers/websocket.py` | G-03, D-03 |
| FR-003 (leer payload via MCP Contexto) | `nodos/leer_contexto.py` | G-04 |
| FR-004 (consultar ADRs al inicio) | `nodos/leer_adrs.py` | G-04 |
| FR-005 (validar contenido) | `nodos/validar_contenido.py` | G-01, G-07 |
| FR-006 (3 reformulaciones → abandono) | `nodos/contenido_invalido.py` edge condicional | G-07 |
| FR-007 (producir SE_DIAG con 4 dimensiones) | `nodos/analizar_idea.py` + `SeDiag` schema | G-04 |
| FR-008 (interrupt DIAGNOSTICO_REVISION) | `nodos/persistir_se_diag.py` + `nodos/revisar_diagnostico.py` | G-04, G-05 |
| FR-009 (loop correcciones Fase 0) | `nodos/revisar_diagnostico.py` + `nodos/aplicar_corr_diag.py` | G-05 |
| FR-010 (producir SE_COMP con 5 dimensiones) | `nodos/elaborar_comprension.py` + `SeComp` schema | G-04, SC-010 |
| FR-011 (interrupt COMPRENSION_REVISION) | `nodos/persistir_se_comp.py` + `nodos/revisar_comprension.py` | G-04, G-06 |
| FR-012 (loop correcciones Fase 1) | `nodos/revisar_comprension.py` + `nodos/aplicar_corr_comp.py` | G-06 |
| FR-013 (señalizar ELICITANDO) | `nodos/señalizar_elicitando.py` | G-04 |
| FR-014 (ignorar mensajes irrelevantes) | `nodos/revisar_diagnostico.py` + `nodos/revisar_comprension.py` | G-05 |
| FR-015 (endpoint HITL responder) | `routers/hitl.py` | G-04, G-05, G-06 |
| FR-016 (ACL: solo SE_DIAG, SE_COMP, InterruptHITL) | `herramientas/mcp_*.py` — solo tools autorizados; ACL en MCP Server | G-04 |
| FR-017 (checkpointer PostgreSQL) | `grafo.py: compile_graph(AsyncPostgresSaver)` | G-04 |
| FR-018 (emitir SE_DIAG actualizado por WS) | `nodos/persistir_se_diag.py` → `ws_manager.broadcast(DIAGNOSTICO_ACTUALIZADO)` | G-05 |
| FR-019 (emitir SE_COMP actualizado por WS) | `nodos/persistir_se_comp.py` → `ws_manager.broadcast(COMPRENSION_ACTUALIZADA)` | G-06 |
| FR-020 (actualizar idea si PO corrige) | `nodos/revisar_diagnostico.py` detecta cambios en titulo/descripción y los almacena en `Grafo0Estado.titulo_idea_actualizado` / `descripcion_idea_actualizada`; `nodos/señalizar_elicitando.py` llama `PATCH /internal/features/{fid}/idea` via `servicios/cliente_interno.py: actualizar_idea_feature()` si alguno de esos campos es no-nulo | G-05 |
| FR-021 (retry LLM 3x + GRAFO_ERROR) | `RetryPolicy(max_attempts=3)` en nodos LLM + handler en `lanzador.py` | G-09 |
| FR-022 (observabilidad completa) | Fases F-01 a F-06 | F-06 |
| FR-023 (push interrupt en reconexión) | `transporte/ws_manager.py: connect()` | G-03, D-05 |
| FR-024 (deduplicación primera-en-llegar) | `routers/hitl.py` + `mcp_interrupt.py` atomic update | G-10 |
| SC-001 (< 30s diagnóstico inicial) | Diseño de grafo + LLM selection | Medición manual en staging |
| SC-005 (10 features simultáneas) | `ws_manager` por feature_id aislado; asyncio concurrente | Load test en staging |
| SC-006 (reconexión WS < 5s) | `ws_manager.connect()` push inmediato | G-03 |
| SC-008 (ACL 100% verificable) | MCP Server ACL + tests de herramientas | G-04 |
| SC-010 (SE_COMP siempre 5 dimensiones no vacías) | `SeComp` Pydantic validators | G-04, G-06 |
| SC-011 (100% trazas) | Fases F-02, F-03, F-04 | F-06 |
