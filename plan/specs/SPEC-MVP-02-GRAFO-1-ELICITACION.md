# SPEC-MVP-02: Grafo 1 — Elicitación Funcional
> **Gestor de Proyecto** — Especificación Detallada de Implementación

| Campo | Valor |
|---|---|
| **MVP** | MVP-02 |
| **Estado Entrada** | `ELICITANDO` (SE_DIAG + SE_COMP confirmados por PO en MCP) |
| **Estado Salida** | `GI_BORRADOR` (auto-avance tras `ELICITACION_COMPLETADA`) |
| **Estimación Total** | 50–65 h |
| **Riesgo** | 🔴 ALTO |
| **Actor HITL** | PO (Product Owner) |
| **Pantallas Portal** | S3 · ELICITANDO (Frame `O81eT`) — S4 · ELICITACION_COMPLETADA (Frame `1yvU1`) |
| **Prerequisito** | MVP-01 completado y verificado |
| **Referencia** | `plan/agents/AGENT-MVP-02-GRAFO-1-ELICITACION.md` |

---

## Concepto Clave: Workers Condicionales

```
Siempre activos: Sub Funcional, Sub LT, Sub PO
Condicionales:   Sub UX, Sub Datos, Sub Impacto, Sub Legal, Sub Contexto
Único interrupt: TANDA_PREGUNTAS (durante todo el loop)
```

El Orquestador evalúa el alcance de la feature antes de la primera ronda y produce un **plan de activación** (ACTIVO / EXCLUIDO por worker). Solo los workers ACTIVOS generan preguntas; sus criterios de completitud aplican en el Sub Crítico. Los workers EXCLUIDOS tienen sus criterios marcados como N/A.

---

## Descomposición en Etapas

```
Etapa 1 → Etapa 2 → Etapa 3 → Etapa 4
API+MCP   Workers   Loop+SubC  Angular S3/S4
(12-15h)  (15-20h)  (10-12h)   (13-18h)
```

---

## Etapa 1 — API Endpoints + Herramientas MCP

**Objetivo:** Contratos HTTP y herramientas MCP que Grafo 1 necesita.

**Estimación:** 12–15 h  
**Responsable sugerido:** Backend Dev #1  
**Prerequisito:** MVP-01 Etapa 1 completada

### Tareas

#### 1.1 Verificaciones en shared-core

- [ ] Confirmar que `ArtefactoMemoriaAgente.tipo_artefacto` incluye: `GI_BORRADOR`, `SESION_ELICITACION`, `CONTEXTO_SESION`, `TANDA_PREGUNTAS`, `RESPUESTA_HUMANO`
- [ ] Si faltan, generar migración Alembic

#### 1.2 Endpoints Main API para Grafo 1

- [ ] **`GET /features/{fid}/sesion-elicitacion/activa`**:
  ```
  SELECT sesion_elicitacion WHERE feature_id=fid AND estado_sesion=ACTIVA LIMIT 1
  Retorna: { id, tipo, estado_sesion, ronda_actual, creado_en } o null
  ```

- [ ] **`GET /features/{fid}/gi`**:
  ```
  SELECT artefacto_memoria_agente WHERE feature_id=fid
    AND tipo_artefacto=GI_BORRADOR ORDER BY version DESC LIMIT 1
  Retorna: payload del GI Borrador (JSON deserializado) + { nfrs: [], adrs: [], componentesTecnicos: [] }
  ```

- [ ] **`PATCH /features/{fid}/estado`** — ampliar para `ELICITACION_COMPLETADA`:
  ```
  Body: { estado_flujo: "ELICITACION_COMPLETADA", gi_artefacto_id: UUID }
  Lógica (en una transacción):
    1. Validar que gi_artefacto_id existe en artefactos_memoria_agente con tipo=GI_BORRADOR
    2. UPDATE feature SET estado_flujo=ELICITACION_COMPLETADA
    3. UPDATE sesion_elicitacion SET estado_sesion=CERRADA, cerrada_en=now
       WHERE feature_id=fid AND tipo=ELICITACION AND estado_sesion=ACTIVA
    4. Auto-avance inmediato: UPDATE feature SET estado_flujo=GI_BORRADOR, gi_artefacto_id=?
  HTTP 422 si gi_artefacto_id no existe o no es de tipo GI_BORRADOR
  ```

- [ ] **Función `lanzar_grafo_1`** en `services/grafos.py`:
  ```python
  async def lanzar_grafo_1(feature_id: str):
      await client.post("http://grafo-1:8002/grafo-1/invocar",
                        json={"feature_id": feature_id})
  ```

- [ ] **Función `reanudar_grafo_1`** en `services/grafos.py`:
  ```python
  async def reanudar_grafo_1(thread_id: str, interrupt_id: str, respuestas: dict):
      await client.post("http://grafo-1:8002/grafo-1/reanudar",
                        json={"thread_id": thread_id, "interrupt_id": interrupt_id,
                              "respuestas": respuestas})
  ```

#### 1.3 Herramientas MCP para Grafo 1

- [ ] **Tool `leer_diagnostico_y_comprension`** (ya en Etapa 1 MVP-01, verificar):
  ```
  Params: feature_id
  Retorna: TOON con SE_DIAG + SE_COMP más recientes
  ACL: todos los grafos pueden leer
  ```

- [ ] **Tool `crear_sesion_elicitacion`**:
  ```
  ACL: GRAFO_1
  Params: feature_id, tipo=ELICITACION, ronda_actual=1
  Acción: INSERT artefacto + INSERT sesion_elicitacion en BD
  Retorna: { sesion_id }
  ```

- [ ] **Tool `crear_tanda_preguntas`**:
  ```
  ACL: GRAFO_1
  Params: sesion_id, orden, preguntas_json: [{id, texto, subagente, categoria, prioridad}]
  Acción: INSERT tanda_preguntas en BD
  Retorna: TOON { tanda_id, orden }
  ```

- [ ] **Tool `registrar_respuesta_humano`**:
  ```
  ACL: GRAFO_1
  Params: tanda_id, autor_rol=PO, contenido
  Acción: INSERT respuesta_humano en BD
  ```

- [ ] **Tool `leer_sesion_completa`**:
  ```
  Params: feature_id
  Retorna: TOON con SesionElicitacion + TandaPreguntas[] + RespuestaHumano[]
  (historial completo comprimido en TOON)
  ```

- [ ] **Tool `avanzar_ronda`**:
  ```
  ACL: GRAFO_1
  Params: sesion_id
  Acción: UPDATE sesion_elicitacion SET ronda_actual=ronda_actual+1
  ```

- [ ] **Tool `crear_gi_borrador`**:
  ```
  ACL: GRAFO_1
  Params: feature_id, gi_payload (JSON completo con itemsAbiertos=[])
  Invariante: verificar que itemsAbiertos está vacío; lanzar error si no
  Acción: INSERT artefacto_memoria_agente { tipo=GI_BORRADOR, version=N+1 }
  Retorna: { artefacto_id, version }
  ```

- [ ] **Tool `crear_interrupt_tanda_preguntas`** (Grafo 1):
  ```
  ACL: GRAFO_1
  Params: feature_id, tanda_id, preguntas[]
  Acción: INSERT interrupt_hitl { tipo=TANDA_PREGUNTAS }
          Emite SSE al canal feature_id
  ```

- [ ] **Tool `crear_interrupt_gi_borrador_listo`**:
  ```
  ACL: GRAFO_1
  Params: feature_id, gi_artefacto_id
  Acción: INSERT interrupt_hitl { tipo=GI_BORRADOR_LISTO }
          Emite SSE al canal feature_id
  ```

### Criterios de Aceptación — Etapa 1

- [ ] `GET /features/{fid}/gi` retorna GI Borrador cuando existe
- [ ] `GET /features/{fid}/sesion-elicitacion/activa` retorna sesión activa
- [ ] `PATCH ELICITACION_COMPLETADA` con gi_artefacto_id válido cierra sesión y auto-avanza a `GI_BORRADOR`
- [ ] `PATCH ELICITACION_COMPLETADA` sin gi_artefacto_id válido retorna HTTP 422
- [ ] Tools MCP: `crear_gi_borrador` falla si `itemsAbiertos != []`
- [ ] Tool `crear_interrupt_tanda_preguntas` persiste y emite SSE

---

## Etapa 2 — Workers del Grafo 1

**Objetivo:** Implementar los 8 sub-agentes especializados.

**Estimación:** 15–20 h  
**Responsable sugerido:** Backend Dev #2  
**Prerequisito:** Etapa 1 completada

### Tareas

#### 2.1 Inicialización del microservicio

- [ ] `uv init grafo-1` en `/grafo-1`
- [ ] Instalar: `uv add langgraph langchain-openai langchain psycopg2-binary httpx fastapi uvicorn`
- [ ] Variable de entorno: `MAX_RONDAS_SIN_PROGRESO=3`
- [ ] Estructura:
  ```
  grafo-1/
  ├── app/
  │   ├── main.py
  │   ├── graph.py
  │   ├── state.py              ← Grafo1State TypedDict
  │   ├── nodes/
  │   │   ├── inicializar.py
  │   │   ├── ejecutar_ronda.py  ← Send API para workers
  │   │   ├── workers/
  │   │   │   ├── funcional.py
  │   │   │   ├── ux.py
  │   │   │   ├── datos.py
  │   │   │   ├── impacto.py
  │   │   │   ├── legal.py
  │   │   │   ├── po.py
  │   │   │   ├── contexto.py
  │   │   │   └── lt.py
  │   │   ├── sintetizar.py
  │   │   ├── sub_critico.py
  │   │   └── consolidar.py
  │   └── mcp_client.py
  └── pyproject.toml
  ```

#### 2.2 Definición del Estado

- [ ] `Grafo1State(TypedDict)`:
  ```python
  feature_id: str
  plan_activacion: dict[str, str]    # {worker: "ACTIVO"|"EXCLUIDO"}
  ronda_actual: int
  sesion_id: Optional[str]
  contexto_acumulado: str            # TOON string
  aportes_ronda: dict[str, str]      # {worker: aporte_toon}
  items_abiertos: list[dict]         # [{worker, criterio, descripcion}]
  rondas_sin_progreso: int
  interrupt_id: Optional[str]
  gi_artefacto_id: Optional[str]
  ```

#### 2.3 Plan de Activación — lógica del Orquestador

Criterios de activación condicional:

| Worker | Condición de activación |
|---|---|
| **Sub UX** | Feature tiene pantallas, flujos de usuario o interacciones visibles |
| **Sub Datos** | Feature crea/modifica/elimina entidades; persistencia no trivial |
| **Sub Impacto** | Feature afecta módulos ya desplegados o flujos de otros usuarios |
| **Sub Legal** | Feature involucra PII, datos financieros, consentimiento, retención, regulaciones |
| **Sub Contexto** | Feature tiene dependencias externas (APIs 3rd party, eventos, colas) |

- [ ] Implementar `evaluar_plan_activacion(se_diag_toon, se_comp_toon) -> dict` en `nodes/inicializar.py`
- [ ] Prompt para el LLM: analizar SE_DIAG + SE_COMP y decidir ACTIVO/EXCLUIDO para los 5 workers condicionales; justificar cada decisión
- [ ] Persistir plan via `upsert_contexto_sesion` en MCP

#### 2.4 Workers (8 implementaciones)

Para cada worker, implementar en su archivo respectivo:

```python
async def worker_X(state: WorkerState) -> WorkerOutput:
    """Genera aportes exclusivos desde la perspectiva de Sub X."""
    context = state["contexto_acumulado"]  # TOON del historial completo
    prompt = build_prompt_worker_X(context, state["items_abiertos_del_worker"])
    response = await llm.ainvoke(prompt)
    return {"worker": "Sub X", "aportes": response.content}
```

- [ ] **`worker_funcional.py`** — Reglas de negocio (restricción/derivación/proceso/disparador), casos de uso con condiciones de borde, criterios aceptación (MoSCoW), ambigüedades funcionales, dependencias entre requisitos
- [ ] **`worker_ux.py`** — Flujos de pantalla, estados UI (éxito/error/carga/vacío/sin permisos), interacciones no triviales, WCAG
- [ ] **`worker_datos.py`** — Entidades nuevas/modificadas, ownership, ciclo de vida, datos sensibles, impacto esquema BD
- [ ] **`worker_impacto.py`** — Módulos afectados, usuarios impactados, superficie de regresión, dependencias datos compartidos
- [ ] **`worker_legal.py`** — PII y consentimiento, retención/eliminación, auditoría, restricciones telecom
- [ ] **`worker_po.py`** — Coherencia con hoja de ruta, delimitación MVP, segmentación épico/feature/tarea, conflictos de prioridad
- [ ] **`worker_contexto.py`** — Dependencias externas (APIs/eventos/colas), flujo end-to-end, casos borde, compatibilidad contratos existentes
- [ ] **`worker_lt.py`** — Restricciones stack actual, componentes implicados alto nivel, riesgos técnicos tempranos, dependencias técnicas internas

### Criterios de Aceptación — Etapa 2

- [ ] Los 8 workers generan aportes estructurados (verificar con LLM mock)
- [ ] Workers condicionales no se instancian si están EXCLUIDOS en el plan de activación
- [ ] Cada worker recibe el contexto acumulado completo (no solo la última ronda)
- [ ] Los aportes de cada worker son distintos y no se solapan (verificar con prompt revisión)

---

## Etapa 3 — Loop de Rondas + Sub Crítico

**Objetivo:** El ciclo completo de preguntas-respuestas y la consolidación del GI Borrador.

**Estimación:** 10–12 h  
**Responsable sugerido:** Backend Dev #2  
**Prerequisito:** Etapa 2 completada

### Tareas

#### 3.1 Nodo `inicializar_sesion`

- [ ] Leer `SE_DIAG` + `SE_COMP` via MCP `leer_diagnostico_y_comprension`
- [ ] Evaluar plan de activación (llamar LLM según 2.3)
- [ ] Persistir plan en MCP via `upsert_contexto_sesion`
- [ ] Abrir sesión via `crear_sesion_elicitacion`
- [ ] Leer ADRs GLOBAL + PROYECTO via Tool ADR (solo lectura)
- [ ] Inicializar `contexto_acumulado` con SE_DIAG + SE_COMP + ADRs en TOON

#### 3.2 Nodo `ejecutar_ronda`

- [ ] Usar LangGraph Send API para despachar solo workers ACTIVOS:
  ```python
  from langgraph.types import Send
  return [Send("worker_X", {"contexto": state["contexto_acumulado"],
                             "items_abiertos": items_worker_X})
          for worker in workers_activos]
  ```
- [ ] En rondas sucesivas (ronda > 1): solo despachar workers con ítems abiertos en su criterio

#### 3.3 Nodo `sintetizar_ronda`

- [ ] Recopilar todos los aportes de los workers ACTIVOS de la ronda
- [ ] LLM sintetiza aportes en un contexto consolidado
- [ ] Persistir síntesis via `upsert_contexto_sesion` (actualiza el contexto acumulado)
- [ ] Llamar `avanzar_ronda` en MCP
- [ ] Actualizar `ronda_actual` en estado

#### 3.4 Nodo `sub_critico`

Los **10 criterios de completitud**:

| # | Criterio | Worker propietario |
|---|---|---|
| 1 | Reglas de negocio principales sin ambigüedades | Sub Funcional |
| 2 | Casos de uso + criterios aceptación preliminares cubiertos | Sub Funcional |
| 3 | Flujos de pantalla + todos estados UI mapeados | Sub UX |
| 4 | Entidades de datos, ownership y ciclo de vida definidos | Sub Datos |
| 5 | Superficie de regresión e impacto en features existentes | Sub Impacto |
| 6 | Requisitos legales/privacidad identificados (o descartados) | Sub Legal |
| 7 | Alcance MVP delimitado + coherencia con producto | Sub PO |
| 8 | Viabilidad técnica preliminar confirmada | Sub LT |
| 9 | Dependencias externas + flujos extremo a extremo mapeados | Sub Contexto |
| 10 | Sin preguntas sin respuesta de rondas anteriores | — (siempre) |

- [ ] Prompt del Sub Crítico: evalúa el contexto acumulado completo contra los 10 criterios (solo los de workers ACTIVOS; EXCLUIDOS = N/A)
- [ ] Output: `{ cerrados: [...], abiertos: [...], propone_cierre: bool }`
- [ ] Detectar rondas sin progreso: si los mismos ítems llevan `MAX_RONDAS_SIN_PROGRESO` rondas sin cerrarse → escalar con urgencia en el prompt de la siguiente ronda

#### 3.5 Nodo `generar_tanda_preguntas`

- [ ] Sub Crítico genera preguntas dirigidas solo a ítems abiertos
- [ ] Cada pregunta: `{ id, texto, subagente, categoria, prioridad: ALTA|MEDIA|BAJA }`
- [ ] Persistir via `crear_tanda_preguntas` en MCP
- [ ] Escribir `InterruptHITL TANDA_PREGUNTAS` en MCP via `crear_interrupt_tanda_preguntas`
- [ ] `interrupt()` — pausa el grafo

#### 3.6 Nodo `reanudar_con_respuestas`

- [ ] Leer respuesta del PO via `leer_interrupt_hitl`
- [ ] Persistir via `registrar_respuesta_humano` en MCP
- [ ] Marcar interrupt `PROCESADO` via `marcar_interrupt_procesado`
- [ ] Incorporar respuestas al contexto acumulado (actualizar `upsert_contexto_sesion`)
- [ ] → `ejecutar_ronda` (solo workers con ítems abiertos)

#### 3.7 Nodo `consolidar_gi_borrador`

Activado cuando Sub Crítico `propone_cierre = true`.

- [ ] Construir GI Borrador completo con todo el contexto acumulado:
  ```json
  {
    "descripcionFuncional": "...",
    "reglasNegocio": [...],
    "casosDeUso": [...],
    "criteriosAceptacionPreliminares": [...],
    "flujosUX": [...],          // si Sub UX activo
    "entidadesDatos": [...],    // si Sub Datos activo
    "impacto": {...},           // si Sub Impacto activo
    "requisitosLegales": [...], // si Sub Legal activo
    "alcanceMVP": "...",
    "dependenciasExternas": [...], // si Sub Contexto activo
    "itemsAbiertos": []  // DEBE ser vacío
  }
  ```
- [ ] Validar `itemsAbiertos == []` — si no, error del grafo
- [ ] Persistir via `crear_gi_borrador` en MCP
- [ ] Escribir `InterruptHITL GI_BORRADOR_LISTO` — pausa para revisión en S4
- [ ] `interrupt()` — pausa

#### 3.8 Nodo `confirmar_cierre`

- [ ] Leer respuesta del PO
- [ ] Si PO solicita ajustes: incorporar → regenerar GI (loop a `consolidar_gi_borrador`)
- [ ] Si PO confirma cierre: grafo termina (END). La API recibe `PATCH ELICITACION_COMPLETADA` del portal.

#### 3.9 Armar el StateGraph completo

- [ ] Definir el grafo en `graph.py` con todos los nodos y edges condicionales
- [ ] Edge condicional en Sub Crítico: `propone_cierre` → `consolidar_gi_borrador`, `else` → `generar_tanda_preguntas`
- [ ] Compilar con checkpointer: `thread_id = feature_id`
- [ ] FastAPI: `POST /grafo-1/invocar` + `POST /grafo-1/reanudar`

### Criterios de Aceptación — Etapa 3

- [ ] Grafo 1 arranca en puerto 8002 con checkpointer PostgreSQL
- [ ] El plan de activación se persiste en MCP antes de la primera ronda
- [ ] Workers EXCLUIDOS no ejecutan; sus criterios son N/A en Sub Crítico
- [ ] En rondas sucesivas, solo re-ejecutan workers con ítems abiertos
- [ ] `itemsAbiertos` del GI Borrador está vacío al consolidar (invariante verificado)
- [ ] GI Borrador legible via `GET /features/{fid}/gi`
- [ ] `PATCH ELICITACION_COMPLETADA + gi_artefacto_id` → `GI_BORRADOR` auto-avance

---

## Etapa 4 — Frontend Angular S3 y S4

**Objetivo:** Pantallas de Elicitación activa y confirmación de cierre.

**Estimación:** 13–18 h  
**Responsable sugerido:** Frontend Dev  
**Prerequisito:** Etapa 3 completada

### Tareas

#### 4.1 Servicios Angular para Grafo 1

- [ ] **`ElicitacionService`** (`src/app/services/elicitacion.service.ts`):
  ```typescript
  getSesionActiva(fid: string): Observable<SesionElicitacion | null>
    → GET /features/{fid}/sesion-elicitacion/activa
  getGiBorrador(fid: string): Observable<GiBorrador | null>
    → GET /features/{fid}/gi
  confirmarCierre(fid: string, giArtefactoId: string): Observable<Feature>
    → PATCH /features/{fid}/estado { estado_flujo: ELICITACION_COMPLETADA, gi_artefacto_id }
  ```
- [ ] **Extender `HitlService`** para manejar tipo `TANDA_PREGUNTAS` y `GI_BORRADOR_LISTO`

#### 4.2 Modelos TypeScript

- [ ] `interface SesionElicitacion` — `{ id, tipo, estado_sesion, ronda_actual, creado_en }`
- [ ] `interface TandaPreguntas` — `{ tanda_id, preguntas: Pregunta[] }`
- [ ] `interface Pregunta` — `{ id, texto, subagente, categoria, prioridad }`
- [ ] `interface GiBorrador` — (todos los campos del schema GI Borrador)

#### 4.3 Pantalla S3 — ElicitandoComponent

Ruta: `/features/:fid/elicitando`

**Panel izquierdo — Chat de Elicitación:**
- [ ] Suscribirse a SSE de `featureId` al iniciar
- [ ] Historial de rondas anteriores: acordeón colapsable por ronda (usar `GET /features/{fid}/sesion-elicitacion/activa` para obtener `ronda_actual`)
- [ ] Al recibir evento SSE `TANDA_PREGUNTAS`:
  - Mostrar preguntas agrupadas por `subagente`
  - Cada pregunta con badge de prioridad (ALTA=rojo, MEDIA=naranja, BAJA=gris)
  - Textarea individual por pregunta o textarea único de respuesta libre
  - Botón "Enviar Respuestas" → `POST /features/{fid}/hitl/responder { interrupt_id, respuestas }`
- [ ] Indicador de ronda actual: "Ronda N" en la cabecera del panel
- [ ] `SseStatusIndicatorComponent` activo mientras el grafo procesa

**Panel derecho — GI Borrador en construcción:**
- [ ] Polling cada 5s (o actualización por evento SSE `GI_BORRADOR_LISTO`) via `ElicitacionService.getGiBorrador(fid)`
- [ ] Secciones con estado visual:
  - Sección completa → fondo verde claro
  - En progreso → fondo amarillo claro
  - Pendiente → fondo gris claro
- [ ] Secciones a mostrar: Descripción Funcional, Reglas de Negocio, Casos de Uso, UX (si activo), Datos (si activo), Impacto (si activo)

**Barra de estado de sub-agentes:**
- [ ] Chips/badges mostrando qué workers están ACTIVOS en la ronda actual (leer del contexto de la sesión)

#### 4.4 Pantalla S4 — ElicitacionCompletadaComponent

Ruta: `/features/:fid/elicitacion-completada`

- [ ] Al recibir SSE `GI_BORRADOR_LISTO`: navegar automáticamente a S4
- [ ] **Informe de completitud**:
  - Total de rondas realizadas
  - Total de preguntas respondidas
  - Todos los criterios de completitud: ✓ Cerrado
  - Workers que participaron (ACTIVOS) vs. excluidos
- [ ] **Vista solo lectura del GI Borrador**: todas las secciones completas expandidas
- [ ] **Botón "Confirmar cierre de elicitación"**:
  - Llama `ElicitacionService.confirmarCierre(fid, giArtefactoId)`
  - Navega a S0 (dashboard)
- [ ] **Botón "Solicitar ajustes al borrador"**:
  - `POST /features/{fid}/hitl/responder { interrupt_id, tipo: AJUSTE, respuesta: <texto> }`
  - Vuelve a S3

### Criterios de Aceptación — Etapa 4

- [ ] Portal S3 recibe tandas de preguntas via SSE y las muestra agrupadas por sub-agente
- [ ] PO puede responder y enviar respuestas; el grafo retoma el procesamiento
- [ ] El GI Borrador aparece en el panel derecho y se actualiza con cada versión
- [ ] Al recibir `GI_BORRADOR_LISTO`: portal navega automáticamente a S4
- [ ] En S4, botón "Confirmar cierre" → `PATCH ELICITACION_COMPLETADA` → auto-avance a `GI_BORRADOR`
- [ ] MCP rechaza escritura de ADR, GI_FINAL o NFR para GRAFO_1 con HTTP 403

---

## Checklist Global de MVP-02

| # | Verificación |
|---|---|
| 1 | Grafo 1 arranca en puerto 8002 con checkpointer PostgreSQL |
| 2 | Orquestador evalúa alcance y produce plan de activación antes de la 1ª ronda |
| 3 | Plan de activación persistido en MCP; Sub Crítico usa solo criterios ACTIVOS |
| 4 | Workers EXCLUIDOS no ejecutan; criterios = N/A |
| 5 | MCP devuelve SE_DIAG + SE_COMP en TOON al inicio |
| 6 | Cada tanda de preguntas llega al portal via SSE, agrupada por sub-agente |
| 7 | En rondas sucesivas, solo workers con ítems abiertos re-ejecutan |
| 8 | `itemsAbiertos` del GI Borrador está vacío al consolidar (invariante) |
| 9 | GI Borrador legible via `GET /features/{fid}/gi` |
| 10 | PO confirma cierre en S4: auto-avance a `GI_BORRADOR` |
| 11 | MCP rechaza ADR, GI_FINAL, NFR para GRAFO_1 con HTTP 403 |

---

## Dependencias entre Etapas

```
Etapa 1 (API + MCP)
    │
    ├──────────────────┐
    │                  │
Etapa 2 (Workers)  (pueden hacerse en paralelo)
    │
Etapa 3 (Loop + Sub Crítico)
    │
Etapa 4 (Angular S3/S4)
```

Nota: Etapas 2 y el inicio de Etapa 3 pueden solaparse si se acuerda el contrato de estado del grafo.
