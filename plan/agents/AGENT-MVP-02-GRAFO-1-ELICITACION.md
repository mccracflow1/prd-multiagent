# MVP-02: Grafo 1 — Elicitación Funcional

**Estado Entrada**: `ELICITANDO`
**Estado Salida**: `GI_BORRADOR`
**Estimación**: 50-65h
**Nivel Riesgo**: 🔴 ALTO
**Actor HITL**: PO (Product Owner)
**Pantallas Portal**: S3 · ELICITANDO (Frame `O81eT`) — S4 · ELICITACION_COMPLETADA (Frame `1yvU1`)

---

## Objetivos

Implementar el **Grafo 1** como microservicio independiente. Su propósito es construir el conocimiento funcional completo de la feature mediante rondas de preguntas entre workers especializados y el PO, produciendo como salida el **GI Borrador** (General de Ingeniería — borrador).

- Parte del hecho de que `SE_DIAG` y `SE_COMP` ya están confirmados por el PO en MCP (Grafo 0 terminó).
- Dispone de **8 workers especializados**, pero **no todos actúan en todas las features**: el Orquestador evalúa el alcance y produce un plan de activación (ACTIVO / EXCLUIDO por worker) antes de la primera ronda.
- El **Sub Crítico** evalúa completitud tras cada ronda. Solo propone cierre cuando todos los ítems de workers ACTIVOS están cerrados.
- Al declarar completitud, el Orquestador consolida el **GI Borrador** en MCP. El PO confirma el cierre en S4. La API avanza el estado a `GI_BORRADOR`.

### Correcciones respecto al archivo anterior

1. **8 workers** (no 7): Sub Funcional, Sub UX, Sub Datos, Sub Impacto, Sub Legal, Sub PO, Sub Contexto, **Sub LT** (añadido).
2. **Workers no son todos activos**: mínimo 3 siempre activos (Sub Funcional + Sub LT + Sub PO); los otros 5 son condicionales.
3. **SSE relay** (no WebSockets directos): el portal recibe los interrupts via SSE desde la API.
4. **Un único tipo de interrupt en el loop**: `TANDA_PREGUNTAS` (no hay otros tipos durante la elicitación).

---

## Datos de Operación

| Concepto | Valor |
|---|---|
| Estado de trigger | `ELICITANDO` — `SE_DIAG` + `SE_COMP` disponibles en MCP |
| Estado de salida | `ELICITACION_COMPLETADA` → auto-avance a `GI_BORRADOR` |
| `thread_id` | `featureId` — la feature existe en BD desde Grafo 0 |
| Lanzamiento | API via `BackgroundTasks → add_task(lanzar_grafo_1, thread_id=featureId)` |
| Reanudación HITL | `LangGraph ainvoke(Command(resume=...))` con `config={thread_id: featureId}` |
| Persistencia de pausa | PostgreSQL checkpointer |
| Workers disponibles | 8 (Sub Funcional, Sub UX, Sub Datos, Sub Impacto, Sub Legal, Sub PO, Sub Contexto, Sub LT) |
| Workers siempre activos | Sub Funcional, Sub LT, Sub PO |
| Tipo de interrupt | `TANDA_PREGUNTAS` (único durante el loop) |

---

## Evaluación de Relevancia de Workers

Antes de la primera ronda, el Orquestador analiza `SE_DIAG` y `SE_COMP` y produce un **plan de activación** persistido en MCP (`CONTEXTO_SESION`):

| Worker | Siempre activo | Condición de activación condicional |
|---|---|---|
| **Sub Funcional** | ✓ | — |
| **Sub LT** | ✓ | — |
| **Sub PO** | ✓ | — |
| **Sub UX** | — | La feature tiene pantallas, flujos de usuario o interacciones visibles |
| **Sub Datos** | — | La feature crea, modifica o elimina entidades de datos; implica persistencia no trivial |
| **Sub Impacto** | — | La feature afecta funcionalidad existente, módulos ya desplegados o flujos de otros usuarios |
| **Sub Legal** | — | La feature involucra datos personales (PII), datos financieros, consentimiento, retención o cualquier obligación regulatoria |
| **Sub Contexto** | — | La feature tiene dependencias externas (APIs de terceros, eventos, colas) o flujos que traspasan el límite del sistema |

**Reclasificación durante el loop:** si en una ronda posterior el Orquestador o Sub Crítico detectan que el alcance real exige una perspectiva inicialmente excluida, el Orquestador reactiva al worker y actualiza el plan en MCP.

**Workers excluidos:** sus criterios de completitud correspondientes se marcan como `N/A` en el Sub Crítico. No bloquean el cierre.

---

## Tareas Atómicas a Implementar

### 1. Base de Datos — shared-core

No se añaden modelos nuevos: `SesionElicitacion`, `TandaPreguntas`, `RespuestaHumano`, `ArtefactoMemoriaAgente` ya existen desde MVP-00.

- [ ] Verificar que `ArtefactoMemoriaAgente.tipoArtefacto` incluye `GI_BORRADOR`, `SESION_ELICITACION`, `CONTEXTO_SESION`, `TANDA_PREGUNTAS`, `RESPUESTA_HUMANO`.

### 2. Main API (FastAPI)

#### Nuevos endpoints de lectura para Elicitación

- [ ] **`GET /features/{fid}/sesion-elicitacion/activa`** — `SELECT sesionelicitacion WHERE featureId=fid AND estadoSesion=ACTIVA LIMIT 1`. Usado por el portal para mostrar el estado de la sesión activa en S3.

- [ ] **`GET /features/{fid}/gi`** — sirve el GI Borrador en el panel derecho de S3. `SELECT artefactomemoriaagente WHERE featureId=fid AND tipoArtefacto=GI_BORRADOR ORDER BY version DESC LIMIT 1`. Incluye `nfrs[]` (vacío en borrador).

#### Transición PO: ELICITACION_COMPLETADA → GI_BORRADOR

- [ ] **`PATCH /features/{fid}/estado`** (PO) con `{ estadoFlujo: ELICITACION_COMPLETADA, giArtefactoId }`:
  - `UPDATE feature SET estadoFlujo=ELICITACION_COMPLETADA`
  - `UPDATE sesionelicitacion SET estadoSesion=CERRADA, cerradaEn=now WHERE featureId=fid AND tipo=ELICITACION AND estadoSesion=ACTIVA`
  - Auto-avance inmediato: `UPDATE feature SET estadoFlujo=GI_BORRADOR, giArtefactoId=? WHERE id=fid` (valida que `giArtefactoId` existe en `ArtefactoMemoriaAgente` con tipo `GI_BORRADOR`).

### 3. MCP Server

#### Tool Contexto (Grafo 1)

- [ ] **`GET SE_DIAG + SE_COMP`** — lee artefactos del Grafo 0 al inicio. Devuelve en **TOON** (una clave por artefacto, campos vacíos omitidos).
- [ ] **`UPSERT CONTEXTO_SESION`** — persiste plan de activación de workers antes de la primera ronda.
- [ ] **`UPSERT CONTEXTO_SESION`** — actualiza contexto acumulado al final de cada síntesis de ronda.

#### Tool Sesión (Grafo 1)

- [ ] **`POST SESION_ELICITACION`** — registra apertura de sesión al iniciar el loop.
  ```json
  { "featureId": "uuid", "tipo": "ELICITACION", "estadoSesion": "ACTIVA", "rondaActual": 1 }
  ```

- [ ] **`POST TANDA_PREGUNTAS`** — escribe tanda del Sub Crítico antes de cada interrupt.
  ```json
  {
    "sesionId": "uuid",
    "orden": 1,
    "preguntasJson": [{ "id": "string", "texto": "string", "subagente": "Sub UX", "categoria": "string", "prioridad": "ALTA|MEDIA|BAJA" }]
  }
  ```
  Devuelve `tandaId`.

- [ ] **`POST RESPUESTA_HUMANO`** — registra respuestas del PO tras reanudar.
  ```json
  { "tandaId": "uuid", "autorRol": "PO", "contenido": "texto libre del PO", "registradoEn": "datetime" }
  ```

- [ ] **`GET SesionElicitacion + TandaPreguntas[] + RespuestaHumano[]`** — lectura de contexto acumulado al inicio de cada ronda. Devuelve historial completo en **TOON**.

- [ ] **`PUT SesionElicitacion rondaActual++`** — avanza contador al inicio de cada nueva ronda.

#### Tool GI (Grafo 1)

- [ ] **`POST GI_BORRADOR`** — consolida y persiste el GI Borrador al declarar completitud total. Solo se puede escribir cuando `itemsAbiertos` está vacío (invariante obligatorio).

  Estructura del GI Borrador:
  ```json
  {
    "featureId": "string",
    "version": "BORRADOR",
    "descripcionFuncional": "string",
    "reglasNegocio": [{ "id": "string", "descripcion": "string", "condicion": "string" }],
    "casosDeUso": [{ "id": "string", "titulo": "string", "actor": "string", "flujoNormal": "string", "flujoAlternativo": "string", "precondiciones": "string", "postcondiciones": "string" }],
    "criteriosAceptacionPreliminares": [{ "id": "string", "descripcion": "string" }],
    "flujosUX": [{ "pantalla": "string", "estadosUI": ["CARGA", "VACIO", "ERROR", "EXITOSO"], "accesibilidad": "string" }],
    "entidadesDatos": [{ "nombre": "string", "accion": "NUEVA|MODIFICADA", "owner": "string", "cicloVida": "string", "sensible": true }],
    "impacto": { "modulosAfectados": ["string"], "featuresAfectadas": ["string"], "superficieRegresion": "string" },
    "requisitosLegales": [{ "tipo": "string", "descripcion": "string", "aplicable": true }],
    "alcanceMVP": "string",
    "dependenciasExternas": [{ "sistema": "string", "tipo": "API|EVENTO|COLA|OTRO", "descripcion": "string" }],
    "itemsAbiertos": []
  }
  ```
  > **Invariante:** `itemsAbiertos` DEBE estar vacío al consolidar. Si hay ítems abiertos, es un error del grafo.

#### Tool InterruptHITL (Grafo 1)

- [ ] **`POST TANDA_PREGUNTAS`** — emite SSE al portal con la tanda de preguntas.
  - `payloadPregunta: { tandaId, preguntas: [{ texto, subagente }] }`
  - Emite SSE al canal `features/{fid}/hitl/stream`.
- [ ] **`GET`** — lee respuesta del PO (estado=RESPONDIDO). Devuelve en TOON.
- [ ] **`PUT RESPONDIDO`** — marcado por la API al recibir respuesta del PO.
- [ ] **`PUT PROCESADO`** — marcado por el Orquestador tras incorporar la respuesta.

### 4. Microservicio Independiente: Grafo 1 (LangGraph + uv)

- [ ] Inicializar proyecto `uv init grafo-1`.
- [ ] Instalar: `uv add langgraph langchain-openai langchain psycopg2-binary httpx`.
- [ ] Configurar FastAPI interno (Puerto 8002) con endpoint `POST /grafo-1/invocar`.
- [ ] **Configurar PostgreSQL checkpointer** de LangGraph con `thread_id=featureId`.

#### Nodos LangGraph

- [ ] **`inicializar_sesion`**: lee `SE_DIAG` + `SE_COMP` via MCP Tool Contexto. Evalúa el alcance de la feature. Produce plan de activación (ACTIVO/EXCLUIDO por worker). Persiste plan en MCP (`UPSERT CONTEXTO_SESION`). Abre sesión via `POST SESION_ELICITACION` en MCP. Lee ADRs `GLOBAL + PROYECTO` via Tool ADR (Grafo 1 no escribe ADRs).

- [ ] **`ejecutar_ronda`** (nodo que despacha workers activos via `Send` API de LangGraph): Envía a cada worker ACTIVO el contexto acumulado completo. En rondas sucesivas, solo los workers con ítems abiertos re-ejecutan.

- [ ] **`worker_funcional`**, **`worker_ux`**, **`worker_datos`**, **`worker_impacto`**, **`worker_legal`**, **`worker_po`**, **`worker_contexto`**, **`worker_lt`**: cada uno genera aportes exclusivos desde su perspectiva. Solo los workers ACTIVOS en el plan de activación son instanciados.

  Acciones exclusivas por worker (referencia para el prompt del Orquestador):

  | Worker | Perspectiva | Acciones exclusivas |
  |---|---|---|
  | Sub Funcional | Reglas de negocio | Reglas (restricción/derivación/proceso/disparador), casos de uso con condiciones de borde, criterios de aceptación preliminares (MoSCoW), ambigüedades funcionales, dependencias entre requisitos |
  | Sub UX | Experiencia de usuario | Flujos de pantalla, estados de UI (éxito/error/carga/vacío/sin permisos), interacciones no triviales, requisitos WCAG |
  | Sub Datos | Modelo de datos | Entidades nuevas/modificadas, ownership del dato, ciclo de vida, datos sensibles, impacto en esquema de BD |
  | Sub Impacto | Afectaciones al sistema | Módulos afectados, usuarios impactados, superficie de regresión, dependencias de datos compartidos |
  | Sub Legal | Cumplimiento normativo | PII y consentimiento, retención/eliminación, auditoría, restricciones de telecomunicaciones |
  | Sub PO | Alineación con producto | Coherencia con hoja de ruta, delimitación MVP, segmentación épico/feature/tarea, conflictos de prioridad |
  | Sub LT | Viabilidad técnica preliminar | Restricciones del stack actual, componentes implicados a alto nivel, riesgos técnicos tempranos, dependencias técnicas internas |
  | Sub Contexto | Integraciones y flujos externos | Dependencias externas (APIs/eventos/colas), flujo end-to-end, casos borde y excepcionales, compatibilidad con contratos existentes |

- [ ] **`sintetizar_ronda`**: consolida aportes de todos los workers activos de la ronda. Persiste síntesis via `UPSERT CONTEXTO_SESION`. Avanza `rondaActual` en MCP (`PUT SesionElicitacion rondaActual++`).

- [ ] **`sub_critico`**: evalúa completitud del contexto TOTAL acumulado (no solo la última ronda).
  - Criterios de workers EXCLUIDOS = N/A (no bloquean cierre).
  - Produce lista explícita: ítems CERRADOS vs. ABIERTOS con la brecha específica.
  - Escala ítems sin progreso en `MAX_RONDAS_SIN_PROGRESO` rondas consecutivas.

  **10 criterios de completitud** (aplican según workers ACTIVOS):

  | # | Criterio | Propietario |
  |---|---|---|
  | 1 | Reglas de negocio principales definidas sin ambigüedades | Sub Funcional |
  | 2 | Casos de uso y criterios de aceptación preliminares cubiertos | Sub Funcional |
  | 3 | Flujos de pantalla y todos los estados de UI mapeados | Sub UX |
  | 4 | Entidades de datos, ownership y ciclo de vida definidos | Sub Datos |
  | 5 | Superficie de regresión e impacto en features existentes evaluada | Sub Impacto |
  | 6 | Requisitos legales y de privacidad identificados (o explícitamente descartados) | Sub Legal |
  | 7 | Alcance MVP delimitado y coherencia con producto confirmada | Sub PO |
  | 8 | Viabilidad técnica preliminar confirmada: restricciones, riesgos técnicos y dependencias internas identificados o descartados | Sub LT |
  | 9 | Dependencias externas y flujos extremo a extremo mapeados | Sub Contexto |
  | 10 | Sin preguntas sin respuesta del PO de rondas anteriores | — (siempre) |

- [ ] **`generar_tanda_preguntas`**: Sub Crítico genera preguntas dirigidas solo a ítems abiertos. Orquestador persiste via `POST TANDA_PREGUNTAS` en MCP. Escribe `InterruptHITL TANDA_PREGUNTAS` en MCP. `interrupt()` — pausa.

- [ ] **`reanudar_con_respuestas`**: tras reanudar, lee respuesta del PO via `GET InterruptHITL`. Persiste via `POST RESPUESTA_HUMANO`. Marca interrupt PROCESADO. Incorpora respuestas al contexto acumulado. Vuelve a `ejecutar_ronda` (pero solo los workers con ítems abiertos).

- [ ] **`consolidar_gi_borrador`**: cuando Sub Crítico declara completitud total. Consolida el GI Borrador con todo el contexto acumulado. `itemsAbiertos` debe estar vacío (validar). Persiste via `POST GI_BORRADOR` en MCP Tool GI. Escribe `InterruptHITL tipo=GI_BORRADOR_LISTO` para notificar al portal (pausa para revisión en S4). `interrupt()` — pausa.

- [ ] **`confirmar_cierre`**: tras reanudar. Si PO solicita ajustes: incorpora ajustes y regenera GI Borrador (loop). Si PO confirma cierre: grafo termina. La API recibe el `PATCH ELICITACION_COMPLETADA + giArtefactoId` del portal en un endpoint separado (no es el grafo quien hace esta transición).

- [ ] `MAX_RONDAS_SIN_PROGRESO` — variable de entorno, por defecto 3.

### 5. Frontend Angular

#### Servicios

- [ ] **`ElicitacionService`** — `getSesionActiva(fid)` → `GET /features/{fid}/sesion-elicitacion/activa`; `getGiBorrador(fid)` → `GET /features/{fid}/gi`.
- [ ] Extender **`HitlService`** para el tipo de interrupt `TANDA_PREGUNTAS`.

#### Pantalla S3 — `ElicitandoComponent` (ruta `/features/:fid/elicitando`)

- [ ] **Panel izquierdo — Chat de Elicitación**: muestra cada tanda de preguntas agrupada por sub-agente propietario. Historial de rondas anteriores colapsable. Indicador de ronda actual (`N/máx`). Al llegar evento SSE de tipo `TANDA_PREGUNTAS`: muestra las preguntas con formulario de respuesta. Botón "Enviar Respuestas" → `POST /features/{fid}/hitl/responder { interruptId, respuestas }`.
- [ ] **Panel derecho — GI Borrador en tiempo real**: vista del GI Borrador en construcción via `GET /features/{fid}/gi` (polling o actualización por evento SSE de tipo `GI_BORRADOR_LISTO`). Secciones coloreadas por estado (completo/en progreso/pendiente).
- [ ] **Barra de estado sub-agentes**: indicador visual que muestra qué workers están ACTIVOS en la ronda actual (leídos del `CONTEXTO_SESION` cuando disponible).
- [ ] **`SseIndicatorComponent`** — muestra que el grafo está procesando cuando no hay interrupt activo.

#### Pantalla S4 — `ElicitacionCompletadaComponent` (ruta `/features/:fid/elicitacion-completada`)

- [ ] **Informe de completitud**: resumen del Sub Crítico (todos los ítems cerrados, total de rondas, total de preguntas respondidas).
- [ ] **Vista de solo lectura del GI Borrador**: todas las secciones completas.
- [ ] **Botón "Confirmar cierre de elicitación"** → `PATCH /features/{fid}/estado { estadoFlujo: ELICITACION_COMPLETADA, giArtefactoId }` → navega al dashboard.
- [ ] **Botón "Solicitar ajustes al borrador"** → `POST /features/{fid}/hitl/responder { tipo: AJUSTE }` → vuelve a S3.

---

## Flujo HITL — Canal Completo

```
Sub Crítico propone preguntas → Orquestador: POST TANDA_PREGUNTAS (MCP) + POST InterruptHITL TANDA_PREGUNTAS (MCP)
    │
    ▼
MCP persiste InterruptHITL { tipo: TANDA_PREGUNTAS, estado: ESPERANDO_RESPUESTA }
MCP emite SSE → /mcp/sse/interrupts
    │
    ▼
API relay → SSE /features/{fid}/hitl/stream
    │
    ▼
Portal S3 muestra tanda de preguntas (agrupada por sub-agente)
    │
    ▼ (PO responde)
Portal → POST /features/{fid}/hitl/responder { interruptId, respuestas }
    │
    ▼
API: PUT InterruptHITL RESPONDIDO (MCP)
API: add_task(reanudar_grafo_1, thread_id=featureId, interruptId, respuestas)
    │
    ▼
LangGraph ainvoke(Command(resume={interruptId: respuestas}), config={thread_id: featureId})
    │
    ▼
Orquestador: POST RESPUESTA_HUMANO (MCP) + PUT InterruptHITL PROCESADO
Orquestador incorpora respuestas → nueva ronda (solo workers con ítems abiertos)
```

---

## Operaciones API — Tabla Completa

| Endpoint | Quién llama | Qué hace |
|---|---|---|
| `GET /features/{fid}/hitl/stream` | Portal (SSE) | Relay de SSE para interrupts `TANDA_PREGUNTAS` del loop |
| `POST /features/{fid}/hitl/responder` | Portal (PO) | Entrega respuesta del PO a la tanda activa; API reanuda el grafo |
| `GET /features/{fid}/sesion-elicitacion/activa` | Portal | Sirve estado de la sesión activa (ronda, estado) |
| `GET /features/{fid}/gi` | Portal | Sirve GI Borrador en panel derecho de S3; incluye `nfrs[]` vacío |
| `PATCH /features/{fid}/estado` | Portal (PO) | Transición `ELICITACION_COMPLETADA` con `giArtefactoId`; auto-avance a `GI_BORRADOR` |

---

## Operaciones SQL — Tabla Completa

| Operación | Cuándo | Quién ejecuta |
|---|---|---|
| *(sesionelicitacion ya fue insertada por Grafo 0)* | — | API |
| `INSERT tandapreguntas(sesionId, orden, preguntasJson)` | Al persistir cada tanda via MCP | MCP → PostgreSQL |
| `INSERT respuestahumano(tandaId, autorRol, contenido)` | Al persistir respuestas via MCP | MCP → PostgreSQL |
| `UPDATE feature SET estadoFlujo=ELICITACION_COMPLETADA` | Al recibir PATCH del portal | API |
| `UPDATE sesionelicitacion SET estadoSesion=CERRADA` | Misma transacción | API |
| `UPDATE feature SET estadoFlujo=GI_BORRADOR, giArtefactoId=?` | Auto-avance inmediato | API |

---

## Salida — Contrato hacia Grafo 2

Al terminar, quedan disponibles en MCP y PostgreSQL:

| Artefacto | Ubicación | Contenido |
|---|---|---|
| GI Borrador | MCP (`GI_BORRADOR`) | Documento completo: reglas, casos de uso, UX, datos, impacto, legal, MVP, dependencias |
| Sesión de elicitación | PostgreSQL via MCP (`SESION_ELICITACION`) | `estadoSesion=CERRADA` |
| Tandas y respuestas | PostgreSQL via MCP (`TANDA_PREGUNTAS`, `RESPUESTA_HUMANO`) | Historial completo PO ↔ agentes |

El Grafo 2 **lee el GI Borrador desde MCP** (`Tool GI { tipoArtefacto: GI_BORRADOR }`) al arrancar.

---

## Checklist de Verificación

- [ ] Grafo 1 arranca en puerto 8002 con PostgreSQL checkpointer activo.
- [ ] El Orquestador evalúa el alcance de la feature y produce el plan de activación antes de la primera ronda.
- [ ] Plan de activación persistido en MCP; Sub Crítico usa solo criterios de workers ACTIVOS.
- [ ] Workers EXCLUIDOS no ejecutan y sus criterios son N/A en el Sub Crítico.
- [ ] MCP devuelve `SE_DIAG` + `SE_COMP` en TOON al inicio del grafo.
- [ ] Cada tanda de preguntas llega al portal via SSE y se muestra agrupada por sub-agente.
- [ ] En rondas sucesivas, solo los workers con ítems abiertos re-ejecutan (no todos).
- [ ] `itemsAbiertos` del GI Borrador está vacío al consolidar (invariante verificado).
- [ ] El GI Borrador es legible via `GET /features/{fid}/gi` desde el portal.
- [ ] PO confirma cierre en S4: `PATCH ELICITACION_COMPLETADA + giArtefactoId` → auto-avance a `GI_BORRADOR`.
- [ ] MCP rechaza escritura de `ADR`, `GI_FINAL`, `NFR` para Grafo 1 con HTTP 403.
