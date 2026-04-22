# Grafo 1 — Interacción interna detallada
## Feature: Automatización masiva eSIM (`AUTO-ESIM-001`)

> Simulación completa de la ejecución del Grafo 1 — 2 rondas, 7 workers activos, 1 tanda HITL, 12 preguntas.

---

## PASO 0 — Plan de activación (Orquestador)

El Orquestador lee `SE_DIAG` y `SE_COMP` y evalúa los 8 workers:

```
Entrada: { SE_DIAG: "brechas B-01..B-10 + suposiciones", SE_COMP: "comprensión aprobada por PO" }
```

| Worker | Estado | Justificación |
|---|---|---|
| Sub Funcional | `ACTIVO` | La feature define reglas de procesamiento condicional, casos de uso del batch y criterios de éxito/fallo no triviales |
| Sub UX | `EXCLUIDO` | Proceso batch puro — sin pantallas, flujos de usuario ni interacciones visibles. SE_COMP confirma "no hay UI en MVP" |
| Sub Datos | `ACTIVO` | La feature crea una tabla nueva para almacenar resultados del cruce y estados de provisioning |
| Sub Impacto | `ACTIVO` | SE_DIAG identifica que el proceso manual de activación existente es reemplazado |
| Sub Legal | `ACTIVO` | SE_DIAG detecta IMEI como dato personal; presencia de tercero VALID como encargado de tratamiento |
| Sub PO | `ACTIVO` | SE_COMP menciona posibles ítems post-MVP no delimitados (notificación cliente, backfill, UI monitoreo) |
| Sub LT | `ACTIVO` | SE_DIAG identifica 3 integraciones técnicas (SFTP, Greta, VALID) con restricciones técnicas del stack |
| Sub Contexto | `ACTIVO` | 3 sistemas externos con contratos no definidos en SE_DIAG (B-01, B-02, B-03, B-04) |

**Workers activos:** 7. Plan persistido en MCP (`CONTEXTO_SESION`).  
**Sub UX excluido:** criterio 3 marcado `N/A` automáticamente en Sub Crítico.

---

## RONDA 1 — Despacho en paralelo (7 workers)

Cada worker recibe:

```json
{
  "featureId": "AUTO-ESIM-001",
  "ronda": 1,
  "contextoAcumulado": {
    "SE_DIAG": "{ brechas B-01..B-10, suposiciones, contradicciones }",
    "SE_COMP": "{ descripción aprobada, alcance, dependencias conocidas }"
  }
}
```

---

### Sub Funcional — Ronda 1

**Analiza:** reglas de negocio implícitas en la descripción original.

**Produce:**

```
Reglas identificadas (parcialmente):
  RN-01 (tentativa): Solo domicilio → RESTRICCION (condición exacta a confirmar con Greta)
  RN-02 (tentativa): No reprocesar SUCCESS → RESTRICCION (¿cómo identificar SUCCESS previo?)
  RN-03 (tentativa): Ejecución diaria → DISPARADOR (hora no definida)

Casos de uso:
  CU-01 borrador: Ejecución diaria — flujo normal identificable en términos generales.
  Condiciones de borde ABIERTOS: duplicados, ICCID ausente, archivo vacío.

Criterios aceptación preliminares:
  CA-01 borrador: proceso ejecuta cruce Greta + invoca VALID para elegibles.
  Sin MoSCoW definitivo hasta confirmar MVP.

Requirements smells detectados:
  - "reduciendo tiempos en activación" → TERMINO_VAGO (¿reduciendo cuánto? ¿de X min a Y min?)
  - "mejorando la experiencia del cliente" → TERMINO_VAGO

Calidad de requisitos — dimensiones fallidas:
  - RN-03: VERIFICABLE falla → no hay valor de tiempo concreto
  - RN-04/05: no existe aún → ausencia total de definición de reintentos

Ambigüedades abiertas:
  AF-01 (DE_ALCANCE):    ¿Qué ocurre con un IMEI del archivo sin match en Greta?
  AF-02 (DE_REFERENCIA): ¿A qué hora exacta se dispara el proceso diario?
  AF-03 (DE_ALCANCE):    ¿Cuántos reintentos automáticos? ¿Con qué backoff?
  AF-04 (DE_ALCANCE):    ¿Los registros FAILED son elegibles para reintento automático al día siguiente?

itemsNuevos:   ["RN-01 tentativa", "RN-02 tentativa", "RN-03 tentativa", "CU-01 borrador"]
itemsCerrados: []
```

---

### Sub Datos — Ronda 1

**Analiza:** qué datos persiste la feature y cómo.

**Produce:**

```
Entidades nuevas detectadas:
  - Tabla de provisioning (nombre tentativo): almacena resultado de cada IMEI procesado.
  - Campos mínimos identificables: IMEI, estado, fecha.
  - Campos desconocidos: ¿qué campos trae el archivo? ¿ICCID viene en el archivo o se busca?

Owner del dato: el proceso batch es el único escritor.
Ciclo de vida: no definido — ¿cuántos meses se retienen los registros?
Dato sensible: IMEI → sí, confirmado por Sub Legal (coordinación cruzada necesaria).

Ambigüedades abiertas:
  AD-01 (DE_ALCANCE):    ¿Cuáles son exactamente los campos del archivo .txt del proveedor?
  AD-02 (DE_ALCANCE):    ¿Cómo se manejan duplicados? (mismo IMEI en dos archivos o en el mismo)
  AD-03 (DE_REFERENCIA): ¿El ICCID viene en el archivo o se obtiene de Greta?

itemsNuevos:   ["tabla provisioning borrador", "campos IMEI + estado + fecha"]
itemsCerrados: []
```

---

### Sub Impacto — Ronda 1

**Analiza:** qué funcionalidad existente afecta.

**Produce:**

```
Módulos afectados:
  - Proceso manual de activación eSIM: REEMPLAZADO (parcialmente)
    SE_COMP indica que el proceso manual existente es el objetivo a automatizar.
    Riesgo: doble activación si ambos corren simultáneamente durante transición.

Usuarios y roles afectados:
  - Equipo de Operaciones: pierde tarea manual, gana monitoreo por email.
  - Clientes: beneficiados (llegan con equipo ya activo).

Superficie de regresión:
  - Baja: la feature no modifica código existente — crea un proceso nuevo.
  - Riesgo operacional de transición: coexistencia de proceso manual y batch.

Requisito de transición detectado:
  - ¿Hay registros históricos de activaciones manuales que deban pre-cargarse
    para evitar reprocesamiento?

itemsNuevos:   ["impacto proceso manual", "riesgo doble activación", "req transición"]
itemsCerrados: ["criterio 5 — superficie regresión evaluada con la información disponible"]
```

> **Nota:** Sub Impacto no genera ambigüedades que requieran respuesta del PO en esta ronda — identifica el riesgo y lo documenta. Sus ítems quedan cerrados.

---

### Sub Legal — Ronda 1

**Analiza:** obligaciones regulatorias sobre IMEI y tercero VALID.

**Produce:**

```
Datos personales:
  - IMEI: identificador único de dispositivo vinculable a persona → dato personal GDPR/LOPD.
  - Base legal: ejecución de contrato de servicios (activación del servicio contratado).

Obligaciones detectadas:
  - Política de retención: ¿cuántos meses se almacenan los registros de provisioning?
    → No definida. Ítem abierto crítico.
  - DPA con VALID: VALID recibe IMEIs → actúa como encargado del tratamiento (Art. 28 GDPR).
    → ¿Existe DPA vigente? No confirmado. Ítem bloqueante.
  - Auditoría de accesos SFTP: los accesos deben tener log de auditoría.

Ambigüedades abiertas:
  AL-01 (DE_ALCANCE): ¿Cuánto tiempo se retienen los registros de provisioning?
  AL-02 (DE_ALCANCE): ¿Existe DPA vigente con VALID?

itemsNuevos:   ["IMEI como dato personal", "DPA VALID", "retención registros", "auditoría SFTP"]
itemsCerrados: ["base legal identificada — ejecución de contrato"]
```

---

### Sub PO — Ronda 1

**Analiza:** alcance MVP, coherencia con roadmap, segmentación.

**Produce:**

```
Coherencia con roadmap:
  - La feature está alineada con el OKR de reducción de fricciones en activación.
  - SE_COMP menciona "iPhones con eSIM" — ¿es solo iPhone o todos los dispositivos con eSIM?
    El proveedor entrega el archivo ya filtrado → pero la restricción a iPhone no está confirmada.

Delimitación MVP abierta:
  - ¿Panel de monitoreo está en MVP? SE_COMP lo menciona como posible post-MVP pero sin confirmar.
  - ¿Notificación al cliente (SMS/email) está en MVP?
  - ¿Backfill de ventas históricas pendientes está en MVP?

Segmentación:
  - La feature parece correctamente acotada como feature (no épico) si se excluyen post-MVP.
  - Si se incluye UI de monitoreo → podría ser épico.

Ambigüedades abiertas:
  AP-01 (DE_ALCANCE): ¿El proveedor entrega el archivo ya filtrado por iPhone+eSIM
                       o el sistema debe aplicar ese filtro?
  AP-02 (DE_ALCANCE): ¿Panel de monitoreo en MVP o post-MVP?
  AP-03 (DE_ALCANCE): ¿Notificación al cliente en MVP o post-MVP?
  AP-04 (DE_ALCANCE): ¿Backfill histórico en MVP o post-MVP?

itemsNuevos:   ["delimitación MVP pendiente", "ambigüedades de alcance post-MVP"]
itemsCerrados: []
```

---

### Sub LT — Ronda 1

**Analiza:** restricciones técnicas del stack que condicionan el alcance funcional.

**Produce:**

```
Restricciones técnicas identificadas:

  1. SFTP: el stack usa Python → paramiko es la librería estándar para SFTP/SSH.
     Restricción: el certificado SSH del proveedor debe estar gestionado via secret manager
     (no hardcodeado). Esto es condición técnica para el PO — implica que Operaciones
     debe tener acceso al secret manager para rotar credenciales.

  2. Scheduler: el stack usa Celery para tasks async → Celery Beat es la extensión natural
     para scheduling periódico. Alternativa sería cron del SO, pero pierde observabilidad.

  3. VALID timeout: SLA de VALID es ≤ 30 s por activación. Con procesamiento secuencial
     de 5.000 IMEIs eso sería ~41 horas. Restricción técnica CRÍTICA: el procesamiento
     DEBE ser concurrente (asyncio / workers paralelos). Esto limita la elección de
     arquitectura.

  4. Greta acceso: SE_DIAG indica que Greta es un sistema interno. Restricción crítica:
     ¿se accede por API REST o query directo a su BD?
     → Si es query directo: acoplamiento peligroso al esquema de Greta.
     → Si es API REST: hay que confirmar que el endpoint existe y tiene modalidad_entrega.
     Esta decisión condiciona la arquitectura del GretaApiClient.

Dependencias técnicas internas:
  - Celery + Redis (ya en el stack): disponibles.
  - PostgreSQL (ya en el stack): disponible para la tabla nueva.
  - Secret manager: ¿cuál usa el proyecto? No identificado en SE_DIAG/SE_COMP.

Riesgos técnicos tempranos:
  - Sin procesamiento concurrente, el NFR de tiempo de ejecución no es alcanzable.
  - Sin DPA con VALID, el envío de IMEIs a tercero puede ser bloqueado por Legal.

Ambigüedades abiertas:
  ALT-01 (DE_REFERENCIA): ¿Greta se accede por API REST o query directo a BD?
  ALT-02 (DE_REFERENCIA): ¿Qué secret manager usa el proyecto?

itemsNuevos:   ["restricción concurrencia asyncio", "restricción Celery Beat", "riesgo Greta acceso"]
itemsCerrados: ["componentes disponibles en stack confirmados (Celery, Redis, PostgreSQL)"]
```

---

### Sub Contexto — Ronda 1

**Analiza:** contratos de las 3 integraciones externas.

**Produce:**

```
Integración 1 — SFTP proveedor:
  - SE_DIAG detectó brecha B-01 (formato archivo) y B-03 (credenciales SFTP).
  - Sin información suficiente:
    ¿delimitador del archivo? ¿tiene header? ¿encoding? ¿directorio exacto?
    ¿hora de garantía de disponibilidad del archivo?
  → Todos los campos del contrato SFTP son ABIERTOS.

Integración 2 — Greta:
  - SE_DIAG brecha B-02: "Greta no está descrito".
  - ¿API REST o BD directa? ¿Endpoint? ¿Respuesta incluye modalidad_entrega?
  → Contrato Greta completamente ABIERTO.

Integración 3 — VALID Carrier Activation:
  - SE_DIAG brecha B-04: contrato VALID no especificado.
  - ¿Endpoint? ¿Payload? ¿Auth (API key, OAuth, certificado)? ¿Respuesta?
  - ¿Hay SLA documentado?
  → Contrato VALID completamente ABIERTO.

Flujo extremo a extremo (lo que puede trazar sin contratos):
  Scheduler → descarga SFTP → parse → cruce Greta → filtro domicilio → VALID → tabla → email.
  El flujo de alto nivel es claro; los contratos de cada paso son los que faltan.

Casos borde de integración detectados:
  - ¿Qué pasa si el archivo del proveedor llega con nombre distinto al esperado?
  - ¿Greta tiene rate limit que pudiera afectar el procesamiento batch de 5.000 llamadas?
  - ¿VALID tiene rate limit o cuota diaria de activaciones?

itemsNuevos:   ["contratos SFTP/Greta/VALID abiertos", "casos borde integración"]
itemsCerrados: []
```

---

## Sub Crítico — Evaluación Ronda 1

El Orquestador consolida la síntesis y pasa el contexto acumulado total al Sub Crítico.

```
Contexto evaluado: SE_DIAG + SE_COMP + aportes de 7 workers (ronda 1)
Workers activos: 7  |  Sub UX excluido → criterio 3 = N/A
```

**Evaluación por criterio:**

| # | Criterio | Worker | Estado | Detalle |
|---|---|---|---|---|
| 1 | Reglas de negocio definidas sin ambigüedades | Sub Funcional | **ABIERTO** | RN tentativas. AF-01..AF-04 sin respuesta — condiciones de RN-01, RN-03, RN-04/05 no verificables |
| 2 | Casos de uso y criterios de aceptación cubiertos | Sub Funcional | **ABIERTO** | CU-01 incompleto — condiciones de borde AF-01 pendiente |
| 3 | Flujos pantalla / estados UI | Sub UX | `N/A` | Worker excluido |
| 4 | Entidades de datos, ownership y ciclo de vida | Sub Datos | **ABIERTO** | Campos del archivo desconocidos (AD-01); ciclo de vida no definido (AL-01 de Sub Legal) |
| 5 | Superficie de regresión evaluada | Sub Impacto | **CERRADO** | Proceso manual identificado, riesgo doble activación documentado, req. transición incluido |
| 6 | Requisitos legales identificados o descartados | Sub Legal | **ABIERTO** | AL-01 (retención) y AL-02 (DPA VALID) sin respuesta — son bloqueantes |
| 7 | Alcance MVP delimitado | Sub PO | **ABIERTO** | AP-01..AP-04 sin respuesta — el MVP no está delimitado |
| 8 | Viabilidad técnica preliminar confirmada | Sub LT | **ABIERTO** | ALT-01 (Greta API vs BD) es restricción técnica que condiciona arquitectura |
| 9 | Dependencias externas y flujos E2E mapeados | Sub Contexto | **ABIERTO** | Los 3 contratos (SFTP, Greta, VALID) completamente abiertos |
| 10 | Sin preguntas PO de rondas anteriores sin respuesta | — | `N/A` | Primera ronda |

**Resultado:** 7 criterios ABIERTOS · 1 CERRADO · 2 N/A

**Decisión del Sub Crítico:** NO hay completitud. Generar `TANDA_PREGUNTAS`.

---

## HITL — Interrupt Ronda 1

**Orquestador escribe en MCP:**

```json
{
  "tipo": "TANDA_PREGUNTAS",
  "ronda": 1,
  "estado": "ESPERANDO_RESPUESTA"
}
```

**MCP emite SSE → API Backend → Portal S3 muestra al PO.**

---

### Tanda de preguntas — Ronda 1

> Agrupadas por sub-agente propietario del ítem abierto.

**Sub Contexto** *(contratos de integraciones — crítico para todos los demás workers)*

| # | Pregunta |
|---|---|
| Q-01 | ¿Cuál es el formato exacto del archivo .txt del proveedor? (delimitador, campos, header, encoding) |
| Q-02 | ¿Cómo se accede a Greta? ¿Es una API REST? ¿Cuál es el endpoint y qué campos retorna? |
| Q-03 | ¿Cuál es el contrato de VALID Carrier Activation? (endpoint, método, payload, respuesta, autenticación) |
| Q-04 | ¿Qué credenciales y directorio usa el SFTP? ¿A qué hora garantiza el proveedor que el archivo estará disponible? |

**Sub Funcional** *(reglas de negocio incompletas)*

| # | Pregunta |
|---|---|
| Q-05 | ¿Qué debe ocurrir con un IMEI del archivo que no tiene match en Greta? |
| Q-06 | ¿A qué hora exacta debe ejecutarse el proceso diario? |
| Q-07 | ¿Cuántos reintentos automáticos si VALID falla para un IMEI? ¿Con qué espera entre intentos? |
| Q-08 | ¿Los IMEIs con estado FAILED en un día son elegibles para reintento automático al día siguiente? |

**Sub PO** *(delimitación de MVP)*

| # | Pregunta |
|---|---|
| Q-09 | ¿El archivo del proveedor viene ya filtrado solo por iPhones con eSIM, o el sistema debe aplicar ese filtro? |
| Q-10 | ¿Panel de monitoreo, notificación al cliente y backfill histórico están en este MVP o son post-MVP? |

**Sub Legal** *(obligaciones regulatorias bloqueantes)*

| # | Pregunta |
|---|---|
| Q-11 | ¿Cuánto tiempo deben retenerse los registros de provisioning (tabla con IMEIs)? |
| Q-12 | ¿Existe un DPA (Data Processing Agreement) vigente con VALID para el tratamiento de IMEIs? |

---

### Respuestas del PO — Ronda 1

| Q | Respuesta |
|---|---|
| Q-01 | Pipe-delimitado `\|`, campos: `IMEI\|MODELO\|ICCID\|FECHA_VENTA`, sin header, UTF-8 |
| Q-02 | API REST interna. `GET /ventas/imei/{imei}`. Retorna `{ modalidad_entrega, id_venta, fecha_venta }`. Null si no existe |
| Q-03 | REST. `POST /activation/carrier`. Payload: `{ imei, iccid, carrier_code }`. Respuesta: `{ activationId, status: SUCCESS\|FAILED\|PENDING }`. Auth: API key en header. SLA ≤ 30 s |
| Q-04 | Host: `sftp.proveedor.com`, puerto 22, dir `/out/esim/daily/`, auth por certificado SSH. Archivo disponible antes de las 01:00 AM |
| Q-05 | Registrarlos como `NO_ELEGIBLE` y no invocar VALID. Incluir en el resumen del día |
| Q-06 | 02:00 AM |
| Q-07 | 3 reintentos con backoff de 5 minutos entre intentos |
| Q-08 | Sí — los FAILED son elegibles el día siguiente automáticamente |
| Q-09 | El proveedor entrega el archivo ya filtrado por iPhone+eSIM |
| Q-10 | Panel: post-MVP. Notificación: post-MVP. Backfill: post-MVP. Esta feature es solo el batch |
| Q-11 | 24 meses, eliminación automática |
| Q-12 | Sí, DPA vigente con VALID |

---

## RONDA 2 — Despacho selectivo

**Orquestador determina workers con ítems abiertos:** Sub Funcional, Sub Datos, Sub Legal, Sub PO, Sub LT, Sub Contexto.

**Sub Impacto:** sin ítems abiertos → **no se ejecuta en ronda 2**.

Cada worker activo recibe:

```json
{
  "ronda": 2,
  "contextoAcumulado": {
    "...aportes_ronda_1...",
    "respuestaPO": { "Q-01": "...", "Q-02": "...", "...": "..." }
  }
}
```

---

### Sub Funcional — Ronda 2

**Incorpora:** Q-05, Q-06, Q-07, Q-08.

**Produce:**

```
Reglas cerradas:
  RN-01: Solo domicilio → RESTRICCION — condición = modalidad_entrega DOMICILIO (vía Greta)
  RN-02: No reprocesar SUCCESS → RESTRICCION
  RN-03: Ejecución diaria a las 02:00 AM → DISPARADOR — verificable
  RN-04: 3 reintentos × 5 min backoff → PROCESO
  RN-05: Tras 3 reintentos → FAILED + resumen → PROCESO
  RN-06: Sin match Greta → NO_ELEGIBLE → RESTRICCION
  RN-07: FAILED elegibles al día siguiente → PROCESO
  RN-08: ICCID ausente invalida el registro → RESTRICCION
  RN-09: Email de resumen al finalizar → DISPARADOR

Requirements smells resueltos:
  "reduciendo tiempos" → el PO confirmó que el objetivo es que el equipo llegue ya activo.
  Sin métrica de baseline disponible. Se documenta como requisito cualitativo.
  Métrica numérica pasa al Sub Arquitecto (Grafo 2) como NFR pendiente.

CU-01 completado con flujos alternativos y condiciones de borde.
CU-02 agregado: reintento manual por operador.

Criterios CA-01..CA-10 formulados con MoSCoW.
Stakeholders IREB completados:
  - DIRECTO:    Scheduler (actor técnico)
  - INDIRECTO:  Clientes (reciben equipo provisionado)
  - META_NIVEL: Equipo de Operaciones (monitorea por email), Regulador GDPR/LOPD
  - NEGATIVO:   Ninguno identificado para esta feature

itemsCerrados: ["AF-01", "AF-02", "AF-03", "AF-04", "RN-01..RN-09", "CU-01", "CU-02", "CA-01..CA-10"]
itemsNuevos:   []
```

---

### Sub Datos — Ronda 2

**Incorpora:** Q-01, Q-08.

**Produce:**

```
Campos del archivo definidos (Q-01): IMEI, MODELO, ICCID, FECHA_VENTA.
  El ICCID viene en el archivo del proveedor — no hay que buscarlo en Greta. (AD-03 cerrado)

Tabla esim_provisioning_job definida:
  id, imei, iccid, modelo, fecha_archivo, modalidad_entrega_greta,
  estado (ENUM: PENDING/SUCCESS/FAILED/NO_ELEGIBLE), intentos,
  activation_id_valid, error_msg, created_at, updated_at

Duplicados (Q-08 + RN-02):
  Si estado = SUCCESS → ignorar (no reprocesar).
  Si FAILED o PENDING → reprocesar.

Ciclo de vida: 24 meses (de Sub Legal Q-11). Eliminación automática por created_at.

itemsCerrados: ["AD-01", "AD-02", "AD-03", "ciclo de vida", "esquema completo"]
itemsNuevos:   []
```

---

### Sub Legal — Ronda 2

**Incorpora:** Q-11, Q-12.

**Produce:**

```
Retención: 24 meses confirmados → política de eliminación automática por created_at.
DPA VALID: vigente confirmado por PO. (AL-02 cerrado)

Checklist regulatorio cerrado:
  ✓ GDPR/LOPD: base legal = ejecución de contrato de servicios.
  ✓ DPA Art. 28 GDPR: vigente con VALID.
  ✓ Retención: 24 meses con eliminación automática.
  ✓ Auditoría: log de accesos SFTP requerido.
  ✗ No aplica: regulación de exportación, restricciones internacionales.

itemsCerrados: ["AL-01", "AL-02", "auditoría SFTP", "criterio 6 completo"]
itemsNuevos:   []
```

---

### Sub PO — Ronda 2

**Incorpora:** Q-09, Q-10.

**Produce:**

```
Alcance MVP delimitado:
  - Archivo pre-filtrado por proveedor → no hay lógica de filtro de modelo en el sistema.
  - Post-MVP confirmados: UI monitoreo, notificación cliente, backfill.
  - La feature es una feature, no un épico, con el alcance acotado.

Coherencia roadmap: alineada con OKR de fricción en activación.
Entrega incremental: esta feature es entrega única (batch o nada — no hay valor parcial).
Conflictos de prioridad: ninguno identificado.

itemsCerrados: ["AP-01", "AP-02", "AP-03", "AP-04", "criterio 7 completo"]
itemsNuevos:   []
```

---

### Sub LT — Ronda 2

**Incorpora:** Q-02 (Greta = API REST), Q-04 (SFTP credenciales y hora).

**Produce:**

```
Greta API REST confirmada → GretaApiClient usa httpx async. (ALT-01 cerrado)
  Restricción eliminada: no hay riesgo de acoplamiento a BD de Greta.
  Nueva restricción: coordinar SLA del endpoint de Greta para las 02:00 AM.

SFTP: paramiko con certificado SSH. Certificado gestionado via secret manager del proyecto.
  ALT-02 resuelto: el proyecto usa el mismo secret manager que otros servicios → disponible.

Restricción concurrencia:
  Con asyncio (50 lotes) + VALID ≤ 30 s/activación:
  Tiempo estimado para 5.000 IMEIs = ~5 min en condiciones normales.
  Margen amplio para NFR de 60 min incluyendo reintentos.

Riesgo Greta rate limit:
  No confirmado por PO. Se documenta como SUPUESTO TÉCNICO:
  "Sin rate limit conocido en el endpoint /ventas/imei en horario nocturno".
  Debe confirmarse con el equipo de Greta antes de despliegue.

itemsCerrados: ["ALT-01", "ALT-02", "restricción concurrencia", "criterio 8 completo"]
itemsNuevos:   ["SUPUESTO: Greta sin rate limit en horario nocturno — a confirmar con equipo Greta"]
```

---

### Sub Contexto — Ronda 2

**Incorpora:** Q-01, Q-02, Q-03, Q-04.

**Produce:**

```
SFTP — contrato completo:
  Host: sftp.proveedor.com | Puerto: 22 | Dir: /out/esim/daily/ | Auth: cert. SSH
  Archivo disponible antes de 01:00 AM.
  SUPUESTO: nombre del archivo es fijo (no varía por fecha).
  → Nuevo caso borde documentado.

Greta — contrato completo:
  GET /ventas/imei/{imei}
  Response: { modalidad_entrega, id_venta, fecha_venta } | null si no existe.
  Rate limit en horario nocturno: desconocido (ver nota Sub LT).

VALID — contrato completo:
  POST /activation/carrier
  Payload: { imei, iccid, carrier_code }
  Response: { activationId, status: SUCCESS|FAILED|PENDING }
  Auth: API key en header. SLA ≤ 30 s.
  SUPUESTO: carrier_code = constante de configuración del proyecto
  (no viene en el archivo del proveedor).

Flujo extremo a extremo: completamente trazado.

itemsCerrados: ["SFTP contrato", "Greta contrato", "VALID contrato", "criterio 9 completo"]
itemsNuevos:   ["SUPUESTO: carrier_code = constante config", "SUPUESTO: nombre archivo SFTP fijo"]
```

---

## Sub Crítico — Evaluación Ronda 2

```
Contexto evaluado: SE_DIAG + SE_COMP + aportes ronda 1 + respuestas PO (12) + aportes ronda 2
```

**Evaluación por criterio:**

| # | Criterio | Worker | Estado | Detalle |
|---|---|---|---|---|
| 1 | Reglas de negocio definidas sin ambigüedades | Sub Funcional | **CERRADO** | 9 reglas con tipo y condición. Dimensiones IREB pasadas |
| 2 | Casos de uso y criterios de aceptación cubiertos | Sub Funcional | **CERRADO** | CU-01 y CU-02 completos. 10 criterios MoSCoW |
| 3 | Flujos UX | Sub UX | `N/A` | — |
| 4 | Entidades de datos, ownership y ciclo de vida | Sub Datos | **CERRADO** | Tabla completa, 24 meses retención, duplicados especificados |
| 5 | Superficie de regresión evaluada | Sub Impacto | **CERRADO** | Desde ronda 1 |
| 6 | Requisitos legales identificados o descartados | Sub Legal | **CERRADO** | DPA vigente, retención 24 m, base legal, auditoría SFTP |
| 7 | Alcance MVP delimitado | Sub PO | **CERRADO** | Post-MVP explícito, feature acotada, coherencia roadmap |
| 8 | Viabilidad técnica preliminar confirmada | Sub LT | **CERRADO** | Celery Beat, asyncio, paramiko, GretaApiClient REST. 1 supuesto documentado |
| 9 | Dependencias externas y flujos E2E mapeados | Sub Contexto | **CERRADO** | 3 contratos completos. 2 supuestos documentados |
| 10 | Sin preguntas PO pendientes | — | **CERRADO** | Las 12 preguntas de la tanda ronda 1 fueron respondidas |

**Resultado:** todos los criterios CERRADOS o N/A.

**Declaración del Sub Crítico:**

```
COMPLETITUD TOTAL DECLARADA.

Notas al Orquestador (pasan al Grafo 2 como supuestos técnicos):
  SUPUESTO-01: Greta sin rate limit en horario nocturno — confirmar con equipo Greta.
  SUPUESTO-02: Nombre del archivo SFTP es fijo — confirmar con proveedor.
  SUPUESTO-03: carrier_code = constante de configuración del proyecto.

Requisito cualitativo no medible documentado:
  "reduciendo tiempos en activación" — el Grafo 2 debe establecer NFRs numéricos
  de tiempo de ejecución (p95) y throughput.

Riesgo de transición documentado:
  Riesgo de doble activación durante coexistencia de proceso manual y batch.
  Ya incluido en requisitos de transición del GI Borrador.

El GI Borrador puede consolidarse.
```

---

## Cierre del Loop

**Orquestador consolida y persiste:**

```
Tool GI → POST GI_BORRADOR { featureId: "AUTO-ESIM-001", version: "BORRADOR", ... }
Tool InterruptHITL → POST TANDA_PREGUNTAS (subtipo: CIERRE_ELICITACION) [PAUSA]
```

**Portal S4 muestra al PO:**
- GI Borrador completo
- Informe del Sub Crítico: 2 rondas, 12 preguntas respondidas, 3 supuestos técnicos para Grafo 2
- Botón: "Confirmar cierre de elicitación"

**PO confirma cierre.**

```
POST /features/AUTO-ESIM-001/hitl/responder { interruptId, accion: "CONFIRMAR_CIERRE" }

→ PATCH /features/AUTO-ESIM-001/estado
    { estado: "ELICITACION_COMPLETADA", giArtefactoId: "gi-borrador-001" }

→ UPDATE sesionelicitacion SET estadoSesion = CERRADA
→ UPDATE feature SET estadoFlujo = GI_BORRADOR, giArtefactoId = "gi-borrador-001"
→ Auto-avance a GI_BORRADOR
→ Grafo 2 puede iniciar
```

---

## Resumen de la ejecución

| Métrica | Valor |
|---|---|
| Rondas ejecutadas | 2 |
| Workers activos | 7 / 8 (Sub UX excluido) |
| Workers que corrieron en ronda 2 | 6 / 7 (Sub Impacto no tenía ítems abiertos) |
| Tandas de preguntas generadas | 1 |
| Preguntas en la tanda | 12 |
| Criterios CERRADOS al cierre | 9 / 9 activos |
| Criterios N/A | 1 (Sub UX excluido) |
| Ítems abiertos al cierre | 0 |
| Supuestos técnicos documentados | 3 (pasan al Grafo 2) |
| Requirements smells detectados | 2 ("reduciendo tiempos", "mejorando experiencia") |
| Requirements smells resueltos | 2 (documentados cualitativamente; NFRs numéricos al Grafo 2) |
