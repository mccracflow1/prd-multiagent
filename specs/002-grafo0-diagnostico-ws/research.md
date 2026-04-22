# Research — Grafo 0: Diagnóstico y Comprensión con WebSocket

**Feature**: `002-grafo0-diagnostico-ws`  
**Phase**: 0 — Outline & Research  
**Date**: 2026-04-22

---

## D-001 — Transport: WebSocket en grafo_0_diagnostico como servicio independiente

**Decision**: El WebSocket vive en el propio paquete `grafo_0_diagnostico/` como servicio FastAPI independiente. El servicio expone:
- `WS /ws/features/{feature_id}` — canal en tiempo real para el portal
- `POST /features/{feature_id}/hitl/responder` — respuesta HITL del PO
- `GET /health` + `GET /ready` — endpoints de salud obligatorios

El portal se conecta a este servicio (a través del API gateway, no directamente). El `grafo_0_diagnostico` service llama al API backend vía `POST /internal/features/{fid}/estado` para señalizar transiciones.

**Rationale**:
- La spec `002-grafo0-diagnostico-ws` requiere WebSocket explícitamente (FR-002). El título del spec lo indica.
- La spec acknowledges explícitamente la desviación: *"el protocolo de reenvío (SSE relay vs WebSocket directo) se resolverá en la fase de definición técnica (Grafo 2)"*.
- Un servicio independiente permite despliegue autónomo y testing aislado del grafo.
- El API gateway (nginx/traefik) puede routear `/ws/features/*` al servicio grafo_0 sin que el portal lo sepa.
- La Two-Channel Rule se preserva desde la perspectiva del portal: el portal habla con "el backend" — el gateway decide a qué servicio routear.

**Alternatives considered**:
- **SSE relay via API Backend** (canon de AGENTS.md): No soporta nativamente el push de interrupt activo en reconexión (FR-023) sin estado en el API Backend. Rechazado para este MVP.
- **WebSocket en API Backend con queue async**: Viable pero requiere compartir estado de queue entre procesos si el grafo corre como BackgroundTask en el mismo proceso API. Más complejo sin beneficio claro a este scope.

**Implication**: El grafo corre como `asyncio.Task` dentro del propio proceso FastAPI del servicio `grafo_0_diagnostico`, no como `BackgroundTask` del API backend (desviación del patrón canónico solo para este MVP). El patrón BackgroundTask del API backend se usará para Grafos 1-4.

---

## D-002 — LangGraph StateGraph: estructura de nodos

**Decision**: `StateGraph` con nodos nombrados en español, compilado con `AsyncPostgresSaver`. Grafo lineal con bucles de corrección implementados via aristas condicionales.

**Nodos** (en orden de ejecución):

| Nodo | Responsabilidad |
|---|---|
| `leer_contexto` | Tool Contexto → persiste contexto base |
| `leer_adrs` | Tool ADR → carga ADRs GLOBAL+PROYECTO (cached en state, no re-fetch) |
| `validar_contenido` | Deterministic classifier → edge a `contenido_invalido` o `analizar_idea` |
| `contenido_invalido` | `interrupt()` con tipo CONTENIDO_INVALIDO; loop hasta CORRECCION/ABANDONO |
| `analizar_idea` | LLM call → produce SE_DIAG con 4 dimensiones |
| `persistir_se_diag` | Tool Sesión POST SE_DIAG (upsert) + Tool InterruptHITL POST DIAGNOSTICO_REVISION |
| `revisar_diagnostico` | `interrupt()` → lee respuesta PO → edge a `aplicar_corr_diag` o `elaborar_comprension` |
| `aplicar_corr_diag` | LLM call con correcciones → actualiza SE_DIAG → vuelve a `persistir_se_diag` |
| `elaborar_comprension` | LLM call → produce SE_COMP con 5 dimensiones |
| `persistir_se_comp` | Tool Sesión POST SE_COMP (upsert) + Tool InterruptHITL POST COMPRENSION_REVISION |
| `revisar_comprension` | `interrupt()` → lee respuesta PO → edge a `aplicar_corr_comp` o `señalizar_elicitando` |
| `aplicar_corr_comp` | LLM call con correcciones → actualiza SE_COMP → vuelve a `persistir_se_comp` |
| `señalizar_elicitando` | HTTP POST /internal/features/{fid}/estado { ELICITANDO } + X-Service-Token |

**RetryPolicy**: `RetryPolicy(max_attempts=3)` aplicada a nodos que llaman LLM (`analizar_idea`, `elaborar_comprension`, `aplicar_corr_diag`, `aplicar_corr_comp`).

**Rationale**: Nodos en español (Art. VII). Upsert antes de interrupt (Art. II). ADRs cacheados en state, no re-fetch (Art. IV). Validación de contenido como arista condicional determinista (Art. III).

**Alternatives considered**:
- Tool calling con un único nodo orquestador: Más difícil de testear nodos individuales y controlar el retry por fase. Rechazado.

---

## D-003 — WebSocket Connection Manager

**Decision**: Clase `WebSocketManager` con:
```python
class WebSocketManager:
    _connections: dict[str, list[WebSocket]]  # feature_id → sockets
    _event_queues: dict[str, asyncio.Queue]   # feature_id → queue de eventos

    async def connect(feature_id, ws) → None
      # 1. Agrega ws a _connections[feature_id]
      # 2. Crea _event_queues[feature_id] si no existe
      # 3. Push de interrupt activo inmediatamente (FR-023)
      # 4. Inicia consumer loop para este ws

    async def disconnect(feature_id, ws) → None

    async def broadcast(feature_id, evento: EventoWS) → None
      # Pone evento en queue; el consumer loop lo entrega a todos los sockets
```

**Push en reconexión** (FR-023): En `connect()`, consulta el interrupt HITL activo para la feature vía MCP Tool InterruptHITL (GET con estado=ESPERANDO_RESPUESTA). Si existe, lo empuja como primer mensaje al cliente reconectado.

**Multi-client**: `_connections[feature_id]` es una lista → soporta múltiples clientes simultáneos (edge case de la spec).

**Rationale**: asyncio nativo, sin dependencias externas. Queue desacopla generación de eventos (grafo) de entrega (WebSocket).

---

## D-004 — Streaming de eventos LangGraph → WebSocket

**Decision**: El `lanzar_grafo()` corre `graph.astream_events(version="v2")` e itera los eventos, convirtiendo cada `StreamEvent` de LangGraph al `EventoWS` correspondiente y llamando `ws_manager.broadcast(feature_id, evento)`.

**Mapping LangGraph → EventoWS**:

| LangGraph event | EventoWS tipo |
|---|---|
| `on_chain_start` en nodo `leer_contexto` | `GRAFO_INICIADO` |
| `on_chat_model_stream` en `analizar_idea` | `ANALIZANDO` (tokens en tiempo real) |
| `on_chain_end` en `persistir_se_diag` | `DIAGNOSTICO_LISTO` |
| `on_chain_start` en `revisar_diagnostico` | `INTERRUPT_HITL` |
| `on_chain_end` en `persistir_se_diag` (2da vez) | `DIAGNOSTICO_ACTUALIZADO` |
| `on_chain_end` en `persistir_se_comp` | `COMPRENSION_LISTA` |
| `on_chain_end` en `persistir_se_comp` (2da vez) | `COMPRENSION_ACTUALIZADA` |
| `on_chain_end` en `señalizar_elicitando` | `GRAFO_COMPLETADO` |
| Error tras 3 reintentos | `GRAFO_ERROR` |
| Abandono por contenido inválido | `GRAFO_TERMINADO_SIN_ARTEFACTOS` |

**Rationale**: `astream_events(version="v2")` es el mecanismo canónico de la constitución (Art. VI). El mapping permite que el portal muestre progreso granular.

---

## D-005 — Deduplicación de respuestas HITL (primera-en-llegar-gana, FR-024)

**Decision**: En `POST /features/{fid}/hitl/responder`, operación atómica via MCP Tool InterruptHITL:

```sql
-- MCP ejecuta internamente:
UPDATE interrupt_hitl
SET estado = 'RESPONDIDO', respuesta = :respuesta, respondido_en = NOW()
WHERE interrupt_id = :interrupt_id AND estado = 'ESPERANDO_RESPUESTA'
RETURNING interrupt_id
```

Si `RETURNING` devuelve 0 filas → ya respondido → MCP retorna error `INTERRUPT_YA_RESPONDIDO` → el endpoint emite `RESPUESTA_DUPLICADA_IGNORADA` por WebSocket al cliente tardío (FR-024).

**Rationale**: Garantía a nivel de base de datos, no de aplicación. Atómico sin lock de aplicación. El MCP ACL ya gestiona el acceso.

---

## D-006 — Retry strategy para errores LLM (FR-021)

**Decision**: Dos capas de retry:
1. **LangGraph `RetryPolicy`**: `RetryPolicy(max_attempts=3, retry_on=(Exception,))` en nodos LLM. Backoff gestionado por LangGraph.
2. **MCP tool calls**: `tenacity.retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))` en los wrappers de herramientas MCP.

Tras agotar reintentos: el nodo lanza excepción → LangGraph la propaga al runner → el runner captura, emite `GRAFO_ERROR` por WebSocket, termina el grafo, feature queda en `DIAGNOSTICANDO`.

**Rationale**: Alineado con la estrategia 4-tier de la constitución (tier 1: retry automático). La feature no transiciona de estado ante error — el PO puede re-disparar manualmente.

---

## D-007 — MCP Client desde LangGraph

**Decision**: Usar `langchain-mcp-adapters` para conectar al MCP Server vía HTTP/SSE transport. Los tools MCP se cargan al iniciar el servicio y se pasan al Orchestrator como tools de LangChain.

Para testing unitario: wrappers custom de Python que simulan las respuestas MCP (sin servidor MCP real). Para integration testing: `InMemorySaver` (LangGraph) + mock MCP via `pytest-httpx`.

**Configuración**: MCP Server URL via `settings.mcp_server_url` (env var `MCP_SERVER_URL`).

**Alternatives considered**:
- Wrappers HTTP custom directamente: Más testeable pero más verbose. Usado para tests unitarios como capa de mock.
- gRPC: Overhead de setup sin beneficio claro. Rechazado.

---

## D-008 — Observabilidad (FR-022)

**Decision**:
- **Logs**: `structlog` con renderer JSON. Contexto bound: `feature_id`, `grafo="grafo_0"`, `nodo`, `fase`. Nivel mínimo `INFO` en producción.
- **Métricas** (Prometheus via `prometheus-client`): `grafo_duracion_segundos{grafo, resultado}`, `grafo_tokens_total{grafo, nodo}`, `hitl_tiempo_respuesta_humano_segundos{grafo, fase}`, `ws_conexiones_activas`, `mcp_tool_latencia_ms{tool}`, `llm_reintentos_total{nodo}`.
- **Trazas**: OpenTelemetry Python SDK. Spans por: nodo LangGraph, llamada LLM, operación MCP, mensaje WebSocket enviado. Exportador: OTLP (configurable via `OTEL_EXPORTER_OTLP_ENDPOINT`).

**LangSmith**: Opcional, activado con `LANGCHAIN_TRACING_V2=true` en entornos de desarrollo/staging.

**Rationale**: Cumple FR-022 (trazabilidad completa) y SC-011 (100% eventos capturados en trazas). Alinhado con la constitución (Art. VI, Observability).

---

## D-009 — Validación de contenido (Art. III — no delegada a LLM)

**Decision**: El nodo `validar_contenido` aplica validación determinista en dos capas:

**Capa 1 — Reglas hard (sin LLM)**:
```python
def es_contenido_invalido_determinista(titulo: str, desc: str) -> bool:
    t = titulo.strip(); d = desc.strip()
    if len(t) < 3 or len(d) < 10: return True
    if re.fullmatch(r"[^\w\s]*", t + d): return True  # solo puntuación
    if re.fullmatch(r"(.)\1{4,}", t.lower()): return True  # "aaaaa"
    palabras_clave_invalidas = {"hola", "buenos días", "buenas", "hello", "gracias", "ok"}
    if t.lower() in palabras_clave_invalidas and len(d) < 20: return True
    return False
```

**Capa 2 — LLM clasificador** (solo si capa 1 pasa): llamada binaria rápida al LLM con respuesta `VALIDO | INVALIDO`. Si LLM falla → fallback `VALIDO` (no bloquear al PO por error técnico).

**Arista condicional**: La edge del `StateGraph` usa el campo `contenido_valido: bool` del estado — no llama al LLM para decidir el routing.

**Rationale**: Art. III — business rules via código, no LLM. La clasificación LLM es una señal secundaria; el routing del grafo es determinista.

---

## D-010 — Service token para /internal/

**Decision**: `SERVICE_TOKEN` cargado via `pydantic-settings` desde env var. El cliente HTTP interno (`httpx.AsyncClient`) inyecta `X-Service-Token: {settings.service_token}` en el header. El endpoint `/internal/` valida con `secrets.compare_digest`.

**Rotación**: El token es un UUID v4 generado en cada deployment. El servicio `grafo_0_diagnostico` lo recibe como env var — no se hardcodea nunca.

**Rationale**: Art. 13 (seguridad) — secrets via env vars, `compare_digest` previene timing attacks.

---

## D-011 — Python versión y dependencias principales

**Decision**:
- Python: `3.12` (ya definido en `.python-version`)
- Runtime: `langgraph>=0.4`, `langchain>=0.3`, `langchain-openai>=0.2`, `langchain-mcp-adapters>=0.1`, `langgraph-checkpoint-postgres>=2.0`, `fastapi>=0.115`, `uvicorn[standard]>=0.30`, `pydantic-settings>=2.6`, `structlog>=24.4`, `opentelemetry-sdk>=1.27`, `opentelemetry-exporter-otlp>=1.27`, `prometheus-client>=0.21`, `httpx>=0.27`, `tenacity>=9.0`
- Testing: `pytest>=8.3`, `pytest-asyncio>=0.24`, `pytest-httpx>=0.33`, `langgraph[inmemory]`

**Rationale**: Versiones alineadas con el ecosistema LangGraph 0.4+ que introduce mejoras en `astream_events v2` y `AsyncPostgresSaver` estable.

---

## D-012 — Limit de iteraciones en bucle de contenido inválido

**Decision**: El estado del grafo lleva `intentos_contenido_invalido: int = 0`. El nodo `contenido_invalido` lo incrementa en cada reformulación del PO. La arista condicional evalúa: si `intentos >= 3` → routing a `terminar_sin_artefactos` (grafo termina, emite `GRAFO_TERMINADO_SIN_ARTEFACTOS`). Si PO envía `ABANDONO` → mismo nodo de terminación.

**Rationale**: FR-006 — tras 3 reformulaciones consecutivas inválidas, el grafo termina automáticamente. Implementado como validación de estado en arista condicional (determinista, no LLM).

---

## Resumen de decisiones

| ID | Decisión | Impacto |
|---|---|---|
| D-001 | WebSocket en grafo_0 como servicio independiente | Arquitectura del servicio |
| D-002 | StateGraph con 12 nodos en español, RetryPolicy | Núcleo del grafo |
| D-003 | WebSocketManager con Queue async + push en reconexión | Transport layer |
| D-004 | astream_events v2 → mapping a EventoWS | Streaming events |
| D-005 | Atomic UPDATE para deduplicación HITL | Correctness |
| D-006 | RetryPolicy + tenacity, 3 intentos, GRAFO_ERROR | Resiliencia |
| D-007 | langchain-mcp-adapters + mock wrappers para tests | MCP integration |
| D-008 | structlog + Prometheus + OTel spans | Observabilidad |
| D-009 | Validación determinista (regex + LLM clasificador fallback) | Constitución Art. III |
| D-010 | SERVICE_TOKEN via env var, secrets.compare_digest | Seguridad |
| D-011 | Python 3.12, LangGraph 0.4+, FastAPI 0.115+ | Stack técnico |
| D-012 | Counter de intentos en estado del grafo | FR-006 |
