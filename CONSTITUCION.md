# Constitución y Principios Fundamentales — BotSquad Studio

Este documento es la **fuente de verdad absoluta** para el diseño, desarrollo, refactorización y escalabilidad de BotSquad Studio. Establece las leyes arquitectónicas, los patrones de diseño y los principios filosóficos inquebrantables del proyecto. Cualquier decisión técnica o PR debe someterse a evaluación contra estos principios.

> **Versión:** 2.0 — Edición Extendida  
> **Última actualización:** Post-planning phase  
> **Alcance:** Angular Portal · FastAPI Backend · LangGraph Agents · MCP Server · PostgreSQL

---

## Índice

1. [La Regla de los Dos Canales](#cap-i)
2. [Soberanía Humana (HITL)](#cap-ii)
3. [Persistencia Selectiva y Validación Estricta](#cap-iii)
4. [Economía de Contexto — Patrón TOON](#cap-iv)
5. [Desacoplamiento y Enjambres](#cap-v)
6. [Observabilidad y Transparencia en Vivo](#cap-vi)
7. [Lenguaje Ubicuo del Dominio](#cap-vii)
8. [Patrones de Diseño y Buenas Prácticas por Componente](#cap-viii)
9. [Arquitectura del Sistema — Modelo C4](#cap-ix)
10. [Domain-Driven Design (DDD)](#cap-x)
11. [Arquitectura Limpia (Clean Architecture)](#cap-xi)
12. [Patrones GoF aplicados al Proyecto](#cap-xii)
13. [Seguridad por Capas](#cap-xiii)
14. [Estrategia de Testing](#cap-xiv)
15. [Performance y Escalabilidad](#cap-xv)
16. [Gestión de Errores y Resiliencia](#cap-xvi)
17. [CI/CD y Ciclo de Vida del Software](#cap-xvii)
18. [Observabilidad Avanzada — Trazabilidad Distribuida](#cap-xviii)
19. [Gestión de Estado del Agente — LangGraph Avanzado](#cap-xix)
20. [MCP Server — Diseño Avanzado y ACL](#cap-xx)
21. [Antipatrones Prohibidos](#cap-xxi)

---

## CAPÍTULO I: La Regla de los Dos Canales (Aislamiento de Responsabilidades) {#cap-i}

Existe una estricta separación entre cómo operan las aplicaciones tradicionales y cómo operan los agentes de IA. Nunca deben cruzarse.

```
┌─────────────────────────────────────────────────────────────┐
│              CANAL DE LA APLICACIÓN                          │
│  Angular Portal  ◄──── HTTP/SSE ────►  FastAPI Backend      │
│                                              │               │
│                                       PATCH estado          │
│                                              ▼               │
│                                       PostgreSQL             │
│                                              ▲               │
│                                       MCP Tools             │
│  LangGraph Grafo 0-4  ◄── MCP ──►   MCP Server             │
│              CANAL DEL AGENTE                                │
└─────────────────────────────────────────────────────────────┘
```

- **Art. 1.1 — Canal de la Aplicación (UI ↔ API Backend):** El portal Frontend (Angular) interactúa **exclusivamente** con el API Backend (FastAPI). El portal NUNCA llama directamente al servidor MCP ni se comunica directamente con los grafos. Todo cambio de estado de la entidad `Feature` se materializa vía `PATCH /features/{fid}/estado`.

- **Art. 1.2 — Canal del Agente (Grafos ↔ MCP Server):** Los grafos de LangGraph interactúan **exclusivamente** con la base de datos a través de las herramientas (Tools) provistas por el Servidor MCP. Los agentes NUNCA ejecutan queries SQL directos ni llaman a los endpoints de la Main API.

- **Art. 1.3 — El Punto de Encuentro:** La Base de Datos (PostgreSQL) es el único punto donde ambos mundos convergen. La API lee lo que los agentes escriben a través de MCP, y los agentes leen (vía MCP) las mutaciones de estado que los humanos hacen vía la API.

- **Art. 1.4 — Señalización de Transiciones Internas:** Los grafos señalan transiciones de estado al terminar su ejecución vía `POST /internal/features/{fid}/estado` usando un service token. Este endpoint interno nunca es expuesto públicamente.

- **Art. 1.5 — Lanzamiento de Grafos:** Los grafos son lanzados como `BackgroundTask` de FastAPI. La API actúa como orquestador de alto nivel; los grafos no se invocan entre sí de forma directa.

---

## CAPÍTULO II: Soberanía Humana (Human-In-The-Loop como Primera Clase) {#cap-ii}

Los agentes actúan como aceleradores, redactores y analistas, pero la decisión final siempre recae en el humano (Product Owner o Líder Técnico).

- **Art. 2.1 — Puntos de Pausa Obligatorios (`interrupt()`):** Los grafos deben detenerse explícitamente antes de cualquier transición de estado crítica. Se usa `interrupt(payload)` de LangGraph donde `payload` es JSON-serializable y describe exactamente qué acción se espera del humano.

- **Art. 2.2 — Vías de Feedback Humano:**
  - **Aprobación directa:** El humano aprueba sin cambios → el grafo avanza.
  - **Edición manual:** El humano edita artefactos via CRUD de la API → el grafo lee el estado actualizado al reanudar.
  - **Rechazo con feedback textual:** El humano envía texto libre → el grafo regenera únicamente los componentes afectados.

- **Art. 2.3 — El Estado Manda:** El estado de la entidad `Feature` (`EstadoFlujoFeature`) dicta qué grafo puede operar. El humano muta este estado vía `PATCH /features/{fid}/estado`, que valida reglas de negocio antes de persistir.

- **Art. 2.4 — Reanudación Correcta:** Para reanudar un grafo pausado, la API llama `ainvoke(Command(resume=valor), config={"configurable": {"thread_id": fid}})`. El `thread_id` es siempre el `id` de la `Feature`.

- **Art. 2.5 — Idempotencia pre-HITL (Regla Crítica):** Todo código que se ejecuta **antes** de un `interrupt()` en un nodo **se re-ejecutará** cuando el grafo se reanude. Por tanto, todas las operaciones de escritura a BD (vía MCP) que precedan a un `interrupt()` DEBEN ser **idempotentes** (preferir `upsert` sobre `insert`). Las operaciones no idempotentes deben colocarse DESPUÉS del `interrupt()`.

  ```python
  # CORRECTO — upsert es idempotente, seguro antes del interrupt
  def nodo_aprobacion(state: EstadoGrafo):
      mcp_tools.gi_upsert(feature_id=state["feature_id"], contenido=state["gi_draft"])
      decision = interrupt({"accion": "revisar_gi", "gi_id": state["gi_id"]})
      # código post-interrupt solo corre una vez
      if decision["aprobado"]:
          mcp_tools.gi_marcar_aprobado(state["gi_id"])
      return Command(update={"aprobado": decision["aprobado"]}, goto="siguiente_nodo")
  
  # INCORRECTO — insert duplicará en cada resume
  def nodo_aprobacion(state: EstadoGrafo):
      audit_id = db.crear_auditoria(...)  # BUG: se duplica en cada resume
      decision = interrupt(...)
  ```

- **Art. 2.6 — Flujo SSE para HITL:**
  ```
  Grafo interrupt() → MCP crea InterruptHITL → SSE emitido
       ↓
  API relay → GET /features/{fid}/hitl/stream (SSE)
       ↓
  Portal recibe evento → muestra UI de aprobación
       ↓
  Humano decide → POST /features/{fid}/hitl/responder
       ↓
  API llama ainvoke(Command(resume=...))
  ```

---

## CAPÍTULO III: Persistencia Selectiva y Validación Estricta {#cap-iii}

No se debe confiar en los LLMs para cumplir validaciones de base de datos ni reglas de negocio críticas.

- **Art. 3.1 — Grafo 0 y Persistencia Selectiva:** Las ideas fuera del dominio (marcadas como `NO_VIABLE`) deben ser rechazadas por el Orquestador usando `Conditional Edges` antes de invocar herramientas de guardado en MCP. No se genera "basura" en la base de datos.

- **Art. 3.2 — Validaciones DSR en Código (FastAPI):** Las reglas duras del negocio se validan **algorítmicamente** al intentar transiciones de estado. El LLM propone; el código de la API dispone y rechaza con HTTP 422 si no se cumplen las condiciones.

  **Checklist DSR completo** (bloquea `GI_FINAL_PENDIENTE → REQ_TECNICOS_APROBADOS`):
  1. GI Final tiene NFRs con valores numéricos (`p95`, `uptime %`, `TPS`, seguridad)
  2. ADRs aprobados con tradeoffs explícitos (mínimo 2 alternativas por ADR)
  3. `ComponentesTécnicos` definidos con responsabilidades
  4. Sin TBDs sin responsable y fecha límite
  5. Sesión de elicitación formalmente cerrada
  6. Sub Crítico de Grafo 2 aprobó el cierre

- **Art. 3.3 — Pydantic como Primera Línea:** Todos los modelos de entrada en FastAPI deben usar Pydantic v2 con validadores explícitos. El modelo nunca llega a la lógica de negocio sin estar validado.

  ```python
  from pydantic import BaseModel, field_validator, model_validator
  
  class TransicionEstadoInput(BaseModel):
      nuevo_estado: EstadoFlujoFeature
      actor: RolUsuario
      checklist_dsr: list[str] | None = None
  
      @model_validator(mode="after")
      def validar_transicion_dsr(self) -> "TransicionEstadoInput":
          if self.nuevo_estado == EstadoFlujoFeature.REQ_TECNICOS_APROBADOS:
              if not self.checklist_dsr or len(self.checklist_dsr) < 6:
                  raise ValueError("Se requieren los 6 ítems del checklist DSR")
          return self
  ```

---

## CAPÍTULO IV: Economía de Contexto — Patrón TOON {#cap-iv}

El límite de tokens de los LLMs es el recurso más valioso y restrictivo del sistema.

- **Art. 4.1 — Prohibición de JSON Crudo:** Nunca se debe inyectar el JSON crudo de la base de datos en un prompt si contiene claves UUID, metadatos de auditoría (`created_at`, `updated_at`, `version`) o campos irrelevantes para el razonamiento del agente.

- **Art. 4.2 — Formato TOON (Token Optimized Object Notation):** El Servidor MCP tiene la responsabilidad ineludible de condensar, filtrar y minimizar cualquier artefacto antes de entregarlo como contexto. Debe retornar:
  - Texto denso en Markdown minimizado
  - Listas planas centradas en valor semántico
  - Sin metadatos de auditoría (UUIDs, timestamps, versiones internas)

  ```python
  # Implementación de TOON en una Tool MCP
  def formatear_gi_toon(gi: GIFinal) -> str:
      """Convierte GI a formato TOON antes de entregarlo al agente."""
      lineas = [f"# GI: {gi.titulo}", ""]
      
      # Solo campos semánticos
      lineas.append(f"**Descripción:** {gi.descripcion_funcional}")
      
      if gi.componentes_tecnicos:
          lineas.append("\n## Componentes")
          for c in gi.componentes_tecnicos:
              lineas.append(f"- **{c.nombre}** ({c.capa}): {c.responsabilidad}")
      
      if gi.nfrs:
          lineas.append("\n## NFRs")
          for nfr in gi.nfrs:
              lineas.append(f"- {nfr.metrica}: {nfr.valor} {nfr.unidad} ({nfr.tipo})")
      
      if gi.adrs:
          lineas.append("\n## ADRs")
          for adr in gi.adrs:
              lineas.append(f"- [{adr.estado}] {adr.titulo}: {adr.decision_elegida}")
      
      # Sin IDs, sin timestamps, sin metadatos internos
      return "\n".join(lineas)
  ```

- **Art. 4.3 — Presupuesto de Tokens por Subagente:** Cada subagente debe operar con un presupuesto máximo de contexto. Los prompts del sistema deben mantenerse por debajo de 2000 tokens. El contexto inyectado (GI, ADRs, etc.) no debe superar 4000 tokens por llamada.

- **Art. 4.4 — Caching de Contexto:** Los artefactos que no cambian entre rondas de un mismo grafo (ej. ADRs GLOBAL en Grafo 0) deben ser cacheados en el estado del grafo y no re-fetched desde MCP en cada nodo.

---

## CAPÍTULO V: Desacoplamiento y Enjambres (Swarm Architecture) {#cap-v}

- **Art. 5.1 — Microservicios de Grafos Independientes:** Cada Grafo (0 al 4) opera como un proceso independiente con su propio `StateGraph`. Los grafos no se invocan entre sí directamente. Cada grafo tiene su propia definición de estado (`TypedDict`).

- **Art. 5.2 — El Despertar por Estado (State-Driven Awakening):** Cuando un grafo termina, señaliza al API (`POST /internal/features/{fid}/estado`). La API valida la transición y decide si despertar el siguiente grafo como `BackgroundTask`.

- **Art. 5.3 — Paralelismo Máximo con `Send` API:** Para subagentes en paralelo se utiliza **innegociablemente** la API `Send` de LangGraph. Esto permite instanciar múltiples workers bajo demanda:

  ```python
  from langgraph.types import Send
  from typing import Annotated
  import operator
  
  class EstadoGrafo1(TypedDict):
      feature_id: str
      gi_borrador_id: str
      resultados_workers: Annotated[list[ResultadoWorker], operator.add]
  
  WORKERS_PARALELOS = [
      "sub_funcional", "sub_ux", "sub_datos",
      "sub_impacto", "sub_legal", "sub_po", "sub_contexto"
  ]
  
  def orquestador_paralelo(state: EstadoGrafo1) -> list[Send]:
      """Fan-out: lanza todos los workers en paralelo."""
      return [
          Send(worker, {
              "feature_id": state["feature_id"],
              "gi_borrador_id": state["gi_borrador_id"],
              "worker_id": worker,
          })
          for worker in WORKERS_PARALELOS
      ]
  ```

- **Art. 5.4 — Nodo Validador Convergente (Sub Crítico):** Tras la ejecución paralela, las salidas convergen en el Sub Crítico antes de emitir el `interrupt()`. El Sub Crítico tiene poder de veto: si detecta inconsistencias, puede redirigir a workers específicos para corrección antes de presentar al humano.

- **Art. 5.5 — Checkpointer Obligatorio para Grafos con HITL:** Todos los grafos que usen `interrupt()` deben compilarse con `PostgresSaver` como checkpointer. El `thread_id` es siempre el UUID de la `Feature`.

  ```python
  from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
  
  async def crear_grafo_con_checkpointer(dsn: str) -> CompiledGraph:
      async with AsyncPostgresSaver.from_conn_string(dsn) as checkpointer:
          await checkpointer.setup()  # solo en primer uso
          return grafo_builder.compile(checkpointer=checkpointer)
  ```

---

## CAPÍTULO VI: Observabilidad y Transparencia en Vivo {#cap-vi}

El usuario final nunca debe quedarse viendo una pantalla de carga estática ("caja negra").

- **Art. 6.1 — Emisión de Progreso (`astream_events`):** Todo grafo emite progreso en tiempo real. El API Backend itera sobre `astream_events` y publica eventos SSE al Portal.

  ```python
  # FastAPI: endpoint SSE que relay eventos del grafo
  @router.get("/features/{fid}/stream")
  async def stream_feature_progress(fid: str, token: str = Depends(auth)):
      async def event_generator():
          async for event in grafo.astream_events(
              input=None,
              config={"configurable": {"thread_id": fid}},
              version="v2"
          ):
              tipo = event["event"]
              nombre = event.get("name", "")
              dato = event.get("data", {})
              
              if tipo == "on_chain_start":
                  yield f"data: {json.dumps({'tipo': 'nodo_iniciado', 'nodo': nombre})}\n\n"
              elif tipo == "on_tool_start":
                  yield f"data: {json.dumps({'tipo': 'herramienta', 'tool': nombre})}\n\n"
              elif tipo == "on_chat_model_stream":
                  chunk = dato.get("chunk", {})
                  yield f"data: {json.dumps({'tipo': 'token', 'contenido': chunk.content})}\n\n"
      
      return StreamingResponse(event_generator(), media_type="text/event-stream")
  ```

- **Art. 6.2 — Multiplexación en la UI (Angular):** El Portal multiplexa eventos SSE para mostrar qué subagente está activo. Cada subagente tiene su propio panel de progreso en la UI. Se usa el `EventSource` API del navegador con reconexión automática.

  ```typescript
  // Angular: servicio SSE
  @Injectable({ providedIn: 'root' })
  export class ProgressoGrafoService {
    private eventSource: EventSource | null = null;
    
    readonly eventos = signal<EventoProgreso[]>([]);
    readonly agenteActivo = signal<string | null>(null);
    
    conectar(featureId: string): void {
      this.eventSource = new EventSource(`/api/features/${featureId}/stream`);
      
      this.eventSource.onmessage = (event) => {
        const dato = JSON.parse(event.data) as EventoProgreso;
        
        if (dato.tipo === 'nodo_iniciado') {
          this.agenteActivo.set(dato.nodo);
        }
        this.eventos.update(eventos => [...eventos, dato]);
      };
      
      this.eventSource.onerror = () => {
        // reconexión automática manejada por el browser
        this.agenteActivo.set(null);
      };
    }
    
    desconectar(): void {
      this.eventSource?.close();
      this.eventSource = null;
    }
  }
  ```

- **Art. 6.3 — Niveles de Granularidad:** Los eventos SSE se clasifican en niveles:
  - `NODO_INICIADO` / `NODO_COMPLETADO` — cambios de nodo en el grafo
  - `HERRAMIENTA_LLAMADA` / `HERRAMIENTA_RESULTADO` — uso de MCP tools
  - `TOKEN_LLM` — streaming token a token del LLM (solo en paneles de chat)
  - `INTERRUPT_PENDIENTE` — el grafo espera acción humana
  - `ERROR_RECUPERABLE` / `ERROR_FATAL` — errores del sistema

---

## CAPÍTULO VII: Lenguaje Ubicuo del Dominio (Español) {#cap-vii}

Para mantener cohesión entre el negocio y la técnica, el DDD obliga a usar el mismo lenguaje en ambos mundos.

- **Art. 7.1 — Core Domain en Español:** Entidades de BD (`Feature`, `HistoriaUsuario`, `PlanDesarrollo`), estados (`BORRADOR`, `ELICITANDO`, `CON_PRD`), roles (`PO`, `LT`), campos de negocio (`titulo`, `descripcion_funcional`, `criterios_aceptacion`) y tipos de negocio (`EstadoFlujoFeature`, `TipoADR`, `TipoNFR`) **en español**.

- **Art. 7.2 — Infraestructura en Inglés:** Variables de framework (`thread_id`, `AuthDependency`, `app.include_router()`), nombres de clases de infraestructura (`BaseRepository`, `AsyncSessionLocal`), decoradores y utilidades genéricas **en inglés**.

- **Art. 7.3 — Nombres de Grafos y Nodos:** Los nodos internos de LangGraph también van en español para coherencia con el dominio:
  ```python
  # CORRECTO
  grafo.add_node("orquestador", nodo_orquestador)
  grafo.add_node("sub_funcional", nodo_sub_funcional)
  grafo.add_node("sub_critico", nodo_sub_critico)
  
  # INCORRECTO
  grafo.add_node("orchestrator", nodo_orquestador)
  grafo.add_node("functional_worker", nodo_sub_funcional)
  ```

---

## CAPÍTULO VIII: Patrones de Diseño y Buenas Prácticas por Componente {#cap-viii}

### 8.1 Frontend — Angular v20+

**Componentes Standalone (sin NgModules)**

En Angular v20+, todos los componentes son standalone por defecto. No se declara `standalone: true` explícitamente.

```typescript
// Componente moderno — sin NgModule, sin standalone: true
@Component({
  selector: 'app-feature-card',
  imports: [CommonModule, RouterLink, AsyncPipe],
  templateUrl: './feature-card.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class FeatureCardComponent {
  // Signals-based inputs (no @Input() decorator)
  feature = input.required<Feature>();
  onAccion = output<AccionFeature>();
  
  // Estado derivado
  readonly estadoClase = computed(() => {
    const mapa: Record<EstadoFlujoFeature, string> = {
      BORRADOR: 'badge-secondary',
      DIAGNOSTICANDO: 'badge-warning',
      ELICITANDO: 'badge-info',
      // ...
    };
    return mapa[this.feature().estado] ?? 'badge-default';
  });
}
```

**Reactividad Total con Signals**

```typescript
@Injectable({ providedIn: 'root' })
export class FeatureStore {
  // Estado privado mutable
  private readonly _features = signal<Feature[]>([]);
  private readonly _cargando = signal(false);
  private readonly _error = signal<string | null>(null);
  
  // API pública de solo lectura
  readonly features = this._features.asReadonly();
  readonly cargando = this._cargando.asReadonly();
  readonly error = this._error.asReadonly();
  
  // Estado derivado
  readonly featuresActivas = computed(() =>
    this._features().filter(f => f.estado !== 'LISTA_PARA_DESARROLLO')
  );
  
  readonly contadorPorEstado = computed(() =>
    this._features().reduce((acc, f) => {
      acc[f.estado] = (acc[f.estado] ?? 0) + 1;
      return acc;
    }, {} as Record<EstadoFlujoFeature, number>)
  );
  
  private readonly http = inject(HttpClient);
  
  async cargarFeatures(proyectoId: string): Promise<void> {
    this._cargando.set(true);
    this._error.set(null);
    try {
      const features = await firstValueFrom(
        this.http.get<Feature[]>(`/api/proyectos/${proyectoId}/features`)
      );
      this._features.set(features);
    } catch (err) {
      this._error.set('Error al cargar features');
    } finally {
      this._cargando.set(false);
    }
  }
}
```

**Reglas de Signals:**

- `signal()` → estado mutable privado
- `computed()` → estado derivado (solo lectura, lazy, memoizado)
- `linkedSignal()` → estado dependiente que se resetea cuando cambia su fuente
- `effect()` → side effects (logs, sincronización con localStorage, etc.)
- `asReadonly()` → exponer señales privadas como solo lectura
- **Prohibido `mutate()`** → usar siempre `update()` o `set()`

**Control Flow Moderno**

```html
<!-- CORRECTO: sintaxis nativa @if, @for, @switch -->
@if (cargando()) {
  <app-skeleton />
} @else if (error()) {
  <app-error [mensaje]="error()!" />
} @else {
  @for (feature of features(); track feature.id) {
    <app-feature-card [feature]="feature" />
  } @empty {
    <app-empty-state mensaje="No hay features aún" />
  }
}

<!-- INCORRECTO: directivas antiguas -->
<div *ngIf="!cargando; else loading">...</div>
<div *ngFor="let feature of features">...</div>
```

**Inyección de Dependencias con `inject()`**

```typescript
// CORRECTO — inject() en lugar de constructor injection
@Component({ ... })
export class FeatureDetailComponent {
  private readonly route = inject(ActivatedRoute);
  private readonly featureStore = inject(FeatureStore);
  private readonly router = inject(Router);
  
  readonly featureId = toSignal(
    this.route.paramMap.pipe(map(p => p.get('id')!))
  );
}

// INCORRECTO — constructor injection
@Component({ ... })
export class FeatureDetailComponent {
  constructor(
    private route: ActivatedRoute,
    private store: FeatureStore,
  ) {}
}
```

**Estrategia de Carga Lazy**

```typescript
// app.routes.ts — lazy loading por feature
export const routes: Routes = [
  {
    path: 'features',
    loadComponent: () => import('./features/feature-list/feature-list.component')
      .then(m => m.FeatureListComponent),
  },
  {
    path: 'features/:id/elicitacion',
    loadComponent: () => import('./features/elicitacion/elicitacion.component')
      .then(m => m.ElicitacionComponent),
    canActivate: [estadoGuard(EstadoFlujoFeature.ELICITANDO)],
  },
];
```

---

### 8.2 API Backend — FastAPI

**Estructura de Módulos**

```
api/
├── routers/
│   ├── features.py          # CRUD + transiciones de estado
│   ├── proyectos.py
│   ├── adrs.py
│   ├── hitl.py              # SSE + reanudación de grafos
│   └── internal.py          # Solo accesible con service token
├── services/
│   ├── feature_service.py   # Lógica de negocio
│   ├── grafo_service.py     # Lanzamiento y reanudación de grafos
│   └── sse_service.py       # Multiplexación SSE
├── repositories/
│   ├── base.py              # BaseRepository genérico
│   ├── feature_repo.py
│   └── adr_repo.py
├── schemas/
│   ├── feature.py           # Modelos Pydantic v2
│   └── transiciones.py
├── models/
│   ├── feature.py           # SQLAlchemy 2.0 mapped_column
│   └── base.py
├── core/
│   ├── config.py            # Settings con pydantic-settings
│   ├── database.py          # AsyncEngine + AsyncSession
│   ├── security.py          # JWT + roles
│   └── machine_estado.py    # Validador de transiciones
└── main.py
```

**Modularidad con APIRouter**

```python
# routers/features.py
from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from api.core.database import get_db
from api.core.security import AuthDependency, RolRequerido
from api.services.feature_service import FeatureService
from api.services.grafo_service import GrafoService
from api.schemas.feature import FeatureCreate, FeatureResponse, TransicionEstadoInput

router = APIRouter(
    prefix="/features",
    tags=["features"],
    dependencies=[Depends(AuthDependency())],  # auth en todo el router
)

@router.patch("/{fid}/estado", response_model=FeatureResponse)
async def transicionar_estado(
    fid: str,
    body: TransicionEstadoInput,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    actor: UsuarioAutenticado = Depends(RolRequerido([Rol.PO, Rol.LT])),
    feature_svc: FeatureService = Depends(),
    grafo_svc: GrafoService = Depends(),
):
    feature = await feature_svc.transicionar(db, fid, body, actor)
    
    # Si la transición activa un nuevo grafo, lanzarlo en background
    if grafo_requerido := ESTADO_A_GRAFO.get(feature.estado):
        background_tasks.add_task(grafo_svc.lanzar, feature.id, grafo_requerido)
    
    return feature
```

**SQLAlchemy 2.0 Asíncrono**

```python
# models/feature.py — mapped_column syntax de SQLAlchemy 2.0
from sqlalchemy import String, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from api.models.base import Base
from api.dominio.estados import EstadoFlujoFeature

class Feature(Base):
    __tablename__ = "features"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    titulo: Mapped[str] = mapped_column(String(255), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(String(2000))
    estado: Mapped[EstadoFlujoFeature] = mapped_column(
        SAEnum(EstadoFlujoFeature), default=EstadoFlujoFeature.BORRADOR
    )
    proyecto_id: Mapped[str] = mapped_column(String(36), ForeignKey("proyectos.id"))
    
    # Relaciones
    historias: Mapped[list["HistoriaUsuario"]] = relationship(back_populates="feature")
    adrs: Mapped[list["ADR"]] = relationship(back_populates="feature")
    nfrs: Mapped[list["NFR"]] = relationship(back_populates="feature")
```

**Repositorio Base Genérico**

```python
# repositories/base.py
from typing import Generic, TypeVar, Type
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from api.models.base import Base

M = TypeVar("M", bound=Base)

class BaseRepository(Generic[M]):
    def __init__(self, model: Type[M]):
        self.model = model
    
    async def get_by_id(self, db: AsyncSession, id: str) -> M | None:
        result = await db.execute(select(self.model).where(self.model.id == id))
        return result.scalar_one_or_none()
    
    async def upsert(self, db: AsyncSession, id: str, datos: dict) -> M:
        obj = await self.get_by_id(db, id)
        if obj:
            for k, v in datos.items():
                setattr(obj, k, v)
        else:
            obj = self.model(id=id, **datos)
            db.add(obj)
        await db.flush()
        await db.refresh(obj)
        return obj
```

**Máquina de Estados en Código**

```python
# core/machine_estado.py
TRANSICIONES_VALIDAS: dict[EstadoFlujoFeature, list[EstadoFlujoFeature]] = {
    EstadoFlujoFeature.BORRADOR: [EstadoFlujoFeature.DIAGNOSTICANDO],
    EstadoFlujoFeature.DIAGNOSTICANDO: [EstadoFlujoFeature.ELICITANDO],
    EstadoFlujoFeature.ELICITANDO: [EstadoFlujoFeature.ELICITACION_COMPLETADA],
    EstadoFlujoFeature.ELICITACION_COMPLETADA: [EstadoFlujoFeature.GI_BORRADOR],
    EstadoFlujoFeature.GI_BORRADOR: [EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS],
    EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS: [EstadoFlujoFeature.GI_FINAL_PENDIENTE],
    EstadoFlujoFeature.GI_FINAL_PENDIENTE: [EstadoFlujoFeature.REQ_TECNICOS_APROBADOS],
    EstadoFlujoFeature.REQ_TECNICOS_APROBADOS: [EstadoFlujoFeature.GENERANDO_HU],
    EstadoFlujoFeature.GENERANDO_HU: [EstadoFlujoFeature.HU_APROBADAS],
    EstadoFlujoFeature.HU_APROBADAS: [EstadoFlujoFeature.LISTA_PARA_DESARROLLO],
}

def validar_transicion(actual: EstadoFlujoFeature, nuevo: EstadoFlujoFeature) -> None:
    permitidos = TRANSICIONES_VALIDAS.get(actual, [])
    if nuevo not in permitidos:
        raise HTTPException(
            status_code=422,
            detail=f"Transición inválida: {actual} → {nuevo}. Permitidas: {permitidos}"
        )
```

---

### 8.3 Orquestación de Agentes — LangGraph

**Estructura de un Grafo Completo**

```python
# grafos/grafo_1_elicitacion.py
from typing import Annotated, TypedDict
import operator
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send, Command, interrupt
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

# Estado del grafo
class EstadoElicitacion(TypedDict):
    feature_id: str
    diagnostico: str
    comprension: str
    resultados_workers: Annotated[list[dict], operator.add]
    resultado_critico: dict | None
    decision_humano: dict | None

# Nodos del grafo
async def nodo_cargar_contexto(state: EstadoElicitacion) -> dict:
    """Carga diagnóstico y comprensión desde MCP."""
    diagnostico = await mcp_client.call_tool("leer_artefacto", {
        "feature_id": state["feature_id"], "tipo": "DIAGNOSTICO"
    })
    comprension = await mcp_client.call_tool("leer_artefacto", {
        "feature_id": state["feature_id"], "tipo": "COMPRENSION"
    })
    return {"diagnostico": diagnostico, "comprension": comprension}

def nodo_distribuir_workers(state: EstadoElicitacion) -> list[Send]:
    """Fan-out a 7 workers paralelos."""
    workers = ["sub_funcional", "sub_ux", "sub_datos",
               "sub_impacto", "sub_legal", "sub_po", "sub_contexto"]
    return [Send(w, {
        "feature_id": state["feature_id"],
        "diagnostico": state["diagnostico"],
        "comprension": state["comprension"],
    }) for w in workers]

async def nodo_sub_critico(state: EstadoElicitacion) -> dict:
    """Valida consistencia y completitud de todos los resultados."""
    # Analiza resultados_workers buscando contradicciones/vacíos
    # Si hay issues, puede redirigir workers específicos
    analisis = await llm.ainvoke(prompt_critico.format(
        resultados=formatear_resultados_toon(state["resultados_workers"])
    ))
    return {"resultado_critico": analisis}

async def nodo_hitl_po(state: EstadoElicitacion) -> Command:
    """Pausa para que el PO revise y cierre la elicitación."""
    gi_borrador_id = state.get("gi_borrador_id")
    
    decision = interrupt({
        "accion": "revisar_elicitacion",
        "gi_borrador_id": gi_borrador_id,
        "mensaje": "Revise el GI Borrador y confirme el cierre de la elicitación",
        "puede_rechazar": True,
    })
    
    if decision.get("cerrar"):
        return Command(
            update={"decision_humano": decision},
            goto="nodo_señalizar_completado"
        )
    else:
        # PO quiere revisar más → redirigir workers específicos
        return Command(
            update={"feedback": decision.get("feedback")},
            goto="nodo_reiterar_workers"
        )

async def nodo_señalizar_completado(state: EstadoElicitacion) -> dict:
    """Llama al API interno para avanzar al estado ELICITACION_COMPLETADA."""
    await http_client.post(
        f"/internal/features/{state['feature_id']}/estado",
        json={"nuevo_estado": "ELICITACION_COMPLETADA"},
        headers={"Authorization": f"Bearer {SERVICE_TOKEN}"}
    )
    return {}

# Construcción del grafo
def construir_grafo() -> StateGraph:
    builder = StateGraph(EstadoElicitacion)
    
    builder.add_node("cargar_contexto", nodo_cargar_contexto)
    builder.add_node("sub_funcional", crear_worker("funcional"))
    builder.add_node("sub_ux", crear_worker("ux"))
    # ... otros workers ...
    builder.add_node("sub_critico", nodo_sub_critico)
    builder.add_node("hitl_po", nodo_hitl_po)
    builder.add_node("señalizar_completado", nodo_señalizar_completado)
    
    builder.add_edge(START, "cargar_contexto")
    builder.add_conditional_edges("cargar_contexto", nodo_distribuir_workers)
    builder.add_edge("sub_funcional", "sub_critico")
    # ... otros workers → sub_critico ...
    builder.add_edge("sub_critico", "hitl_po")
    builder.add_edge("señalizar_completado", END)
    
    return builder
```

**Tipado de Estado con Reductores Correctos**

```python
from typing import Annotated
import operator

# Correcto: lista acumula resultados de workers paralelos
resultados: Annotated[list[ResultadoWorker], operator.add]

# Correcto: campo simple (el último escritor gana)
aprobado: bool

# Correcto: reducer personalizado para mergear dicts
def merge_feedback(base: dict, nuevo: dict) -> dict:
    return {**base, **nuevo}

feedback_acumulado: Annotated[dict, merge_feedback]
```

---

### 8.4 Capa de Memoria — MCP Server (FastMCP)

**Estructura del Servidor MCP**

```python
# mcp_server/main.py
from fastmcp import FastMCP
from mcp_server.middleware.acl import ACLMiddleware
from mcp_server.middleware.toon import TOONFormatterMiddleware
from mcp_server.tools import (
    gi_tools, adr_tools, hu_tools, prd_tools,
    contexto_tools, interrupt_tools
)

mcp = FastMCP(
    name="BotSquad Memory Server",
    instructions="""
    Servidor de memoria gobernada para los grafos de BotSquad Studio.
    Todas las escrituras pasan por validación ACL según el grafo origen.
    Los datos son entregados en formato TOON (comprimido y semántico).
    """,
)

# Middleware ACL — valida permisos por grafo
mcp.add_middleware(ACLMiddleware(
    politicas=POLITICAS_ACL_POR_GRAFO  # Dict grafo → permisos
))

# Middleware TOON — comprime respuestas antes de entregarlas
mcp.add_middleware(TOONFormatterMiddleware())

# Registrar herramientas agrupadas
for tool in gi_tools + adr_tools + hu_tools + prd_tools + contexto_tools + interrupt_tools:
    mcp.add_tool(tool)
```

**Implementación del Middleware ACL**

```python
# mcp_server/middleware/acl.py
from fastmcp.server.middleware import Middleware, MiddlewareContext
from fastmcp.exceptions import ToolError

POLITICAS_ACL_POR_GRAFO: dict[str, set[str]] = {
    "grafo_0": {"leer_diagnostico", "escribir_diagnostico", "leer_adr", "crear_interrupt_hitl"},
    "grafo_1": {"leer_diagnostico", "leer_comprension", "escribir_gi_borrador",
                "crear_sesion_elicitacion", "crear_interrupt_hitl"},
    "grafo_2": {"leer_gi_borrador", "escribir_gi_final", "escribir_componente_tecnico",
                "escribir_adr", "escribir_nfr", "crear_interrupt_hitl"},
    "grafo_3": {"leer_gi_final", "leer_adrs", "escribir_plan_desarrollo",
                "escribir_historia_usuario", "crear_interrupt_hitl"},
    "grafo_4": {"leer_hu", "leer_gi_final", "escribir_prd", "crear_interrupt_hitl"},
}

class ACLMiddleware(Middleware):
    def __init__(self, politicas: dict):
        self.politicas = politicas
    
    async def on_call_tool(self, context: MiddlewareContext, call_next):
        # El grafo se identifica a sí mismo en el argumento 'grafo_origen'
        args = context.message.arguments or {}
        grafo_origen = args.get("grafo_origen")
        tool_name = context.message.name
        
        if grafo_origen and tool_name in self.obtener_tools_restringidas():
            permisos = self.politicas.get(grafo_origen, set())
            if tool_name not in permisos:
                raise ToolError(
                    f"ACL: El grafo '{grafo_origen}' no tiene permiso para '{tool_name}'"
                )
        
        return await call_next(context)
```

**Formato TOON en Tools MCP**

```python
# mcp_server/tools/gi_tools.py
from fastmcp import FastMCP
from mcp_server.repositories.gi_repo import GIRepository
from mcp_server.formatters.toon import formatear_gi_toon

mcp = FastMCP("gi-tools")

@mcp.tool(
    name="leer_gi_borrador",
    description="Lee el GI Borrador de una Feature en formato TOON optimizado para LLMs"
)
async def leer_gi_borrador(feature_id: str, grafo_origen: str) -> str:
    """
    Retorna el GI Borrador en formato TOON.
    NUNCA retorna JSON crudo con UUIDs ni metadatos de auditoría.
    """
    repo = GIRepository()
    gi = await repo.get_by_feature(feature_id, tipo="BORRADOR")
    
    if not gi:
        return f"No existe GI Borrador para la feature {feature_id}"
    
    # Aplicar formato TOON antes de retornar
    return formatear_gi_toon(gi)
```

---

## CAPÍTULO IX: Arquitectura del Sistema — Modelo C4 {#cap-ix}

El sistema se describe en 4 niveles de abstracción. La fuente canónica es `structurizr/workspace.dsl`.

### Nivel 1 — Contexto del Sistema

```
┌────────────────────────────────────────────────────────────┐
│                    BotSquad Studio                          │
│                                                             │
│  ┌─────────┐  HTTP/SSE  ┌──────────────────────────────┐  │
│  │ Product │ ◄────────► │  Portal Angular               │  │
│  │ Owner   │            │  (Frontend)                   │  │
│  └─────────┘            └──────────────────────────────┘  │
│                                        │ REST API           │
│  ┌─────────┐            ┌──────────────▼──────────────┐   │
│  │ Líder   │ ◄────────► │  API Backend (FastAPI)       │   │
│  │ Técnico │            │  + Background Tasks          │   │
│  └─────────┘            └─────────────────────────────┘   │
│                                  │ Lanza grafos  │ CRUD    │
│                         ┌────────▼──────┐  ┌────▼──────┐  │
│                         │  LangGraph    │  │ PostgreSQL │  │
│                         │  Grafos 0-4   │  │           │  │
│                         └───────┬───────┘  └───────────┘  │
│                                 │ MCP                       │
│                         ┌───────▼───────┐                  │
│                         │ MCP Server    │                  │
│                         │ (FastMCP)     │                  │
│                         └───────┬───────┘                  │
│                                 │ SQL (gobernado)           │
│                         ┌───────▼───────┐                  │
│                         │   PostgreSQL  │                  │
│                         └───────────────┘                  │
│                                                             │
│                          ┌──────────┐                      │
│  Grafos 0-4 ────────────►│ LLM API  │ (OpenAI / Anthropic) │
│                          └──────────┘                      │
└────────────────────────────────────────────────────────────┘
```

### Nivel 2 — Contenedores

| Contenedor | Tecnología | Puerto | Responsabilidad |
|---|---|---|---|
| Portal | Angular v20+ | 4200 | UI de gestión del ciclo de vida |
| API Backend | FastAPI + Uvicorn | 8000 | CRUD, transiciones de estado, relay SSE |
| Grafo 0 | LangGraph Python | — (BackgroundTask) | Diagnóstico y comprensión |
| Grafo 1 | LangGraph Python | — | Elicitación de requerimientos |
| Grafo 2 | LangGraph Python | — | Definición técnica |
| Grafo 3 | LangGraph Python | — | Generación de HUs |
| Grafo 4 | LangGraph Python | — | Generación de PRDs |
| MCP Server | FastMCP Python | 8001 | Memoria gobernada de agentes |
| PostgreSQL | PostgreSQL 16 | 5432 | Persistencia de dominio + checkpoints |

### Nivel 3 — Componentes del API Backend

```
FastAPI App
├── Routers
│   ├── /proyectos          → ProyectoRouter
│   ├── /features           → FeatureRouter (estado machine)
│   ├── /features/{id}/hitl → HITLRouter (SSE + reanudación)
│   └── /internal           → InternalRouter (service token)
├── Services
│   ├── FeatureService      → reglas de negocio + validaciones DSR
│   ├── GrafoService        → launch + resume de LangGraph
│   └── SSEService          → gestión de streams SSE activos
└── Repositories
    ├── FeatureRepository
    ├── ADRRepository
    ├── NFRRepository
    └── HITLRepository
```

---

## CAPÍTULO X: Domain-Driven Design (DDD) {#cap-x}

BotSquad Studio sigue los principios de DDD para alinear el modelo de software con el dominio del negocio.

### Bounded Contexts

```
┌─────────────────────────┐    ┌─────────────────────────┐
│   Ciclo de Vida         │    │   Memoria del Agente    │
│   (Application Channel) │    │   (Agent Channel)       │
│                         │    │                         │
│  Feature                │    │  ArtefactoMemoriaAgente │
│  Proyecto               │    │  SesionElicitacion      │
│  ADR (dominio)          │    │  GI Borrador / Final    │
│  NFR                    │    │  PlanDesarrollo         │
│  HistoriaUsuario        │    │  PRD                    │
│  EstadoFlujoFeature     │    │  InterruptHITL          │
└────────────┬────────────┘    └────────────┬────────────┘
             │                              │
             └──────────── PostgreSQL ──────┘
                       (Anti-Corruption Layer: MCP)
```

### Entidades y Agregados

**Raíces de Agregado:**
- `Feature` (raíz principal) — contiene `NFR[]`, `ComponenteTecnico[]`, `ADR[]` feature-scoped
- `Proyecto` — contiene `Feature[]`, `ADR[]` project-scoped
- `PlanDesarrollo` — contiene `HistoriaUsuario[]` con sus `CriterioGherkin[]`

**Objetos de Valor (Value Objects):**
- `EstadoFlujoFeature` — enum inmutable
- `TipoADR` (`FORMAL` | `DECISION_IMPLEMENTACION`)
- `TipoNFR` (`LATENCIA` | `DISPONIBILIDAD` | `SEGURIDAD` | `THROUGHPUT`)
- `EscenarioGherkin` (`EXITOSO` | `ERROR` | `REGLA_NEGOCIO`)

**Servicios de Dominio:**
- `ValidadorTransicion` — valida que un cambio de estado sea permitido
- `EvaluadorChecklistDSR` — verifica los 6 ítems del checklist
- `CompiladorContextoAgente` — prepara el contexto TOON para un subagente

### Repository Pattern (Interfaces de Dominio)

```python
# Interfaces de repositorio definidas en el dominio
from abc import ABC, abstractmethod

class IFeatureRepository(ABC):
    @abstractmethod
    async def get_by_id(self, id: str) -> Feature | None: ...
    
    @abstractmethod
    async def get_by_proyecto(self, proyecto_id: str) -> list[Feature]: ...
    
    @abstractmethod
    async def guardar(self, feature: Feature) -> Feature: ...
    
    @abstractmethod
    async def transicionar_estado(
        self, id: str, nuevo_estado: EstadoFlujoFeature
    ) -> Feature: ...
```

---

## CAPÍTULO XI: Arquitectura Limpia (Clean Architecture) {#cap-xi}

La arquitectura sigue el principio de inversión de dependencias: las capas internas no conocen las capas externas.

```
┌──────────────────────────────────────────────────────────┐
│  Frameworks & Drivers (outermost)                        │
│  Angular · FastAPI · LangGraph · FastMCP · SQLAlchemy    │
├──────────────────────────────────────────────────────────┤
│  Interface Adapters                                       │
│  Controllers · Presenters · Gateways · Repositories      │
├──────────────────────────────────────────────────────────┤
│  Application Business Rules (Use Cases)                  │
│  TransicionarEstadoUseCase · LanzarGrafoUseCase          │
│  ValidarChecklistDSRUseCase · ReanudarGrafoUseCase       │
├──────────────────────────────────────────────────────────┤
│  Enterprise Business Rules (Entities)                    │
│  Feature · Proyecto · ADR · NFR · HistoriaUsuario        │
│  EstadoFlujoFeature · CriterioGherkin                    │
└──────────────────────────────────────────────────────────┘
         Dependency Rule: apunta siempre hacia adentro
```

**Regla de Dependencia:** Las capas internas nunca importan de las externas. Las entidades del dominio no conocen FastAPI, SQLAlchemy, LangGraph ni ningún framework.

```python
# Entidad de dominio — CERO dependencias de frameworks
@dataclass
class Feature:
    id: str
    titulo: str
    descripcion: str
    estado: EstadoFlujoFeature
    proyecto_id: str
    
    def puede_transicionar_a(self, nuevo_estado: EstadoFlujoFeature) -> bool:
        """Lógica de negocio pura — sin frameworks."""
        return nuevo_estado in TRANSICIONES_VALIDAS.get(self.estado, [])
    
    def validar_checklist_dsr(self, checklist: list[str]) -> list[str]:
        """Retorna lista de ítems faltantes."""
        requeridos = {
            "gi_final_con_nfrs", "adrs_con_tradeoffs", "componentes_definidos",
            "sin_tbds_sin_owner", "elicitacion_cerrada", "sub_critico_aprobado"
        }
        return list(requeridos - set(checklist))
```

---

## CAPÍTULO XII: Patrones GoF Aplicados al Proyecto {#cap-xii}

### Patrones Creacionales

**Factory Method** — Creación de workers de grafos
```python
class WorkerFactory:
    """Crea subagentes según su rol en el grafo."""
    
    _builders: dict[str, Callable] = {
        "funcional": crear_worker_funcional,
        "ux": crear_worker_ux,
        "datos": crear_worker_datos,
        "critico": crear_worker_critico,
    }
    
    @classmethod
    def crear(cls, tipo: str, config: WorkerConfig) -> Runnable:
        builder = cls._builders.get(tipo)
        if not builder:
            raise ValueError(f"Tipo de worker desconocido: {tipo}")
        return builder(config)
```

**Builder** — Construcción de prompts complejos
```python
class PromptBuilder:
    """Construye prompts con contexto TOON de forma fluida."""
    
    def __init__(self):
        self._partes: list[str] = []
    
    def con_rol(self, rol: str) -> "PromptBuilder":
        self._partes.append(f"Eres {rol}.")
        return self
    
    def con_contexto_gi(self, gi_toon: str) -> "PromptBuilder":
        self._partes.append(f"\n## General de Ingeniería\n{gi_toon}")
        return self
    
    def con_adrs(self, adrs_toon: str) -> "PromptBuilder":
        self._partes.append(f"\n## ADRs Relevantes\n{adrs_toon}")
        return self
    
    def con_instruccion(self, instruccion: str) -> "PromptBuilder":
        self._partes.append(f"\n## Tu Tarea\n{instruccion}")
        return self
    
    def build(self) -> str:
        return "\n".join(self._partes)
```

### Patrones Estructurales

**Adapter** — Conversión entre modelos de dominio y schemas de API
```python
class FeatureAdapter:
    """Adapta entre Feature (dominio) y FeatureResponse (schema API)."""
    
    @staticmethod
    def to_response(feature: Feature) -> FeatureResponse:
        return FeatureResponse(
            id=feature.id,
            titulo=feature.titulo,
            estado=feature.estado,
            estado_display=ESTADO_LABELS[feature.estado],
            proxima_accion=PROXIMA_ACCION[feature.estado],
        )
```

**Decorator** — Enriquecimiento de MCP Tools con logging
```python
def con_logging_mcp(func):
    """Decorador que agrega logging a cualquier MCP tool."""
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        logger.info(f"MCP Tool llamada: {func.__name__} | args: {kwargs}")
        try:
            resultado = await func(*args, **kwargs)
            logger.info(f"MCP Tool éxito: {func.__name__}")
            return resultado
        except Exception as e:
            logger.error(f"MCP Tool error: {func.__name__} | {e}")
            raise
    return wrapper
```

**Facade** — GrafoService como fachada de LangGraph
```python
class GrafoService:
    """Fachada que oculta la complejidad de LangGraph al resto del sistema."""
    
    async def lanzar(self, feature_id: str, tipo_grafo: str) -> None:
        """Lanza un grafo sin exponer detalles de LangGraph."""
        config = {"configurable": {"thread_id": feature_id}}
        grafo = await self._obtener_grafo(tipo_grafo)
        
        estado_inicial = await self._construir_estado_inicial(feature_id)
        
        # Complejidad de LangGraph queda oculta aquí
        await grafo.ainvoke(estado_inicial, config)
    
    async def reanudar(self, feature_id: str, decision: dict) -> None:
        """Reanuda un grafo pausado sin exponer Command/interrupt."""
        config = {"configurable": {"thread_id": feature_id}}
        grafo = await self._obtener_grafo_activo(feature_id)
        
        await grafo.ainvoke(Command(resume=decision), config)
```

### Patrones de Comportamiento

**Strategy** — Estrategias de feedback del LT en Grafo 4
```python
class EstrategiaFeedbackPRD(ABC):
    @abstractmethod
    async def aplicar(
        self, grafo: CompiledGraph, config: dict, feedback: dict
    ) -> None: ...

class EstrategiaAprobacion(EstrategiaFeedbackPRD):
    async def aplicar(self, grafo, config, feedback):
        await grafo.ainvoke(Command(resume={"tipo": "aprobado"}), config)

class EstrategiaRevisionPuntual(EstrategiaFeedbackPRD):
    """Solo re-ejecuta workers afectados por el feedback."""
    async def aplicar(self, grafo, config, feedback):
        await grafo.ainvoke(
            Command(resume={"tipo": "revision", "secciones": feedback["secciones"]}),
            config
        )

class EstrategiaReconstruccion(EstrategiaFeedbackPRD):
    """Regenera todo el PRD desde cero."""
    async def aplicar(self, grafo, config, feedback):
        await grafo.ainvoke(
            Command(resume={"tipo": "reconstruir", "notas": feedback["notas"]}),
            config
        )

ESTRATEGIAS_FEEDBACK: dict[str, EstrategiaFeedbackPRD] = {
    "aprobado": EstrategiaAprobacion(),
    "revision_puntual": EstrategiaRevisionPuntual(),
    "reconstruir": EstrategiaReconstruccion(),
}
```

**Observer** — SSE como sistema de eventos
```python
class SSEEventBus:
    """Bus de eventos SSE — patrón Observer para progreso de grafos."""
    
    _subscribers: dict[str, list[asyncio.Queue]] = defaultdict(list)
    
    def suscribir(self, feature_id: str) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue()
        self._subscribers[feature_id].append(queue)
        return queue
    
    def desuscribir(self, feature_id: str, queue: asyncio.Queue) -> None:
        self._subscribers[feature_id].discard(queue)
    
    async def publicar(self, feature_id: str, evento: dict) -> None:
        for queue in self._subscribers.get(feature_id, []):
            await queue.put(evento)
```

**State** — Máquina de estados de Feature (patrón State GoF)
```python
# La Feature encapsula su propio comportamiento según su estado
class Feature:
    def accion_disponible_para(self, rol: Rol) -> list[str]:
        """Retorna acciones disponibles según el estado actual y el rol."""
        return ACCIONES_POR_ESTADO_Y_ROL.get((self.estado, rol), [])
```

**Template Method** — Estructura base de todos los workers de grafos
```python
class WorkerBaseGrafo(ABC):
    """Template Method: define el esqueleto de un worker."""
    
    async def ejecutar(self, state: dict) -> dict:
        # 1. Cargar contexto (hook)
        contexto = await self.cargar_contexto(state)
        
        # 2. Construir prompt (implementación base TOON)
        prompt = self.construir_prompt(contexto)
        
        # 3. Ejecutar LLM (puede ser sobreescrito)
        resultado_raw = await self.llamar_llm(prompt)
        
        # 4. Post-procesar (hook)
        resultado = await self.post_procesar(resultado_raw, state)
        
        # 5. Guardar en MCP (hook)
        await self.persistir(resultado, state)
        
        return {"resultados_workers": [resultado]}
    
    @abstractmethod
    async def cargar_contexto(self, state: dict) -> dict: ...
    
    @abstractmethod
    def construir_prompt(self, contexto: dict) -> str: ...
    
    async def llamar_llm(self, prompt: str) -> str:
        return await default_llm.ainvoke(prompt)
    
    @abstractmethod
    async def post_procesar(self, raw: str, state: dict) -> dict: ...
    
    @abstractmethod
    async def persistir(self, resultado: dict, state: dict) -> None: ...
```

---

## CAPÍTULO XIII: Seguridad por Capas {#cap-xiii}

### Autenticación y Autorización

**JWT + Roles:**
```python
# Dos tipos de tokens: usuario y servicio
class TipoToken(str, Enum):
    USUARIO = "usuario"   # PO o LT autenticado
    SERVICIO = "servicio"  # Service token para grafos → API interna

# Middleware de autenticación
async def AuthDependency(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> UsuarioAutenticado:
    payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    
    if payload["tipo"] == TipoToken.SERVICIO:
        raise HTTPException(403, "Tokens de servicio no pueden acceder a endpoints de usuario")
    
    usuario = await user_repo.get_by_id(db, payload["sub"])
    if not usuario:
        raise HTTPException(401, "Usuario no encontrado")
    
    return UsuarioAutenticado(id=usuario.id, rol=usuario.rol)
```

**RBAC (Role-Based Access Control):**
- `PO` → puede crear features, cerrar elicitación, aprobar HUs
- `LT` → puede iniciar definición técnica, aprobar DSR checklist, revisar PRDs
- `SERVICIO` → solo puede llamar endpoints en `/internal/*`

### Seguridad del MCP Server

El MCP Server opera en una red privada y nunca es expuesto públicamente:
- Solo acepta conexiones desde los grafos (misma red Podman)
- Valida `grafo_origen` en cada llamada a Tools sensibles
- Aplica ACL según la matriz definida en AGENTS.md

### Secretos y Configuración

```python
# core/config.py — pydantic-settings carga desde env vars
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    SERVICE_TOKEN: str  # Token para comunicación grafo → API interna
    OPENAI_API_KEY: str
    MCP_SERVER_URL: str = "http://mcp-server:8001"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
```

**Reglas de secretos:**
- Nunca hardcodear secretos en código
- Nunca commitear `.env` al repositorio
- Rotación de `SERVICE_TOKEN` en cada despliegue a producción
- `DATABASE_URL` nunca aparece en logs

---

## CAPÍTULO XIV: Estrategia de Testing {#cap-xiv}

### Pirámide de Tests

```
        ┌─────────────────────┐
        │   E2E Tests (5%)    │  Cypress/Playwright — flujos completos
        ├─────────────────────┤
        │ Integration Tests   │  FastAPI TestClient, LangGraph with
        │       (25%)         │  InMemorySaver, Angular TestBed
        ├─────────────────────┤
        │   Unit Tests (70%)  │  pytest, Jest, Jasmine — puras y rápidas
        └─────────────────────┘
```

### Tests del API Backend (pytest + httpx)

```python
# tests/test_feature_transitions.py
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine

@pytest.fixture
async def client_po(app, db_session):
    """Cliente autenticado como Product Owner."""
    token = crear_test_token(rol=Rol.PO)
    async with AsyncClient(app=app, base_url="http://test") as client:
        client.headers["Authorization"] = f"Bearer {token}"
        yield client

@pytest.mark.asyncio
async def test_transicion_borrador_a_diagnosticando(client_po, feature_en_borrador):
    response = await client_po.patch(
        f"/features/{feature_en_borrador.id}/estado",
        json={"nuevo_estado": "DIAGNOSTICANDO", "actor": "PO"}
    )
    assert response.status_code == 200
    assert response.json()["estado"] == "DIAGNOSTICANDO"

@pytest.mark.asyncio
async def test_transicion_invalida_retorna_422(client_po, feature_en_borrador):
    response = await client_po.patch(
        f"/features/{feature_en_borrador.id}/estado",
        json={"nuevo_estado": "HU_APROBADAS", "actor": "PO"}  # salto inválido
    )
    assert response.status_code == 422
```

### Tests de LangGraph

```python
# tests/test_grafo_elicitacion.py
from langgraph.checkpoint.memory import InMemorySaver

@pytest.mark.asyncio
async def test_grafo_1_lanza_7_workers(mock_mcp_tools):
    """Verifica que el Grafo 1 lanza exactamente 7 workers en paralelo."""
    checkpointer = InMemorySaver()
    grafo = construir_grafo_1().compile(checkpointer=checkpointer)
    
    config = {"configurable": {"thread_id": "test-feature-001"}}
    resultado = await grafo.ainvoke(
        {"feature_id": "test-feature-001"},
        config
    )
    
    assert len(resultado["resultados_workers"]) == 7

@pytest.mark.asyncio
async def test_hitl_pausa_correctamente(mock_mcp_tools):
    """Verifica que el grafo pausa en el punto de HITL."""
    checkpointer = InMemorySaver()
    grafo = construir_grafo_1().compile(checkpointer=checkpointer)
    config = {"configurable": {"thread_id": "test-hitl-001"}}
    
    resultado = await grafo.ainvoke({"feature_id": "test-hitl-001"}, config)
    
    # Debe estar pausado esperando al PO
    assert "__interrupt__" in resultado
    assert resultado["__interrupt__"][0].value["accion"] == "revisar_elicitacion"
```

### Tests del MCP Server

```python
# tests/test_mcp_acl.py
from fastmcp import FastMCP
from fastmcp.testing import MCPTestClient

@pytest.mark.asyncio
async def test_grafo_0_no_puede_escribir_gi(mcp_server):
    async with MCPTestClient(mcp_server) as client:
        result = await client.call_tool(
            "escribir_gi_final",
            {"feature_id": "test-123", "grafo_origen": "grafo_0", "contenido": "..."}
        )
        assert result.is_error
        assert "ACL" in result.error.message

@pytest.mark.asyncio
async def test_grafo_2_puede_escribir_gi(mcp_server):
    async with MCPTestClient(mcp_server) as client:
        result = await client.call_tool(
            "escribir_gi_final",
            {"feature_id": "test-123", "grafo_origen": "grafo_2", "contenido": "..."}
        )
        assert not result.is_error
```

### Tests del Portal Angular

```typescript
// feature-card.component.spec.ts
import { TestBed } from '@angular/core/testing';
import { ComponentFixture } from '@angular/core/testing';

describe('FeatureCardComponent', () => {
  let fixture: ComponentFixture<FeatureCardComponent>;
  
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [FeatureCardComponent],
    }).compileComponents();
    
    fixture = TestBed.createComponent(FeatureCardComponent);
  });
  
  it('muestra badge correcto para estado ELICITANDO', () => {
    fixture.componentRef.setInput('feature', {
      ...mockFeature, estado: 'ELICITANDO'
    });
    fixture.detectChanges();
    
    const badge = fixture.nativeElement.querySelector('.badge');
    expect(badge.classList).toContain('badge-info');
  });
});
```

---

## CAPÍTULO XV: Performance y Escalabilidad {#cap-xv}

### Latencia de Grafos — Estrategias

**Map-Reduce con `Send`:** El uso obligatorio de la API `Send` (Art. 5.3) reduce la latencia de los grafos paralelos. En Grafo 1 con 7 workers, la latencia total es `max(latencia_worker_i)` en lugar de `sum(latencia_worker_i)`.

**Streaming Token a Token:** Los usuarios no esperan la respuesta completa; reciben tokens en tiempo real vía SSE.

**Caching de Contexto en Estado del Grafo:**
```python
# Los ADRs GLOBAL solo se cargan una vez al inicio del grafo
class EstadoGrafo0(TypedDict):
    feature_id: str
    adrs_globales_cacheados: list[dict]  # Cargados en el primer nodo, reutilizados
    diagnostico: str | None
```

### PostgreSQL — Índices Recomendados

```sql
-- Búsquedas frecuentes por estado
CREATE INDEX idx_features_estado ON features(estado);
CREATE INDEX idx_features_proyecto_estado ON features(proyecto_id, estado);

-- Búsquedas de ADRs por scope y estado
CREATE INDEX idx_adrs_alcance_estado ON adrs(alcance, estado);
CREATE INDEX idx_adrs_feature ON adrs(feature_id) WHERE feature_id IS NOT NULL;

-- Búsquedas de HUs por feature
CREATE INDEX idx_hu_feature ON historias_usuario(feature_id);

-- Checkpoints de LangGraph (tabla langgraph_checkpoints)
CREATE INDEX idx_checkpoints_thread ON langgraph_checkpoints(thread_id, checkpoint_ns);
```

### Connection Pooling

```python
# core/database.py — pool configurado para carga concurrente
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=20,        # Conexiones base
    max_overflow=40,     # Conexiones extras bajo carga
    pool_timeout=30,     # Tiempo máximo de espera por conexión
    pool_recycle=3600,   # Reciclar conexiones cada hora
    echo=False,          # Desactivar en producción
)
```

### NFRs por Operación

| Operación | Latencia p95 | Observaciones |
|---|---|---|
| Cambio de estado de Feature | < 200ms | Solo SQL + validación |
| Lanzamiento de grafo (async) | < 500ms | BackgroundTask, responde inmediato |
| Grafo 0 (diagnóstico completo) | < 90s | HITL en medio |
| Grafo 1 (7 workers paralelos) | < 120s | Depende del LLM |
| SSE token streaming | < 100ms primer token | Depende del LLM |
| Lectura de GI (MCP Tool) | < 50ms | Solo PostgreSQL |

---

## CAPÍTULO XVI: Gestión de Errores y Resiliencia {#cap-xvi}

### Estrategia de 4 Niveles en Grafos

| Nivel | Tipo de Error | Estrategia | Implementación |
|---|---|---|---|
| 1 | Transitorio (red, rate limits) | Reintentos automáticos | `RetryPolicy(max_attempts=3)` |
| 2 | Recuperable por LLM | Tool error → LLM corrige | `ToolNode(handle_tool_errors=True)` |
| 3 | Requiere intervención humana | HITL interrupt | `interrupt({"error": msg})` |
| 4 | Fatal (bug, datos corruptos) | Escalar y alertar | `raise` → API marca feature como ERROR |

```python
from langgraph.types import RetryPolicy

# Nodo con retry para llamadas al LLM (rate limits, timeouts)
builder.add_node(
    "sub_funcional",
    nodo_sub_funcional,
    retry_policy=RetryPolicy(
        max_attempts=3,
        initial_interval=2.0,
        backoff_factor=2.0,
        jitter=True,
    )
)
```

### Manejo de Errores en el API

```python
# core/exception_handlers.py
from fastapi import Request
from fastapi.responses import JSONResponse

async def dominio_exception_handler(request: Request, exc: DomainException):
    return JSONResponse(
        status_code=422,
        content={"codigo": exc.codigo, "mensaje": exc.mensaje, "detalle": exc.detalle}
    )

async def grafo_exception_handler(request: Request, exc: GrafoException):
    logger.error(f"Error en grafo: {exc}", exc_info=True)
    # Marcar feature como ERROR_GRAFO en BD
    await feature_service.marcar_error(exc.feature_id, str(exc))
    return JSONResponse(
        status_code=500,
        content={"mensaje": "Error interno en el procesamiento del agente"}
    )
```

### Circuit Breaker para LLM

```python
# Para proteger el sistema ante fallos del proveedor LLM
from circuitbreaker import circuit

@circuit(failure_threshold=5, recovery_timeout=60)
async def llamar_llm_protegido(prompt: str) -> str:
    return await llm.ainvoke(prompt)
```

---

## CAPÍTULO XVII: CI/CD y Ciclo de Vida del Software {#cap-xvii}

### Pipeline de CI (GitHub Actions)

```yaml
# .github/workflows/ci.yml (estructura recomendada)
jobs:
  test-backend:
    - pytest tests/ --cov=api --cov-report=xml
    - ruff check api/
    - mypy api/ --strict
  
  test-frontend:
    - ng test --no-watch --code-coverage
    - ng lint
    - ng build --configuration=production
  
  test-grafos:
    - pytest grafos/tests/ --cov=grafos
  
  test-mcp:
    - pytest mcp_server/tests/
  
  integration:
    - podman compose up --build -d
    - pytest tests/integration/ --timeout=120
    - podman compose down
```

### Checklist de PR

Antes de mergear cualquier PR, verificar:

- [ ] Tests unitarios pasan (`pytest`, `ng test`)
- [ ] Sin errores de linting (`ruff`, `ng lint`)
- [ ] Tipos correctos (`mypy --strict`)
- [ ] Build del portal sin errores (`ng build`)
- [ ] Sin violaciones de la Regla de los Dos Canales (Art. 1)
- [ ] Nuevas transiciones de estado tienen tests
- [ ] Nuevas MCP Tools tienen tests de ACL
- [ ] No hay JSON crudo inyectado en prompts (Art. 4.1)
- [ ] Operaciones pre-HITL son idempotentes (Art. 2.5)

---

## CAPÍTULO XVIII: Observabilidad Avanzada — Trazabilidad Distribuida {#cap-xviii}

### Structured Logging

```python
# Todos los logs son JSON estructurado con contexto de feature
import structlog

logger = structlog.get_logger()

async def nodo_sub_funcional(state: dict) -> dict:
    log = logger.bind(
        feature_id=state["feature_id"],
        grafo="grafo_1",
        nodo="sub_funcional",
    )
    
    log.info("worker_iniciado")
    
    try:
        resultado = await procesar(state)
        log.info("worker_completado", tokens_usados=resultado.get("tokens"))
        return resultado
    except Exception as e:
        log.error("worker_error", error=str(e))
        raise
```

### Métricas Clave

| Métrica | Tipo | Descripción |
|---|---|---|
| `grafo.duracion_segundos` | Histogram | Tiempo total por tipo de grafo |
| `grafo.tokens_total` | Counter | Tokens consumidos por grafo/worker |
| `feature.transicion` | Counter | Transiciones por estado (etiquetadas) |
| `mcp.tool.latencia_ms` | Histogram | Latencia por MCP Tool |
| `hitl.tiempo_respuesta_humano` | Histogram | Tiempo que tarda el humano en responder |
| `sse.conexiones_activas` | Gauge | Conexiones SSE abiertas |

### Health Checks

```python
# /health → liveness probe
@app.get("/health")
async def health():
    return {"status": "ok"}

# /ready → readiness probe
@app.get("/ready")
async def ready(db: AsyncSession = Depends(get_db)):
    await db.execute("SELECT 1")  # verifica conectividad a BD
    return {"status": "ready", "db": "ok"}
```

---

## CAPÍTULO XIX: Gestión de Estado del Agente — LangGraph Avanzado {#cap-xix}

### Diseño del Estado por Grafo

Cada grafo define su propio `TypedDict` de estado. El estado es el contrato entre nodos.

**Principios del diseño de estado:**
1. **Solo datos necesarios** — no incluir campos que no se usen en múltiples nodos
2. **Reductores correctos** — usar `Annotated[list, operator.add]` para acumular resultados de workers paralelos
3. **Datos cacheados explícitamente** — campos que se cargan una vez y se reusan
4. **Sin objetos no serializables** — el estado debe ser JSON-serializable para el checkpointer

```python
class EstadoGrafo2(TypedDict):
    # Input (inmutable)
    feature_id: str
    
    # Contexto cacheado (cargado en primer nodo)
    gi_borrador: str        # TOON string, no objeto
    adrs_relevantes: str    # TOON string
    
    # Resultados de workers paralelos (acumulados con reducer)
    resultados_workers: Annotated[list[ResultadoWorker], operator.add]
    
    # Síntesis del Sub Crítico
    resultado_critico: ResultadoCritico | None
    
    # Decisión del HITL
    decision_lt: DecisionLT | None
    
    # Artefactos producidos
    gi_final_id: str | None
    adrs_creados: Annotated[list[str], operator.add]  # IDs
    nfrs_creados: Annotated[list[str], operator.add]  # IDs
```

### Subgrafos y Modularidad

Para grafos complejos, los sub-flujos pueden ser subgrafos independientes:

```python
# Sub-flujo de revisión del LT como subgrafo
subgrafo_revision_lt = StateGraph(EstadoRevisionLT)
subgrafo_revision_lt.add_node("presentar", nodo_presentar_gi)
subgrafo_revision_lt.add_node("hitl_lt", nodo_hitl_lt)
subgrafo_revision_lt.add_node("procesar_decision", nodo_procesar_decision)
# ...
subgrafo_compilado = subgrafo_revision_lt.compile()

# Integrado en el grafo principal como un nodo
grafo_principal.add_node("revision_lt", subgrafo_compilado)
```

### Time Travel y Debugging

LangGraph permite inspeccionar el historial de checkpoints:

```python
# Inspeccionar el historial de ejecución de una feature (para debugging)
config = {"configurable": {"thread_id": feature_id}}
historial = list(grafo.get_state_history(config))

for checkpoint in historial:
    print(f"Paso: {checkpoint.metadata.get('step')} | Estado: {checkpoint.values.get('estado_actual')}")

# Reintentar desde un checkpoint anterior si hubo un error
checkpoint_anterior = historial[3]  # 4 pasos atrás
resultado = await grafo.ainvoke(None, checkpoint_anterior.config)
```

---

## CAPÍTULO XX: MCP Server — Diseño Avanzado y ACL {#cap-xx}

### Arquitectura del MCP Server

```
FastMCP Server
├── Middleware Pipeline
│   ├── ACLMiddleware          → valida permisos por grafo
│   ├── TOONFormatterMiddleware → comprime respuestas
│   └── AuditMiddleware        → registra cada llamada a Tool
├── Tools
│   ├── gi_tools.py            → CRUD de GI (Borrador y Final)
│   ├── adr_tools.py           → CRUD de ADRs con validación de tipo
│   ├── hu_tools.py            → CRUD de HUs + Gherkin criteria
│   ├── prd_tools.py           → CRUD de PRDs con versiones
│   ├── contexto_tools.py      → Lectura del contexto acumulado
│   └── interrupt_tools.py     → Creación/resolución de InterruptHITL
└── Repositories
    ├── GIRepository
    ├── ADRRepository
    └── HITLRepository
```

### Protocolo de Interacción Grafo ↔ MCP

```
Grafo (LangGraph)                    MCP Server (FastMCP)
        │                                     │
        │─── call_tool("leer_gi_borrador") ──►│
        │    { feature_id, grafo_origen }     │
        │                                     │─ ACL check ─►
        │                                     │─ query DB ───►
        │                                     │─ TOON format ►
        │◄── string en formato TOON ──────────│
        │                                     │
        │─── call_tool("escribir_adr") ───────►│
        │    { feature_id, grafo_origen,      │
        │      tipo_adr: "FORMAL",            │
        │      alternativas: [...] }          │
        │                                     │─ ACL check ─►
        │                                     │─ validar ADR ►
        │                                     │─ upsert BD ──►
        │◄── { adr_id: "..." } ───────────────│
```

### Validaciones en MCP Tools

```python
@mcp.tool(name="escribir_adr")
async def escribir_adr(
    feature_id: str,
    grafo_origen: str,
    tipo_adr: str,
    titulo: str,
    contexto: str,
    alternativas: list[dict],
    decision_elegida: str,
    consecuencias: str,
) -> dict:
    """
    Escribe un ADR. Los ADR FORMAL requieren mínimo 2 alternativas con tradeoffs.
    """
    if tipo_adr == "FORMAL":
        if len(alternativas) < 2:
            raise ToolError("ADR FORMAL requiere al menos 2 alternativas")
        
        for alt in alternativas:
            if "tradeoffs" not in alt or not alt["tradeoffs"]:
                raise ToolError(f"La alternativa '{alt.get('nombre')}' requiere tradeoffs explícitos")
    
    adr = await adr_repo.upsert({
        "feature_id": feature_id,
        "tipo_adr": tipo_adr,
        "titulo": titulo,
        "alternativas": alternativas,
        "decision_elegida": decision_elegida,
        "consecuencias": consecuencias,
        "grafo_origen": grafo_origen,
        "estado": "VIGENTE",
    })
    
    return {"adr_id": adr.id}
```

---

## CAPÍTULO XXI: Antipatrones Prohibidos {#cap-xxi}

Esta es la lista de prácticas que están **explícitamente prohibidas** en BotSquad Studio. Cualquier PR que viole estos puntos debe ser rechazado.

### Antipatrones de Arquitectura

| # | Antipatrón | Violación | Consecuencia |
|---|---|---|---|
| AP-01 | El Portal llama directamente al MCP Server | Art. 1.1 | Rompe el aislamiento de canales |
| AP-02 | Un Grafo llama directamente al API Backend | Art. 1.2 | Acoplamiento circular |
| AP-03 | Un Grafo ejecuta queries SQL directos | Art. 1.2 | Bypasea la gobernanza del MCP |
| AP-04 | Dos grafos se invocan entre sí directamente | Art. 5.1 | Acoplamiento entre fases |

### Antipatrones de LLM y Agentes

| # | Antipatrón | Violación | Consecuencia |
|---|---|---|---|
| AP-05 | Inyectar JSON crudo de BD en un prompt | Art. 4.1 | Desperdicio de tokens, confusión del LLM |
| AP-06 | Delegar validaciones de negocio al LLM | Art. 3.2 | Inconsistencia, datos inválidos |
| AP-07 | `insert` antes de un `interrupt()` | Art. 2.5 | Duplicados en BD al reanudar |
| AP-08 | No usar `Annotated[list, operator.add]` para resultados de workers paralelos | Art. 5.3 | El último worker sobreescribe todos los anteriores |

### Antipatrones de Frontend

| # | Antipatrón | Violación | Consecuencia |
|---|---|---|---|
| AP-09 | Usar `BehaviorSubject`/`Observable` para estado local | Art. 8.1 | Anti-patrón moderno Angular |
| AP-10 | Usar `*ngIf`, `*ngFor` en templates | Art. 8.1 | Sintaxis obsoleta |
| AP-11 | Inyección por constructor en lugar de `inject()` | Art. 8.1 | Código verboso, difícil herencia |
| AP-12 | Componentes sin `OnPush` | Art. 8.1 | Rendimiento degradado |

### Antipatrones de Seguridad

| # | Antipatrón | Consecuencia |
|---|---|---|
| AP-13 | Hardcodear secretos o API keys en código | Fuga de credenciales |
| AP-14 | Exponer el endpoint `/internal` sin service token | Cualquiera puede cambiar estados |
| AP-15 | Logs con datos de usuario (emails, descripciones de features) | Violación de privacidad |

### Antipatrones de Testing

| # | Antipatrón | Consecuencia |
|---|---|---|
| AP-16 | Tests que dependen de orden de ejecución | Tests frágiles, falsos negativos |
| AP-17 | Tests que llaman APIs reales (LLM, BD productiva) | Tests lentos, costosos, no deterministas |
| AP-18 | Tests sin fixtures de BD aislados | Contaminación de datos entre tests |

---

## Glosario Técnico

| Término | Definición |
|---|---|
| **GI** | General de Ingeniería — artefacto central de especificación técnica |
| **HITL** | Human-In-The-Loop — pausa obligatoria para decisión humana |
| **TOON** | Token Optimized Object Notation — formato comprimido para contexto de agentes |
| **DSR Checklist** | 6 ítems que deben completarse antes de aprobar definición técnica |
| **PO** | Product Owner — aprueba diagnóstico, elicitación y HUs |
| **LT** | Líder Técnico — aprueba definición técnica y PRDs |
| **ADR** | Architecture Decision Record — registro de decisión arquitectónica |
| **NFR** | Non-Functional Requirement — requisito no funcional con valor numérico |
| **HU** | Historia de Usuario — unidad de trabajo con criterios Gherkin |
| **PRD** | Product Requirements Document — especificación lista para desarrollo |
| **Sub Crítico** | Subagente validador que bloquea el flujo hasta garantizar completitud |
| **Send API** | Mecanismo de LangGraph para fan-out a workers paralelos |
| **thread_id** | Identificador de conversación en LangGraph = `id` de la Feature |
| **Canal de Aplicación** | Vía UI → API Backend → PostgreSQL |
| **Canal del Agente** | Vía LangGraph → MCP Server → PostgreSQL |

---

*Este documento es vivo y debe actualizarse con cada decisión arquitectónica significativa. Toda ADR que afecte principios aquí establecidos debe referenciar el artículo correspondiente y justificar la excepción o actualización.*

*Fuente de verdad: `CONSTITUCION.md` en la raíz del repositorio.*
