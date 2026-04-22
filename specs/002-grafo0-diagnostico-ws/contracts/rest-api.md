# Contract: REST API — Grafo 0 Service

**Service**: `grafo_0_diagnostico`  
**Base URL**: `http://grafo0-service:8002` (interno) | `https://api.botsquad.internal/grafo0` (via gateway)  
**Version**: 1.0.0  
**Date**: 2026-04-22

---

## Endpoints expuestos por este servicio

### 1. POST /features/{feature_id}/hitl/responder

Entrega la respuesta del PO a un interrupt HITL activo. Reanuda el grafo.

**Request**:

```http
POST /features/{feature_id}/hitl/responder
Content-Type: application/json

{
  "interrupt_id": "a3f4b2c1-1234-5678-9abc-def012345678",
  "tipo": "CORRECCION",
  "payload": {
    "correcciones": "El portal debe mostrar también facturas de empresas del grupo, no solo personales."
  }
}
```

**Tipos de respuesta** (`tipo`):

| tipo | Cuándo usarlo | payload requerido |
|---|---|---|
| `CORRECCION` | PO quiere modificar el diagnóstico o comprensión | `{ "correcciones": string }` |
| `CONFIRMACION` | PO confirma el diagnóstico sin cambios (avanza a Fase 1) | `{}` |
| `APROBACION` | PO aprueba la comprensión (el grafo termina con éxito) | `{}` |
| `ABANDONO` | PO abandona — grafo termina sin artefactos | `{}` |

**Response 200 — ACEPTADO**:
```json
{
  "status": "ACEPTADO",
  "interrupt_id": "a3f4b2c1-1234-5678-9abc-def012345678",
  "mensaje": "Respuesta registrada. El grafo reanudará la ejecución."
}
```

**Response 200 — DUPLICADO_IGNORADO** (FR-024):
```json
{
  "status": "DUPLICADO_IGNORADO",
  "interrupt_id": "a3f4b2c1-1234-5678-9abc-def012345678",
  "mensaje": "Este interrupt ya fue respondido. La respuesta fue ignorada."
}
```

El evento `RESPUESTA_DUPLICADA_IGNORADA` también se emite por WebSocket al cliente que hizo esta request.

**Response 422 — Validación**:
```json
{
  "detail": [
    { "loc": ["body", "tipo"], "msg": "Input should be 'CORRECCION', 'CONFIRMACION', 'APROBACION' or 'ABANDONO'", "type": "literal_error" }
  ]
}
```

**Response 404 — Feature no encontrada**:
```json
{ "detail": "Feature no encontrada o no está en estado DIAGNOSTICANDO" }
```

---

### 2. GET /health

Liveness check. Responde inmediatamente.

```http
GET /health

200 OK
{ "status": "ok" }
```

---

### 3. GET /ready

Readiness check. Verifica conectividad con PostgreSQL y MCP Server.

```http
GET /ready

200 OK
{
  "status": "ready",
  "checks": {
    "postgresql": "ok",
    "mcp_server": "ok"
  }
}

503 Service Unavailable
{
  "status": "not_ready",
  "checks": {
    "postgresql": "error: connection refused",
    "mcp_server": "ok"
  }
}
```

---

## Endpoint consumido por este servicio (API Backend)

### POST /internal/features/{feature_id}/estado

El grafo llama a este endpoint al aprobar el PO la comprensión, para señalizar la transición a `ELICITANDO`.

```http
POST /internal/features/{feature_id}/estado
X-Service-Token: {SERVICE_TOKEN}
Content-Type: application/json

{
  "estado": "ELICITANDO"
}
```

**Response esperada del API Backend**:
```http
200 OK
{ "feature_id": "...", "estado": "ELICITANDO", "actualizado_en": "..." }
```

**Response de error (el grafo debe manejar)**:
```http
401 Unauthorized   → SERVICE_TOKEN inválido o expirado
422 Unprocessable  → Transición de estado inválida (no debería ocurrir si el flujo es correcto)
503 Service Unavailable → API backend no disponible
```

**Estrategia de error**: Si el API backend retorna error, el grafo emite `GRAFO_ERROR` por WebSocket con `nodo: "señalizar_elicitando"` y termina. La feature queda en `DIAGNOSTICANDO` (estado del grafo guardado en checkpointer — se puede re-intentar si se re-dispara el grafo).

---

## Contrato hacia API Backend (gestión de features)

Estos endpoints del API Backend son consumidos por el portal Angular, no por el grafo. Se documentan aquí como referencia de la interfaz de datos de dominio.

### GET /features/{feature_id}/diagnostico

Sirve el estado actual de SE_DIAG y SE_COMP para la pantalla S2 del portal.

```http
GET /features/{feature_id}/diagnostico

200 OK
{
  "feature_id": "...",
  "estado_flujo": "DIAGNOSTICANDO",
  "se_diag": { ... } | null,
  "se_comp": { ... } | null,
  "interrupt_activo": {
    "interrupt_id": "...",
    "tipo": "DIAGNOSTICO_REVISION",
    "estado": "ESPERANDO_RESPUESTA"
  } | null
}
```

### PATCH /features/{feature_id}

Actualiza `titulo_idea` y/o `descripcion_idea` cuando el PO corrige la idea original en Fase 0 (FR-020).

```http
PATCH /features/{feature_id}
Authorization: Bearer {JWT_USUARIO}
Content-Type: application/json

{
  "titulo_idea": "Nuevo título corregido",
  "descripcion_idea": "Descripción corregida por el PO"
}
```

El grafo señaliza esta actualización al API backend via el mismo mecanismo interno cuando detecta cambios en el payload original durante la revisión HITL.
