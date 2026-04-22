# Contract: WebSocket Protocol — Grafo 0

**Service**: `grafo_0_diagnostico`  
**Endpoint**: `WS /ws/features/{feature_id}`  
**Version**: 1.0.0  
**Date**: 2026-04-22

---

## Overview

El servicio `grafo_0_diagnostico` expone un endpoint WebSocket por `feature_id`. El portal mantiene esta conexión activa durante toda la ejecución del Grafo 0. Todos los eventos del grafo se entregan por este canal en tiempo real.

**Sin autenticación**: El `feature_id` en la URL actúa como identificador de acceso. La seguridad de perímetro es responsabilidad del API gateway.

---

## Conexión

```
WS ws://{host}/ws/features/{feature_id}
```

**Parámetros de path**:
- `feature_id` (string, UUID v4) — Identificador único de la feature

**Handshake**: El servidor acepta la conexión WebSocket estándar (HTTP 101 Switching Protocols). No requiere headers adicionales.

**Comportamiento al conectar** (FR-023): Inmediatamente después de aceptar la conexión, el servidor empuja el interrupt HITL activo para esa feature (si existe), sin necesidad de que el cliente lo solicite. Aplica tanto a conexión inicial como a reconexiones.

---

## Protocolo de mensajes

### Dirección: Servidor → Cliente (eventos del grafo)

Todos los mensajes son JSON con la estructura base:

```json
{
  "tipo_evento": "string",
  "feature_id": "string (UUID)",
  "timestamp": "string (ISO 8601)",
  "payload": { }
}
```

#### GRAFO_INICIADO

Emitido cuando el grafo comienza a ejecutarse.

```json
{
  "tipo_evento": "GRAFO_INICIADO",
  "feature_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-04-22T10:30:00.000Z",
  "payload": {
    "fase": "PRE_VALIDACION"
  }
}
```

---

#### ANALIZANDO

Emitido durante generación LLM (streaming de tokens). Puede recibirse múltiples veces consecutivas.

```json
{
  "tipo_evento": "ANALIZANDO",
  "feature_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-04-22T10:30:01.000Z",
  "payload": {
    "nodo": "analizar_idea",
    "token": "Detecté un vacío de información "
  }
}
```

`nodo` puede ser: `"analizar_idea"`, `"elaborar_comprension"`, `"aplicar_corr_diag"`, `"aplicar_corr_comp"`

---

#### CONTENIDO_INVALIDO

Emitido cuando el payload de la feature no constituye una idea de software. El grafo pausa esperando reformulación.

```json
{
  "tipo_evento": "CONTENIDO_INVALIDO",
  "feature_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-04-22T10:30:02.000Z",
  "payload": {
    "interrupt_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
    "motivo": "El contenido ingresado no corresponde a una idea de desarrollo de software.",
    "ejemplo_esperado": "Portal de autogestión de facturas — permitir al cliente descargar, disputar y pagar facturas desde la web.",
    "intento": 1,
    "intentos_restantes": 2
  }
}
```

---

#### DIAGNOSTICO_LISTO

Emitido cuando el Orquestador completa el análisis de Fase 0 y el grafo pausa en `DIAGNOSTICO_REVISION`.

```json
{
  "tipo_evento": "DIAGNOSTICO_LISTO",
  "feature_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-04-22T10:30:15.000Z",
  "payload": {
    "interrupt_id": "a3f4b2c1-1234-5678-9abc-def012345678",
    "se_diag": {
      "vaciosDetectados": [
        { "area": "Roles de usuario", "descripcion": "No se especifica qué roles tienen acceso a esta funcionalidad." }
      ],
      "supuestosImplicitos": [
        { "supuesto": "El cliente tiene cuenta activa", "riesgo": "Si aplica a usuarios sin cuenta, incluye flujo de registro." }
      ],
      "contradiccionesDetectadas": [],
      "evaluacionAlcance": {
        "tipo": "FEATURE",
        "justificacion": "Alcance acotado y valor de usuario directo identificable.",
        "recomendacion": null
      },
      "conflictosADR": [],
      "correccionesPO": null
    }
  }
}
```

---

#### INTERRUPT_HITL

Evento genérico de pausa HITL. Emitido cuando el grafo está esperando respuesta del PO. También emitido al reconectar si hay un interrupt activo (FR-023).

```json
{
  "tipo_evento": "INTERRUPT_HITL",
  "feature_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-04-22T10:30:15.000Z",
  "payload": {
    "interrupt_id": "a3f4b2c1-1234-5678-9abc-def012345678",
    "tipo": "DIAGNOSTICO_REVISION",
    "estado": "ESPERANDO_RESPUESTA",
    "payload_interrupt": { }
  }
}
```

`tipo` puede ser: `"CONTENIDO_INVALIDO"`, `"DIAGNOSTICO_REVISION"`, `"COMPRENSION_REVISION"`

---

#### DIAGNOSTICO_ACTUALIZADO

Emitido cuando el PO envió correcciones y el grafo actualizó el SE_DIAG. Misma estructura que `DIAGNOSTICO_LISTO` con `"es_actualizacion": true`.

```json
{
  "tipo_evento": "DIAGNOSTICO_ACTUALIZADO",
  "feature_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-04-22T10:35:00.000Z",
  "payload": {
    "interrupt_id": "b5e6c3d2-2345-6789-abcd-ef0123456789",
    "es_actualizacion": true,
    "se_diag": { }
  }
}
```

---

#### COMPRENSION_LISTA

Emitido cuando el Orquestador completa la Fase 1 y el grafo pausa en `COMPRENSION_REVISION`.

```json
{
  "tipo_evento": "COMPRENSION_LISTA",
  "feature_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-04-22T10:40:00.000Z",
  "payload": {
    "interrupt_id": "c7d8e4f3-3456-789a-bcde-f01234567890",
    "se_comp": {
      "queSeVaAConstruir": "Módulo de exportación de reportes de facturación...",
      "objetivoNegocio": "Reducir llamadas al call center por consultas de factura...",
      "valorEntregado": "El cliente puede descargar su factura sin asistencia...",
      "alcance": "Descarga PDF/CSV de facturas de los últimos 12 meses...",
      "fueraDeAlcance": "Pago de facturas, disputa de cargos...",
      "dependenciasConocidas": [
        { "nombre": "Billing Core API", "tipo": "SERVICIO", "descripcion": "Fuente de datos de facturación" }
      ],
      "correccionesPO": null
    }
  }
}
```

---

#### COMPRENSION_ACTUALIZADA

Misma estructura que `COMPRENSION_LISTA` con `"es_actualizacion": true`.

---

#### GRAFO_COMPLETADO

Emitido cuando el PO aprobó la comprensión y el grafo señalizó `ELICITANDO` al API backend.

```json
{
  "tipo_evento": "GRAFO_COMPLETADO",
  "feature_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-04-22T10:50:00.000Z",
  "payload": {
    "estado_siguiente": "ELICITANDO",
    "mensaje": "Comprensión aprobada. El equipo de elicitación puede iniciar."
  }
}
```

---

#### GRAFO_TERMINADO_SIN_ARTEFACTOS

Emitido cuando el PO abandonó o agotó los 3 intentos de contenido inválido.

```json
{
  "tipo_evento": "GRAFO_TERMINADO_SIN_ARTEFACTOS",
  "feature_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-04-22T10:31:00.000Z",
  "payload": {
    "motivo": "ABANDONO_PO",
    "mensaje": "La feature queda en estado DIAGNOSTICANDO. Puede reformularse desde la pantalla de creación."
  }
}
```

`motivo` puede ser: `"ABANDONO_PO"`, `"LIMITE_REFORMULACIONES"`

---

#### GRAFO_ERROR

Emitido cuando el grafo falla irrecuperablemente tras 3 reintentos LLM.

```json
{
  "tipo_evento": "GRAFO_ERROR",
  "feature_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-04-22T10:32:00.000Z",
  "payload": {
    "nodo": "analizar_idea",
    "error": "LLM no disponible tras 3 reintentos",
    "reintentos": 3,
    "mensaje": "El grafo terminó con error. La feature queda en DIAGNOSTICANDO para re-disparo manual."
  }
}
```

---

#### RESPUESTA_DUPLICADA_IGNORADA

Emitido al cliente que envió una respuesta tardía para un interrupt ya respondido (FR-024).

```json
{
  "tipo_evento": "RESPUESTA_DUPLICADA_IGNORADA",
  "feature_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-04-22T10:35:05.000Z",
  "payload": {
    "interrupt_id": "a3f4b2c1-1234-5678-9abc-def012345678",
    "mensaje": "Este interrupt ya fue respondido por otro cliente."
  }
}
```

---

### Dirección: Cliente → Servidor

El cliente WebSocket **no envía mensajes al servidor** por el canal WebSocket. Toda interacción del PO (respuestas HITL) se realiza via el endpoint REST:

```
POST /features/{feature_id}/hitl/responder
```

El WebSocket es **unidireccional** (servidor → cliente) excepto por el ping/pong de keepalive estándar del protocolo WebSocket.

---

## Ciclo de vida de la conexión

```
Cliente                          Servidor
  │                                 │
  │── WS CONNECT ───────────────────►│  HTTP 101
  │                                 │
  │◄── INTERRUPT_HITL activo ───────│  (si existe, push inmediato — FR-023)
  │                                 │
  │       [grafo ejecutando]        │
  │◄── GRAFO_INICIADO ─────────────│
  │◄── ANALIZANDO (streaming) ─────│
  │◄── DIAGNOSTICO_LISTO ──────────│
  │                                 │  [grafo pausado en interrupt]
  │  [PO responde via REST POST]   │
  │                                 │◄── /hitl/responder
  │◄── DIAGNOSTICO_ACTUALIZADO ────│  (si CORRECCION)
  │  o                             │
  │◄── COMPRENSION_LISTA ──────────│  (si CONFIRMACION → avanza Fase 1)
  │◄── COMPRENSION_ACTUALIZADA ────│  (si CORRECCION en Fase 1)
  │  o                             │
  │◄── GRAFO_COMPLETADO ───────────│  (si APROBACION → fin)
  │                                 │
  │── WS CLOSE ────────────────────►│
```

---

## Garantías de entrega

- **Orden**: Los eventos se emiten en orden de ejecución del grafo. No hay reordenamiento.
- **Sin duplicados bajo condiciones normales**: Cada evento se emite una vez. Si el cliente reconecta, solo se empuja el interrupt activo (no el historial completo).
- **Latencia**: < 2 segundos desde generación hasta entrega al cliente (SC-004, US4-AC2).
- **Sin acknowledgment**: El protocolo es fire-and-forget. El servidor no espera confirmación del cliente para continuar la ejecución.

---

## Reconexión

El cliente debe implementar lógica de reconexión automática con backoff exponencial. Al reconectar:
1. El servidor acepta la conexión normalmente.
2. El servidor empuja automáticamente el interrupt HITL activo (si existe), con su contenido completo.
3. El cliente no necesita solicitar el estado explícitamente ni distinguir entre conexión inicial y reconexión.

**Límite de reconexión recomendado**: El cliente debería poder reconectar y recibir el estado activo en < 5 segundos (SC-006).

---

## Errores de conexión WebSocket

| Código WS | Significado | Acción del cliente |
|---|---|---|
| 1000 | Cierre normal (grafo terminó) | No reconectar |
| 1001 | Server going away (restart) | Reconectar con backoff |
| 1011 | Error interno del servidor | Reconectar con backoff (máx 3 intentos) |
| 4004 | `feature_id` inválido o no encontrado | No reconectar — mostrar error al PO |
