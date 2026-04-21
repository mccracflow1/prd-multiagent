# INDEX — Especificaciones de Implementación botsquad-studio
> Generado por el Gestor de Proyecto. Referencia maestra para el equipo de desarrollo.

---

## Resumen Ejecutivo

| MVP | Nombre | Etapas | Estimación | Riesgo | Prerequisito |
|---|---|---|---|---|---|
| [MVP-00](SPEC-MVP-00-FOUNDATION.md) | Foundation Infrastructure | 4 | 80–105 h | 🔴 MEDIO | — |
| [MVP-01](SPEC-MVP-01-GRAFO-0-DIAGNOSTICO.md) | Grafo 0 — Diagnóstico | 3 | 40–55 h | 🔴 MEDIO | MVP-00 |
| [MVP-02](SPEC-MVP-02-GRAFO-1-ELICITACION.md) | Grafo 1 — Elicitación | 4 | 50–65 h | 🔴 ALTO | MVP-01 |
| [MVP-03](SPEC-MVP-03-GRAFO-2-DEFINICION-TECNICA.md) | Grafo 2 — Definición Técnica | 4 | 60–75 h | 🔴 ALTO | MVP-02 |
| [MVP-04](SPEC-MVP-04-GRAFO-3-GENERACION-HU.md) | Grafo 3 — Generación HU | 4 | 55–70 h | 🔴 MEDIO | MVP-03 |
| [MVP-05](SPEC-MVP-05-GRAFO-4-GENERACION-PRD.md) | Grafo 4 — Generación PRD | 5 | 65–80 h | 🔴 ALTO | MVP-04 |
| [MVP-06](SPEC-MVP-06-VISOR-ARTEFACTOS.md) | Visor Artefactos | 2 | 30–40 h | 🟢 BAJO | MVP-05 |
| **TOTAL** | | **26 etapas** | **380–490 h** | | |

---

## Mapa de Etapas por MVP

### MVP-00: Foundation (4 etapas)

```
Etapa 1 (20-25h): Infraestructura + BD      ← Base de todo
Etapa 2 (25-30h): Main API (FastAPI)         ← Paralela con Etapa 3
Etapa 3 (20-25h): MCP Server                ← Paralela con Etapa 2
Etapa 4 (15-25h): Angular Portal Base        ← Depende de Etapa 2
```

### MVP-01: Grafo 0 — Diagnóstico (3 etapas)

```
Etapa 1 (12-15h): API Endpoints + MCP Tools  ← Depende de MVP-00
Etapa 2 (18-25h): LangGraph Grafo 0          ← Paralela con Etapa 3
Etapa 3 (10-15h): Angular S2                 ← Paralela con Etapa 2
```

### MVP-02: Grafo 1 — Elicitación (4 etapas)

```
Etapa 1 (12-15h): API Endpoints + MCP Tools
Etapa 2 (15-20h): Workers (8 sub-agentes)    ← Parcialmente paralela con Etapa 3
Etapa 3 (10-12h): Loop de Rondas + Sub Crítico
Etapa 4 (13-18h): Angular S3/S4
```

### MVP-03: Grafo 2 — Definición Técnica (4 etapas)

```
Etapa 1 (15-20h): DB + API Endpoints          ← Paralela con Etapa 2
Etapa 2 (10-12h): MCP Tools                   ← Paralela con Etapa 1
Etapa 3 (20-25h): LangGraph Grafo 2
Etapa 4 (15-18h): Angular S5/S6/S7
```

### MVP-04: Grafo 3 — Generación HU (4 etapas)

```
Etapa 1 (12-15h): DB + API Endpoints
Etapa 2 (10-12h): MCP Tools
Etapa 3 (20-25h): LangGraph Grafo 3 (Sub Planificador + Workers + Loop HU)
Etapa 4 (13-18h): Angular S8/S9
```

### MVP-05: Grafo 4 — Generación PRD (5 etapas)

```
Etapa 1 (15-18h): DB + API Endpoints
Etapa 2 (10-12h): MCP Tools
Etapa 3 (18-22h): Workers (7) + Sub Consistencia
Etapa 4 (12-14h): Sub Crítico + Sub Redactor + HITL Loop
Etapa 5 (12-16h): Angular S9/S10/S11
```

### MVP-06: Visor Artefactos (2 etapas)

```
Etapa 1 (8-10h):  API Agregador + Export ZIP
Etapa 2 (22-30h): Angular S12 (4 tabs + acciones globales)
```

---

## Convenciones de Nomenclatura

### Puertos de Microservicios

| Servicio | Puerto |
|---|---|
| main-api | 8000 |
| grafo-0 | 8001 |
| grafo-1 | 8002 |
| grafo-2 | 8003 |
| grafo-3 | 8004 |
| grafo-4 | 8005 |
| mcp-server | 8010 |
| portal-frontend | 4200 |
| postgres | 5432 |
| pgadmin | 5050 |

### Thread IDs por Grafo

| Grafo | `thread_id` | Motivo |
|---|---|---|
| Grafo 0 — Fase 0 | `evalId` | Feature no existe en BD aún |
| Grafo 0 — Fases 1 y 2 | `featureId` | Feature creada tras veredicto VIABLE |
| Grafo 1 | `featureId` | |
| Grafo 2 | `featureId` | |
| Grafo 3 | `featureId` | |
| Grafo 4 | **`prdId`** | N invocaciones paralelas posibles por feature |

### Tipos de InterruptHITL por Grafo

| Grafo | Interrupts |
|---|---|
| Grafo 0 | `VIABILIDAD_REVISION`, `DIAGNOSTICO_REVISION`, `COMPRENSION_REVISION` |
| Grafo 1 | `TANDA_PREGUNTAS`, `GI_BORRADOR_LISTO` |
| Grafo 2 | `TANDA_PREGUNTAS`, `GI_REVISION` |
| Grafo 3 | `PLAN_REVISION`, `HU_REVISION`, `HU_SET_LISTO` |
| Grafo 4 | `PRD_REVISION` |

---

## Reglas Inviolables (Aplican a Todos los MVPs)

### 1. Separación de Canales

```
Canal APLICACIÓN:   Frontend ↔ Main API (puerto 8000) ↔ PostgreSQL
Canal AGENTE:       LangGraph ↔ MCP Server (puerto 8010) ↔ PostgreSQL
```

- Agentes **nunca** llaman al Main API ni a SQL directamente
- Frontend **nunca** llama al MCP Server
- Transiciones de estado automáticas: grafo → `POST /internal/features/{fid}/estado` con `X-Service-Token`

### 2. ACL por Grafo (resumen)

| Grafo | Puede ESCRIBIR en MCP |
|---|---|
| Grafo 0 | `SE_VIAB`, `SE_DIAG`, `SE_COMP`, `CONTEXTO_SESION`, `InterruptHITL` |
| Grafo 1 | `GI_BORRADOR`, `SESION_ELICITACION`, `TANDA_PREGUNTAS`, `RESPUESTA_HUMANO`, `CONTEXTO_SESION`, `InterruptHITL` |
| Grafo 2 | `GI_FINAL`, `COMPONENTE_TECNICO`, `ADR` (FORMAL+DECISION), `NFR`, `SESION_TECNICA`, `TANDA_PREGUNTAS`, `RESPUESTA_HUMANO`, `CONTEXTO_SESION`, `InterruptHITL` |
| Grafo 3 | `PLAN_DESARROLLO`, `HISTORIA_USUARIO`, `ADR` (solo DECISION), `CONTEXTO_SESION`, `InterruptHITL` |
| Grafo 4 | `PRD`, `ADR` (solo DECISION), `CONTEXTO_SESION`, `InterruptHITL` |
| Todos | `ADR` — LECTURA de todos los alcances |

### 3. Transiciones de Estado en BD

Solo la Main API ejecuta `UPDATE feature SET estado_flujo=...`. Los grafos señalizan via HTTP con service token. El LT/PO confirman via `PATCH /features/{fid}/estado` desde el portal.

### 4. Formato TOON

Todas las respuestas de **lectura** de herramientas MCP se comprimen a TOON antes de enviarse al LLM. Las **escrituras** aceptan JSON estándar.

---

## Flujo SSE HITL (Aplica a Todos los MVPs)

```
Grafo escribe InterruptHITL via MCP Tool
    │
    ▼
MCP emite SSE → GET /mcp/sse/interrupts
    │
    ▼
Main API (MCPSSEClient) recibe evento → SSEManager.emit(channel_id, ...)
    │
    ▼
Portal (EventSource) → GET /features/{fid}/hitl/stream
    │
    ▼ (usuario responde)
Portal → POST /features/{fid}/hitl/responder { interrupt_id, respuesta }
    │
    ▼
API: UPDATE interrupt_hitl SET estado=RESPONDIDO
API: add_task(reanudar_grafo_N, thread_id, interrupt_id, respuesta)
    │
    ▼
LangGraph: ainvoke(Command(resume={...}), config={thread_id})
```

---

## Invariantes del Sistema

| Invariante | Verificado por | Consecuencia si falla |
|---|---|---|
| `GI Borrador.itemsAbiertos == []` al consolidar | Tool `crear_gi_borrador` | Error del grafo — no persiste |
| `GI Final.itemsAbiertos == []` al consolidar | Tool `crear_gi_final` | Error del grafo — no persiste |
| `NFR.valor` es float (no string) | Tool `crear_nfr` | HTTP 400 del MCP |
| ADR FORMAL tiene ≥2 alternativas | Tool `crear_adr` | HTTP 400 del MCP |
| `GI Borrador.itemsAbiertos == []` antes de `ELICITACION_COMPLETADA` | `PATCH /estado` | HTTP 422 de la API |
| Todas las HUs en `APROBADA` antes de `HU_APROBADAS` | `PATCH /estado` | HTTP 422 de la API |
| Todas las HUs en `CON_PRD` antes de `LISTA_PARA_DESARROLLO` | `PATCH /estado` | HTTP 422 de la API |
| DSR checklist completo antes de `REQ_TECNICOS_APROBADOS` | `PATCH /estado` | HTTP 422 con `item_fallido` |
| `X-Service-Token` en endpoints `/internal/` | Middleware de la API | HTTP 401 |

---

## Criterios de "Listo para el Siguiente MVP"

Antes de pasar al siguiente MVP, TODOS los ítems del checklist global del MVP actual deben estar marcados ✓.

Los checklists están al final de cada spec en la sección **"Checklist Global de MVP-XX"**.

---

## Estructura de Archivos Generados

```
plan/specs/
├── INDEX.md                                    ← Este archivo
├── SPEC-MVP-00-FOUNDATION.md                   ← 4 etapas, 80-105h
├── SPEC-MVP-01-GRAFO-0-DIAGNOSTICO.md          ← 3 etapas, 40-55h
├── SPEC-MVP-02-GRAFO-1-ELICITACION.md          ← 4 etapas, 50-65h
├── SPEC-MVP-03-GRAFO-2-DEFINICION-TECNICA.md   ← 4 etapas, 60-75h
├── SPEC-MVP-04-GRAFO-3-GENERACION-HU.md        ← 4 etapas, 55-70h
├── SPEC-MVP-05-GRAFO-4-GENERACION-PRD.md       ← 5 etapas, 65-80h
└── SPEC-MVP-06-VISOR-ARTEFACTOS.md             ← 2 etapas, 30-40h
```

Cada spec contiene:
- Metadatos del MVP (estado entrada/salida, riesgo, prerequisitos)
- Descomposición en etapas con estimación individual
- Tareas atómicas con checkboxes por etapa
- Criterios de aceptación por etapa
- Checklist global del MVP

---

*Generado como plan de ejecución. Actualizar checklists conforme avance el desarrollo.*
