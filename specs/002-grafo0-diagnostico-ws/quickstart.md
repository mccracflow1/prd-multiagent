# Quickstart — Grafo 0: Diagnóstico y Comprensión con WebSocket

**Feature**: `002-grafo0-diagnostico-ws`  
**Date**: 2026-04-22

---

## Prerrequisitos

- Python 3.12 instalado (`python --version` debe mostrar `3.12.x`)
- PostgreSQL corriendo (local o via Docker)
- MCP Server corriendo con Tool Contexto, Tool ADR, Tool Sesión y Tool InterruptHITL disponibles
- API Backend corriendo con endpoint `POST /internal/features/{fid}/estado` disponible
- `uv` como package manager (recomendado) o `pip`

---

## 1. Configurar entorno

### Variables de entorno

Crea `grafo_0_diagnostico/.env`:

```bash
# LLM
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o

# MCP Server
MCP_SERVER_URL=http://localhost:8001

# API Backend (señalización interna)
API_BACKEND_URL=http://localhost:8000
SERVICE_TOKEN=<uuid-v4-generado>

# PostgreSQL (LangGraph checkpointer)
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/botsquad_grafo0

# Observabilidad
LOG_LEVEL=INFO
OTEL_EXPORTER_OTLP_ENDPOINT=  # vacío para deshabilitar
LANGCHAIN_TRACING_V2=false
```

### Instalar dependencias

```bash
cd grafo_0_diagnostico

# Con uv (recomendado)
uv sync

# Con pip
pip install -e ".[dev]"
```

---

## 2. Inicializar base de datos del checkpointer

```bash
cd grafo_0_diagnostico

# Crea las tablas de LangGraph checkpointer en PostgreSQL
python -c "
import asyncio
from grafo_0.config import get_settings
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

async def init_db():
    settings = get_settings()
    async with AsyncPostgresSaver.from_conn_string(settings.database_url) as saver:
        await saver.setup()
        print('Checkpointer DB inicializado OK')

asyncio.run(init_db())
"

# Crear índice de performance (manual)
psql $DATABASE_URL -c "
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_langgraph_checkpoints_thread
ON langgraph_checkpoints(thread_id, checkpoint_ns);
"
```

---

## 3. Ejecutar el servicio

```bash
cd grafo_0_diagnostico

# Desarrollo (con hot reload)
uvicorn grafo_0.app:app --host 0.0.0.0 --port 8002 --reload

# Producción
uvicorn grafo_0.app:app --host 0.0.0.0 --port 8002 --workers 4
```

El servicio estará disponible en `http://localhost:8002`.

Verificar salud:
```bash
curl http://localhost:8002/health    # → {"status":"ok"}
curl http://localhost:8002/ready     # → {"status":"ready","checks":{...}}
```

---

## 4. Ejecutar el grafo manualmente (desarrollo)

Para probar sin el portal Angular, usa `websocat` o un script Python:

### Con websocat

```bash
# Instalar websocat: https://github.com/vi/websocat
websocat ws://localhost:8002/ws/features/550e8400-e29b-41d4-a716-446655440000
```

El grafo arranca cuando el API backend hace `POST /features/{fid}/hitl/responder` o via el script de test:

```bash
# Disparar el grafo (simula lo que haría el API backend)
curl -X POST http://localhost:8002/features/550e8400-e29b-41d4-a716-446655440000/lanzar \
  -H "X-Service-Token: <tu-service-token>" \
  -H "Content-Type: application/json" \
  -d '{"feature_id": "550e8400-e29b-41d4-a716-446655440000"}'
```

### Script de prueba end-to-end

```python
# scripts/test_grafo_e2e.py
import asyncio
import json
import httpx
import websockets

FEATURE_ID = "550e8400-e29b-41d4-a716-446655440000"
WS_URL = f"ws://localhost:8002/ws/features/{FEATURE_ID}"
BASE_URL = "http://localhost:8002"

async def test_e2e():
    print(f"Conectando WebSocket para feature {FEATURE_ID}...")

    async with websockets.connect(WS_URL) as ws:
        print("Conexión establecida. Escuchando eventos...")

        async for msg in ws:
            evento = json.loads(msg)
            print(f"[{evento['tipo_evento']}] {json.dumps(evento['payload'], indent=2, ensure_ascii=False)}")

            # Simular respuesta PO en DIAGNOSTICO_REVISION
            if evento["tipo_evento"] == "DIAGNOSTICO_LISTO":
                interrupt_id = evento["payload"]["interrupt_id"]
                print(f"\n→ Confirmando diagnóstico (interrupt_id: {interrupt_id})...")

                async with httpx.AsyncClient() as client:
                    resp = await client.post(
                        f"{BASE_URL}/features/{FEATURE_ID}/hitl/responder",
                        json={
                            "interrupt_id": interrupt_id,
                            "tipo": "CONFIRMACION",
                            "payload": {}
                        }
                    )
                    print(f"  Response: {resp.json()}")

            # Simular aprobación PO en COMPRENSION_REVISION
            elif evento["tipo_evento"] == "COMPRENSION_LISTA":
                interrupt_id = evento["payload"]["interrupt_id"]
                print(f"\n→ Aprobando comprensión (interrupt_id: {interrupt_id})...")

                async with httpx.AsyncClient() as client:
                    resp = await client.post(
                        f"{BASE_URL}/features/{FEATURE_ID}/hitl/responder",
                        json={
                            "interrupt_id": interrupt_id,
                            "tipo": "APROBACION",
                            "payload": {}
                        }
                    )
                    print(f"  Response: {resp.json()}")

            # Grafo terminó
            elif evento["tipo_evento"] in ("GRAFO_COMPLETADO", "GRAFO_ERROR", "GRAFO_TERMINADO_SIN_ARTEFACTOS"):
                print(f"\nGrafo terminó: {evento['tipo_evento']}")
                break

asyncio.run(test_e2e())
```

---

## 5. Ejecutar tests

### Tests unitarios (sin DB, sin LLM, sin MCP)

```bash
cd grafo_0_diagnostico

pytest tests/unit/ -v
# ~30 tests, < 5 segundos
```

### Tests de integración (con InMemorySaver, mock MCP via pytest-httpx)

```bash
cd grafo_0_diagnostico

pytest tests/integration/ -v --timeout=60
# ~15 tests, < 60 segundos
```

### Tests E2E (requiere servicios corriendo)

```bash
cd grafo_0_diagnostico

# Primero asegurar que los servicios están corriendo
pytest tests/e2e/ -v --timeout=120 -m "e2e"
```

### Coverage

```bash
pytest tests/unit/ tests/integration/ --cov=grafo_0 --cov-report=term-missing
# Target: > 80% coverage en nodos y lógica de estado
```

---

## 6. Estructura del paquete

```text
grafo_0_diagnostico/
├── .python-version              # 3.12
├── pyproject.toml               # Dependencias y configuración de herramientas
├── .env                         # Local (no commitar)
├── grafo_0/
│   ├── __init__.py
│   ├── app.py                   # FastAPI app: WebSocket router + HITL router + health
│   ├── config.py                # pydantic-settings: Settings, get_settings()
│   ├── estado.py                # Grafo0Estado TypedDict
│   ├── grafo.py                 # compile_graph() → CompiledStateGraph
│   ├── nodos/
│   │   ├── leer_contexto.py     # Node 1: MCP Tool Contexto
│   │   ├── leer_adrs.py         # Node 2: MCP Tool ADR (cached)
│   │   ├── validar_contenido.py # Node 3: Clasificador determinista + LLM fallback
│   │   ├── contenido_invalido.py # Node 4: interrupt() CONTENIDO_INVALIDO
│   │   ├── analizar_idea.py     # Node 5: LLM → SE_DIAG (Fase 0)
│   │   ├── persistir_se_diag.py # Node 6: Tool Sesión upsert + Tool InterruptHITL
│   │   ├── revisar_diagnostico.py # Node 7: interrupt() DIAGNOSTICO_REVISION
│   │   ├── aplicar_corr_diag.py # Node 8: LLM correcciones → SE_DIAG actualizado
│   │   ├── elaborar_comprension.py # Node 9: LLM → SE_COMP (Fase 1)
│   │   ├── persistir_se_comp.py # Node 10: Tool Sesión upsert + Tool InterruptHITL
│   │   ├── revisar_comprension.py # Node 11: interrupt() COMPRENSION_REVISION
│   │   ├── aplicar_corr_comp.py # Node 12: LLM correcciones → SE_COMP actualizado
│   │   └── señalizar_elicitando.py # Node 13: HTTP POST /internal/ + X-Service-Token
│   ├── herramientas/
│   │   ├── mcp_cliente.py       # MCPClient: conexión al MCP Server
│   │   ├── mcp_contexto.py      # leer_contexto_feature(feature_id)
│   │   ├── mcp_adr.py           # leer_adrs(proyecto_id, alcances, estados)
│   │   ├── mcp_sesion.py        # upsert_se_diag(payload) / upsert_se_comp(payload)
│   │   └── mcp_interrupt.py     # crear_interrupt() / leer_interrupt() / marcar_procesado()
│   ├── prompts/
│   │   └── orquestador.py       # SYSTEM_PROMPT (< 2000 tokens TOON)
│   ├── transporte/
│   │   ├── ws_manager.py        # WebSocketManager: connect/disconnect/broadcast
│   │   └── evento_ws.py         # EventoWS, TipoEventoWS, builder helpers
│   ├── routers/
│   │   ├── websocket.py         # @router.websocket("/ws/features/{feature_id}")
│   │   └── hitl.py              # @router.post("/features/{feature_id}/hitl/responder")
│   ├── servicios/
│   │   ├── lanzador.py          # lanzar_grafo_0() / reanudar_grafo_0() async functions
│   │   └── cliente_interno.py   # señalizar_estado_elicitando(feature_id) → httpx
│   └── observabilidad/
│       ├── logging.py           # configure_logging() → structlog JSON
│       ├── metricas.py          # Prometheus metrics registry
│       └── trazas.py            # configure_tracing() → OTel SDK
└── tests/
    ├── conftest.py              # Fixtures: InMemorySaver, mock_mcp, mock_api_backend
    ├── unit/
    │   ├── test_validar_contenido.py    # 15+ casos edge de validación
    │   ├── test_evento_ws.py            # Serialización de EventoWS
    │   ├── test_ws_manager.py           # Broadcast, connect, disconnect, multi-client
    │   └── test_estado_grafo.py         # TypedDict fields, defaults
    └── integration/
        ├── test_grafo_flujo_feliz.py        # Happy path: validar → diag → comp → ELICITANDO
        ├── test_grafo_hitl_correcciones.py  # Loop CORRECCION en Fase 0 y Fase 1
        ├── test_grafo_contenido_invalido.py # 3 reformulaciones → ABANDONO automático
        ├── test_grafo_abandono_po.py        # PO envía ABANDONO → sin artefactos
        └── test_grafo_llm_error.py          # LLM falla 3 veces → GRAFO_ERROR
```

---

## 7. Docker (desarrollo local completo)

```bash
# Desde la raíz del monorepo
docker compose up grafo0 --build

# O solo los servicios de soporte (PostgreSQL, MCP):
docker compose up postgres mcp-server --build
# Luego el grafo en modo dev:
cd grafo_0_diagnostico && uvicorn grafo_0.app:app --reload --port 8002
```

---

## 8. Verificación rápida post-despliegue

```bash
# 1. Health
curl http://localhost:8002/health | jq .

# 2. Readiness
curl http://localhost:8002/ready | jq .

# 3. WebSocket disponible
websocat --one-message ws://localhost:8002/ws/features/00000000-0000-0000-0000-000000000000
# Espera: conexión establecida (puede cerrarse con WS code 4004 si la feature no existe)

# 4. HITL endpoint disponible
curl -X POST http://localhost:8002/features/00000000-0000-0000-0000-000000000000/hitl/responder \
  -H "Content-Type: application/json" \
  -d '{"interrupt_id":"00000000-0000-0000-0000-000000000001","tipo":"CONFIRMACION","payload":{}}' | jq .
# Espera: 404 (feature no encontrada) — confirma que el endpoint responde
```
