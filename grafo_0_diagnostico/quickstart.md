# Quickstart — Grafo 0 Diagnóstico

Guía para arrancar el servicio localmente y ejecutar la validación E2E.

---

## Prerequisitos

| Servicio | Puerto | Descripción |
|---|---|---|
| PostgreSQL | 5432 | Checkpointer LangGraph |
| MCP Server | 8001 | Memoria de agentes |
| API Backend | 8000 | Señalización interna |

> El servicio arranca aunque PostgreSQL o MCP no estén disponibles (modo degradado para desarrollo).

---

## 1. Instalar dependencias

```bash
cd grafo_0_diagnostico
uv sync --extra dev
```

Verificar:

```bash
uv run python -c "import grafo_0; print('ok')"
```

---

## 2. Configurar entorno

Crear `.env` en `grafo_0_diagnostico/`:

```env
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o
MCP_SERVER_URL=http://localhost:8001
API_BACKEND_URL=http://localhost:8000
SERVICE_TOKEN=dev-token
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/botsquad_grafo0
LOG_LEVEL=INFO
```

---

## 3. Arrancar el servicio

```bash
uv run uvicorn grafo_0.app:app --host 0.0.0.0 --port 8002 --reload
```

Verificar:

```bash
curl http://localhost:8002/health
# {"status":"ok"}

curl http://localhost:8002/metrics
# # HELP grafo_ejecuciones_total ...
```

---

## 4. Ejecutar suite de tests

```bash
uv run pytest --cov=grafo_0 --cov-fail-under=80 -q
```

Resultado esperado:

```
104 passed, 1 warning in ~33s
Total coverage: 82%+
```

---

## 5. Validación de calidad (CI)

```bash
uv run ruff check grafo_0/ tests/
uv run mypy --strict grafo_0/
```

Ambos deben completar con 0 errores.

---

## 6. Smoke test E2E (requiere servicio corriendo en :8002)

```bash
uv run python scripts/e2e_smoke.py
```

El script verifica:
- `GET /health` → 200 `{"status":"ok"}`
- `GET /metrics` → 200 con `Content-Type: text/plain`
- `GET /ready` → responde JSON con campo `checks` (200 o 503 según deps)
- WebSocket `/ws/features/test-feat-e2e` → conexión aceptada, cierre limpio

---

## 7. Arranque con Docker (PostgreSQL incluido)

```bash
# desde la raíz del proyecto
docker compose up postgresql -d
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/botsquad_grafo0 \
  uv run uvicorn grafo_0.app:app --port 8002
```

---

## Variables de entorno de referencia

| Variable | Default | Descripción |
|---|---|---|
| `OPENAI_API_KEY` | `""` | API key de OpenAI |
| `OPENAI_MODEL` | `gpt-4o` | Modelo LLM |
| `MCP_SERVER_URL` | `http://localhost:8001` | URL del MCP Server |
| `API_BACKEND_URL` | `http://localhost:8000` | URL del API backend |
| `SERVICE_TOKEN` | `""` | Token para `/internal/` |
| `DATABASE_URL` | `postgresql+asyncpg://...` | PostgreSQL checkpointer |
| `LOG_LEVEL` | `INFO` | Nivel de logs estructurados |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | `""` | OTLP endpoint (vacío = sin trazas) |
