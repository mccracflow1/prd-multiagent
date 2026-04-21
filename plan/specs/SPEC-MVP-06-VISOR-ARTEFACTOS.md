# SPEC-MVP-06: Visor de Artefactos
> **Gestor de Proyecto** — Especificación Detallada de Implementación

| Campo | Valor |
|---|---|
| **MVP** | MVP-06 |
| **Estado Entrada** | `LISTA_PARA_DESARROLLO` (feature completamente especificada) |
| **Estado Salida** | Final (sin transición de estado — solo lectura) |
| **Estimación Total** | 30–40 h |
| **Riesgo** | 🟢 BAJO |
| **Actor HITL** | PO / LT (solo lectura — sin HITL) |
| **Pantalla Portal** | S12 · VISOR_ARTEFACTOS (Frame `np5P0`) |
| **Prerequisito** | MVP-05 completado y verificado |
| **Referencia** | `plan/agents/AGENT-MVP-06-VISOR-ARTEFACTOS.md` |

---

## Concepto Clave

Esta fase no introduce **nuevos agentes, grafos ni tablas de dominio**. Es puramente de presentación. Reutiliza todos los endpoints existentes más dos nuevos: un **agregador** y un **exportador ZIP**.

---

## Descomposición en Etapas

```
Etapa 1 → Etapa 2
API        Angular S12
(8-10h)   (22-30h)
```

---

## Etapa 1 — Endpoints API: Agregador + Exportación

**Objetivo:** Dos endpoints que consolidan y exportan todos los artefactos.

**Estimación:** 8–10 h  
**Responsable sugerido:** Backend Dev #1  
**Prerequisito:** MVP-05 completado (todos los endpoints CRUD ya existen)

### Tareas

#### 1.1 Verificar endpoints existentes (no modificar)

Confirmar que todos estos endpoints funcionan correctamente:

- [ ] `GET /features/{fid}/gi` — GI Final con componentes, ADRs, NFRs
- [ ] `GET /features/{fid}/componentes` — ComponentesTécnicos
- [ ] `GET /features/{fid}/nfrs` — NFRs
- [ ] `GET /features/{fid}/adrs` — ADRs (todos los alcances)
- [ ] `GET /features/{fid}/planes` — PlanDesarrollo
- [ ] `GET /planes/{pid}/hus` — HistoriaUsuario
- [ ] `GET /hus/{huid}/gherkins` — CriterioGherkin
- [ ] `GET /features/{fid}/prds` — PRDs
- [ ] `GET /prds/{prd_id}` — PRD individual

#### 1.2 Endpoint Agregador

- [ ] **`GET /features/{fid}/artefactos-completos`**:

  Implementar con `asyncio.gather()` para máxima eficiencia (no JOINs masivos):

  ```python
  @router.get("/features/{fid}/artefactos-completos")
  async def artefactos_completos(fid: UUID, db: AsyncSession = Depends(get_db)):
      # Verificar que la feature está en LISTA_PARA_DESARROLLO
      feature = await get_feature_or_404(fid, db)
      if feature.estado_flujo != EstadoFlujoFeature.LISTA_PARA_DESARROLLO:
          raise HTTPException(422, "Feature no está en LISTA_PARA_DESARROLLO")

      # Cargar todos en paralelo
      gi, componentes, nfrs, adrs, planes, prds = await asyncio.gather(
          get_gi_final(fid, db),
          get_componentes(fid, db),
          get_nfrs(fid, db),
          get_adrs(fid, db),
          get_planes_con_hus_y_gherkin(fid, db),  # JOIN planesDesarrollo → HUs → Gherkin
          get_prds_con_conflictos(fid, db),
      )

      # Opcional: obtener SE_DIAG + SE_COMP del MCP Server
      diagnostico = await get_diagnostico_from_mcp(fid)  # o None si falla

      return {
          "feature": FeatureResponse.from_orm(feature),
          "gi": gi,
          "componentes": componentes,
          "nfrs": nfrs,
          "adrs": adrs,
          "planes": planes,  # Incluye HUs con gherkins anidados
          "prds": prds,       # Incluye contenido_markdown y conflictos_json
          "diagnostico": diagnostico,  # nullable
      }
  ```

  - [ ] Implementar helper `get_planes_con_hus_y_gherkin`: JOIN `plan_desarrollo` → `historia_usuario` → `criterio_gherkin` (carga anidada eficiente con SQLAlchemy selectinload)
  - [ ] Añadir `Cache-Control: max-age=300` en la respuesta (la feature en LISTA_PARA_DESARROLLO ya no cambia)

#### 1.3 Endpoint de Exportación ZIP

- [ ] **`GET /features/{fid}/exportar`**:

  ```python
  @router.get("/features/{fid}/exportar")
  async def exportar_artefactos(fid: UUID, db: AsyncSession = Depends(get_db)):
      # Cargar artefactos (reutilizar lógica del agregador)
      datos = await get_artefactos_completos_interno(fid, db)

      # Generar ZIP en memoria
      buffer = io.BytesIO()
      with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:

          # GI.md
          gi_content = generar_gi_markdown(datos["gi"], datos["componentes"],
                                           datos["nfrs"])
          zf.writestr(f"{slug}/GI.md", gi_content)

          # ADRs/
          for adr in datos["adrs"]:
              filename = f"{slug}/ADRs/ADR-{adr['id'][:8]}-{slugify(adr['titulo'])}.md"
              zf.writestr(filename, generar_adr_markdown(adr))

          # PRDs/
          for prd in datos["prds"]:
              filename = f"{slug}/PRDs/PRD-{prd['id'][:8]}.md"
              zf.writestr(filename, prd["contenido_markdown"] or "# PRD en construcción")

      buffer.seek(0)
      slug = slugify(datos["feature"]["titulo_idea"])
      return StreamingResponse(
          buffer,
          media_type="application/zip",
          headers={"Content-Disposition": f"attachment; filename=feature-{slug}.zip"}
      )
  ```

  - [ ] Implementar helper `generar_gi_markdown(gi, componentes, nfrs) -> str` — genera Markdown estructurado para GI.md
  - [ ] Implementar helper `generar_adr_markdown(adr) -> str` — genera Markdown para cada ADR con tabla de alternativas
  - [ ] Implementar helper `slugify(text) -> str` — convierte título a slug válido para filename

### Criterios de Aceptación — Etapa 1

- [ ] `GET /features/{fid}/artefactos-completos` retorna todos los artefactos en <500ms para una feature típica
- [ ] Si feature no es `LISTA_PARA_DESARROLLO`: HTTP 422 con mensaje claro
- [ ] `GET /features/{fid}/exportar` descarga un ZIP válido con la estructura correcta
- [ ] El ZIP contiene: `GI.md`, `ADRs/ADR-*.md` (uno por ADR), `PRDs/PRD-*.md` (uno por PRD)
- [ ] Cabecera `Cache-Control: max-age=300` presente en `/artefactos-completos`

---

## Etapa 2 — Frontend Angular S12 (Visor de Artefactos)

**Objetivo:** Vista unificada de todos los artefactos en S12. Solo lectura, sin HITL.

**Estimación:** 22–30 h  
**Responsable sugerido:** Frontend Dev  
**Prerequisito:** Etapa 1 completada

### Tareas

#### 2.1 Servicio ArtefactosService

- [ ] **`ArtefactosService`** (`src/app/services/artefactos.service.ts`):
  ```typescript
  getArtefactosCompletos(fid: string): Observable<ArtefactosCompletos>
    → GET /features/{fid}/artefactos-completos

  exportarZip(fid: string): void
    → GET /features/{fid}/exportar
    → Descarga automática del archivo (usar URL.createObjectURL con Blob)
  ```

#### 2.2 Modelos TypeScript para Visor

- [ ] `interface ArtefactosCompletos` — todo el payload del agregador
- [ ] `interface GiCompleto` — con `componentes`, `nfrs`, `adrs`, `descripcionFuncional`
- [ ] `interface ADR` — con `alternativas: AlternativaADR[]`
- [ ] `interface AlternativaADR` — `{ nombre, descripcion, ventajas[], desventajas[], riesgos[] }`
- [ ] `interface HuConGherkin` — HU con `criteriosGherkin: CriterioGherkin[]`
- [ ] `interface PrdConConflictos` — PRD con `contenidoMarkdown`, `conflictosJson`

#### 2.3 Instalar Renderer Markdown (si no instalado en MVP-05)

- [ ] `npm install ngx-markdown marked dompurify @types/dompurify`
- [ ] Verificar que `MarkdownViewerComponent` ya existe desde MVP-05 o crearlo aquí

#### 2.4 Ruta y Layout Principal

- [ ] Ruta: `/features/:fid/artefactos` → `VisorArtefactosComponent`
- [ ] Guard: si feature no es `LISTA_PARA_DESARROLLO` → mostrar pantalla de error (no redirigir)
- [ ] Skeleton loaders: mostrar mientras carga `ArtefactosService.getArtefactosCompletos()`
- [ ] Estado de error: si la API falla, mostrar mensaje + botón "Reintentar"

Layout S12:
```
┌─────────────────────────────────────────────────────┐
│  Barra superior: nombre de feature + acciones globales │
├─────────────┬───────────────────────────────────────┤
│  Nav lateral │  Área de contenido principal           │
│  (tabs):    │  (cambia según tab activo)             │
│  - Diagnós  │                                         │
│  - Arquit.  │                                         │
│  - HUs      │                                         │
│  - PRDs     │                                         │
└─────────────┴───────────────────────────────────────┘
│  Barra inferior fija: botones globales               │
└─────────────────────────────────────────────────────┘
```

#### 2.5 Tab: Diagnóstico y Comprensión

- [ ] Mostrar solo si `diagnostico != null` en los artefactos
- [ ] Si `diagnostico = null`: mensaje "Diagnóstico no disponible en esta versión"
- [ ] **SE_DIAG**: secciones colapsables
  - Vacíos Detectados (acordeón por área: área + descripción)
  - Supuestos Implícitos (supuesto + riesgo)
  - Contradicciones Detectadas (descripción + elementos)
  - Correcciones del PO (si las hay)
- [ ] **SE_COMP**: tarjetas
  - Qué se va a construir
  - Objetivo de negocio
  - Valor entregado
  - Alcance
  - Fuera de alcance (si aplica)

#### 2.6 Tab: Arquitectura

- [ ] **GI Final — Descripción Funcional**: renderizado con `MarkdownViewerComponent`
- [ ] **ComponentesTécnicos** (tabla):
  ```
  Columnas: Nombre | Tipo (badge) | Responsabilidad | Tecnologías | Interfaces
  Tipo badges: SERVICIO=azul, MODULO=gris, LIBRERIA=verde, CAPA=naranja, WORKER=morado, JOB=amarillo
  Interfaces: chips expandibles (nombre + tipo REST/EVENTO/COLA/RPC + descripción en tooltip)
  ```
- [ ] **NFRs** (tabla con badges de color por tipo):
  ```
  Columnas: Métrica | Valor + Unidad | Tipo (badge) | Contexto
  Colores: LATENCIA=azul, DISPONIBILIDAD=verde, THROUGHPUT=naranja, SEGURIDAD=rojo
  ```
- [ ] **ADRs** (acordeón):
  ```
  Cabecera: Título + Badge tipo (FORMAL/DECISION_IMPLEMENTACION) + Badge alcance (GLOBAL/PROYECTO/FEATURE)
  Al expandir:
    - Contexto (texto)
    - Tabla de alternativas: Nombre | Ventajas | Desventajas | Riesgos (cada celda como lista)
    - Decisión tomada (destacada en verde)
    - Justificación
    - Consecuencias
  ```

#### 2.7 Tab: Historias de Usuario

- [ ] **Acordeón por HistoriaUsuario**:
  ```
  Cabecera: Título + Badge worker responsable + Badge estado (APROBADA/CON_PRD)
  Al expandir:
    - Como [como] / Quiero [quiero] / Para [para]
    - Componente del plan (chip)
    - Dependencias (chips con títulos de HUs dependientes)
    - Tabla de CriterioGherkin:
        Escenario (badge EXITOSO=verde/ERROR=rojo/REGLA_NEGOCIO=naranja) | Dado | Cuando | Entonces
  ```
- [ ] Filtro por estado: `APROBADA` / `CON_PRD`
- [ ] Filtro por worker responsable
- [ ] Búsqueda por título (debounce 300ms)

#### 2.8 Tab: PRDs

- [ ] Si hay múltiples PRDs: selector de PRD (tabs horizontales o dropdown)
- [ ] Por cada PRD:
  - Cabecera: "PRD cubre N HUs: [título HU 1, título HU 2, ...]"
  - Badge de estado (EN_REVISION_LT / APROBADO)
  - `MarkdownViewerComponent` renderizando `contenido_markdown`
- [ ] **Panel de conflictos** (colapsable, siempre visible):
  - Si `conflictos_json.detectados.length = 0`: badge "Sin conflictos" + justificación
  - Si hay conflictos: tabla con columnas: ID | Tipo (badge) | Descripción | Sección | Propuesta Resolución
  - Sub-secciones: Detectados / Resueltos (con ✓) / Excluidos (con nota justificativa)

#### 2.9 Acciones Globales (barra inferior fija)

- [ ] **Botón "Descargar Todo (ZIP)"**:
  ```typescript
  async descargarZip() {
    const blob = await fetch(`/api/features/${fid}/exportar`).then(r => r.blob());
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `feature-${slug}.zip`;
    a.click();
    URL.revokeObjectURL(url);
  }
  ```

- [ ] **Botón "Volver al Dashboard"**: navega a `/`

#### 2.10 Estados de Carga y Error

- [ ] Skeleton loaders mientras carga (por tab independiente usando `async` pipe con signal)
- [ ] Si feature no está en `LISTA_PARA_DESARROLLO`:
  ```
  Tarjeta de error: "Esta feature no está lista para desarrollo.
  Estado actual: [ESTADO] — Volver al Dashboard"
  ```
- [ ] Si API falla: mensaje de error + botón "Reintentar" que re-llama al servicio

#### 2.11 Verificación de Solo Lectura

- [ ] No hay ningún botón de edición visible en S12
- [ ] No hay llamadas a endpoints PUT, POST, DELETE, PATCH desde este componente (excepto la descarga del ZIP)
- [ ] Los datos se cargan una sola vez al entrar a S12 (sin polling, sin SSE)

### Criterios de Aceptación — Etapa 2

- [ ] S12 se carga sin errores para una feature en `LISTA_PARA_DESARROLLO`
- [ ] Todas las tabs muestran datos correctos desde la BD (no datos mock)
- [ ] Tab Arquitectura: tablas de ComponentesTécnicos, NFRs con badges de color, ADRs con alternativas expandibles
- [ ] Tab HUs: acordeón con Gherkin completo (3+ criterios por HU)
- [ ] Tab PRDs: Markdown renderizado correctamente con tabla de conflictos
- [ ] Botón "Descargar ZIP": descarga el archivo con estructura `GI.md + ADRs/ + PRDs/`
- [ ] Cualquier edición hecha en fases anteriores via API se refleja exactamente igual en el Visor
- [ ] La pantalla es completamente de solo lectura
- [ ] Skeleton loaders visibles durante la carga inicial
- [ ] Si feature no es `LISTA_PARA_DESARROLLO`: mensaje de error apropiado (no pantalla en blanco)

---

## Checklist Global de MVP-06

| # | Verificación |
|---|---|
| 1 | S12 carga sin errores para feature en LISTA_PARA_DESARROLLO |
| 2 | `GET /artefactos-completos` retorna todos los artefactos en <500ms |
| 3 | Si feature no es LISTA_PARA_DESARROLLO: HTTP 422 + mensaje en UI |
| 4 | Tab Diagnóstico: SE_DIAG y SE_COMP renderizados (o mensaje si no disponibles) |
| 5 | Tab Arquitectura: ComponentesTécnicos, NFRs con badges, ADRs con alternativas |
| 6 | Tab HUs: acordeón con Gherkin completo |
| 7 | Tab PRDs: Markdown renderizado + mapa de conflictos visible |
| 8 | Descargar ZIP: archivo con GI.md + ADRs/ + PRDs/ |
| 9 | Pantalla es completamente de solo lectura |
| 10 | Skeleton loaders visibles durante carga |

---

## Notas de Implementación

**Rendimiento**: usar `asyncio.gather()` en el agregador, nunca JOINs masivos en una sola query.

**Caché**: cabecera `Cache-Control: max-age=300` en el agregador. La feature en LISTA_PARA_DESARROLLO no cambia.

**Seguridad**: el Markdown generado por los agentes DEBE sanitizarse con DOMPurify antes de renderizar.

**ZIP**: generado en memoria con `io.BytesIO` — no escribir en disco.

---

## Dependencias entre Etapas

```
Etapa 1 (API)
    │
Etapa 2 (Angular S12)
```

Estas dos etapas son secuenciales. Etapa 2 puede iniciarse con datos mock mientras Etapa 1 se finaliza, pero la integración requiere ambas completas.
