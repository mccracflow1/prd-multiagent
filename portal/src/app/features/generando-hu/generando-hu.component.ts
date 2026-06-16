import {
  Component, OnInit, OnDestroy, signal, computed, ViewChild, ElementRef, effect, inject,
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { Subscription } from 'rxjs';
import { AutoResizeDirective } from '../../shared/directives/auto-resize.directive';
import { HitlService } from '../../core/services/hitl.service';
import { WebSocketService, WS_RECONECTADO } from '../../core/services/websocket.service';
import { ToastService } from '../../core/services/toast.service';
import { FeatureService } from '../../core/services/feature.service';
import { environment } from '../../../environments/environment';
import { Feature, InterruptHITL, LanzarPRDResponse } from '../../core/models/domain';
import { FeatureShellComponent } from '../../shared/feature-shell/feature-shell.component';
import { LoadingScreenComponent } from '../../shared/loading-screen/loading-screen.component';

// ── Interfaces ────────────────────────────────────────────────────────────────

interface MensajeChat {
  tipo: 'worker' | 'sistema' | 'interrupt' | 'critico' | 'ronda' | 'po';
  subagente?: string;
  texto?: string;
  workerCard?: WorkerCard;
  criticoCard?: CriticoCard;
  rondaNum?: number;
  timestamp: Date;
}

interface WorkerCard {
  subagente: string;
  ronda: number;
  analisis: string;
  husGeneradas?: number;
}

interface CriticoCard {
  ronda: number;
  analisis: string;
  completitudTotal: boolean;
}

interface ComponentePlan {
  nombre: string;
  worker: string;
  descripcion: string;
  hus_estimadas: number;
  areas_funcionales: string[];
}

interface PlanDesarrollo {
  objetivos: string[];
  componentes: ComponentePlan[];
}

interface HuTile {
  hu_id: string;
  titulo: string;
  worker: string;
  componente: string;
}

interface HuDetalle {
  id: string;
  plan_desarrollo_id: string;
  titulo: string;
  descripcion: string;
  worker_responsable: string;
  componente_desarrollo: string;
  estado: string;
  comentario_po?: string;
  // ── Campos enriquecidos ──────────────────────────────────────────
  pasos_flujo?: string[];
  notas_tecnicas?: string[];
  story_points?: number;
  dependencias?: string[];
  modulos_impactados?: string[];
  orden?: number;
  criterios?: CriterioGherkin[];
}

interface CriterioGherkin {
  id: string;
  hu_id: string;
  escenario: 'EXITOSO' | 'ERROR' | 'REGLA_NEGOCIO' | 'PERFORMANCE' | 'SEGURIDAD' | 'CONCURRENCIA';
  dado: string;
  cuando: string;
  entonces: string;
}

interface HuGroup {
  componente: string;
  worker: string;
  hus: HuDetalle[];
}

// ── Helpers ───────────────────────────────────────────────────────────────────

function nombreSubagentePor(raw: string): string {
  const n = raw.toLowerCase();
  if (n.includes('critico') || n.includes('crítico'))           return 'Revisor Crítico';
  if (n.includes('backend'))                                    return 'Ingeniero Backend';
  if (n.includes('frontend'))                                   return 'Desarrollador Frontend';
  if (n.includes('datos') || n.includes('data'))                return 'Especialista de Datos';
  if (n.includes('integraci'))                                  return 'Integrador de Sistemas';
  if (n.includes('devops') || n.includes('infraestructura'))    return 'Ingeniero DevOps';
  if (n.includes('seguridad') || n.includes('privacidad'))      return 'Especialista en Seguridad';
  if (n.includes('arquitecto'))                                 return 'Arquitecto de Sistemas';
  if (n.includes('funcional'))                                  return 'Analista Funcional';
  if (n.includes('performance'))                                return 'Analista de Rendimiento';
  if (n.includes('riesgo'))                                     return 'Analista de Riesgos';
  if (n.includes('deuda'))                                      return 'Auditor de Deuda Técnica';
  if (n.includes('ux') || n.includes('experiencia'))            return 'Diseñador UX';
  if (n.includes('tecnico') || n.includes('técnico'))           return 'Arquitecto Técnico';
  if (n.includes('objetivo') || n.includes('vision'))           return 'Visionario de Producto';
  if (n.includes('requisito'))                                  return 'Analista de Requisitos';
  if (n.includes('orch'))                                       return 'Coordinador IA';
  if (n.includes('po'))                                         return 'Product Owner';
  if (n.includes('lt'))                                         return 'Lead Técnico';
  return 'Agente IA';
}

function chipClasePor(subagente: string): string {
  const n = subagente.toLowerCase();
  if (n.includes('critico') || n.includes('crítico'))           return 'chip-critico';
  if (n.includes('backend'))                                    return 'chip-backend';
  if (n.includes('frontend'))                                   return 'chip-frontend';
  if (n.includes('datos'))                                      return 'chip-datos';
  if (n.includes('integracion') || n.includes('integraci'))     return 'chip-integraciones';
  if (n.includes('devops'))                                     return 'chip-devops';
  if (n.includes('seguridad'))                                  return 'chip-seguridad';
  return 'chip-orch';
}

function chipFamiliaPor(subagente: string): string {
  const n = subagente.toLowerCase();
  if (n.includes('critico') || n.includes('crítico') || n.includes('riesgo') || n.includes('deuda')) return 'chip-familia-control';
  if (n.includes('datos') || n.includes('data'))                return 'chip-familia-datos';
  if (n.includes('backend') || n.includes('frontend') || n.includes('arquitecto') || n.includes('integraci') || n.includes('devops') || n.includes('infraestructura') || n.includes('seguridad') || n.includes('privacidad') || n.includes('performance') || n.includes('tecnico') || n.includes('técnico')) return 'chip-familia-tecnica';
  if (n.includes('funcional') || n.includes('ux') || n.includes('experiencia') || n.includes('impacto') || n.includes('legal') || n.includes('contexto') || n.includes('objetivo') || n.includes('vision') || n.includes('requisito')) return 'chip-familia-negocio';
  return 'chip-familia-orch';
}

// ── Componente ────────────────────────────────────────────────────────────────

@Component({
  selector: 'app-generando-hu',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterModule, FeatureShellComponent, LoadingScreenComponent, AutoResizeDirective],
  templateUrl: './generando-hu.component.html',
  styleUrl: './generando-hu.component.css',
})
export class GenerandoHuComponent implements OnInit, OnDestroy {
  private http = inject(HttpClient);

  @ViewChild('logEl') logEl!: ElementRef<HTMLDivElement>;

  feature      = signal<Feature | null>(null);
  interrupt    = signal<InterruptHITL | null>(null);
  mensajes     = signal<MensajeChat[]>([]);
  cargando     = signal(true);
  respondiendo = signal(false);

  // Plan y HUs
  planActual     = signal<PlanDesarrollo | null>(null);
  planId         = signal<string>('');
  planTotalHus   = signal<number>(0);
  husLista       = signal<HuTile[]>([]);       // tiles en vivo desde WS
  husDetalles    = signal<HuDetalle[]>([]);    // detalle completo desde API
  cargandoHUs    = signal(false);

  // Estado en tiempo real
  rondaActual    = signal<number>(0);
  grafoTerminado = signal(false);
  husAprobadas   = signal(false);

  // Selección de HUs para generar PRD
  huSeleccionadas  = signal<Set<string>>(new Set());
  generandoPRD     = signal(false);
  algunaSeleccionada = computed(() => this.huSeleccionadas().size > 0);

  // Historial mode — read-only, loaded from ?historial=true
  modoHistorial  = signal(false);

  // Pestaña activa del panel derecho
  tabDer = signal<'plan' | 'hus'>('plan');

  // HITL
  rechazoPlanTexto = signal('');
  iteracionTexto   = signal('');
  modoRechazoPlan  = signal(false);
  modoIteracion      = signal(false);
  gruposColapsados   = signal<Set<string>>(new Set());

  // Panel resize
  panelLogWidth = signal(420);

  onResizeStart(e: MouseEvent): void {
    e.preventDefault();
    const startX = e.clientX;
    const startW = this.panelLogWidth();
    const onMove = (ev: MouseEvent) => {
      const delta = ev.clientX - startX;
      this.panelLogWidth.set(Math.max(260, Math.min(720, startW + delta)));
    };
    const onUp = () => {
      document.removeEventListener('mousemove', onMove);
      document.removeEventListener('mouseup', onUp);
    };
    document.addEventListener('mousemove', onMove);
    document.addEventListener('mouseup', onUp);
  }

  // Computed: HUs agrupadas por componente, ordenadas según plan
  husAgrupadas = computed<HuGroup[]>(() => {
    const plan = this.planActual();
    const componentOrder = new Map<string, number>();
    if (plan) {
      plan.componentes.forEach((c, i) => componentOrder.set(c.nombre, i));
    }
    const sortedHus = [...this.husDetalles()].sort((a, b) => {
      const ai = (componentOrder.get(a.componente_desarrollo) ?? 999) * 1000 + (a.orden ?? 999);
      const bi = (componentOrder.get(b.componente_desarrollo) ?? 999) * 1000 + (b.orden ?? 999);
      return ai - bi;
    });
    const grupos = new Map<string, HuGroup>();
    for (const hu of sortedHus) {
      const key = hu.componente_desarrollo || 'General';
      if (!grupos.has(key)) {
        grupos.set(key, { componente: key, worker: hu.worker_responsable || '', hus: [] });
      }
      grupos.get(key)!.hus.push(hu);
    }
    return Array.from(grupos.values()).sort((a, b) =>
      (componentOrder.get(a.componente) ?? 999) - (componentOrder.get(b.componente) ?? 999)
    );
  });

  // Computed: lista plana de HUs ordenadas globalmente (componente_index * 1000 + orden)
  husOrdenadas = computed<HuDetalle[]>(() => {
    const plan = this.planActual();
    const componentOrder = new Map<string, number>();
    if (plan) {
      plan.componentes.forEach((c, i) => componentOrder.set(c.nombre, i));
    }
    return [...this.husDetalles()].sort((a, b) => {
      const ai = (componentOrder.get(a.componente_desarrollo) ?? 999) * 1000 + (a.orden ?? 999);
      const bi = (componentOrder.get(b.componente_desarrollo) ?? 999) * 1000 + (b.orden ?? 999);
      return ai - bi;
    });
  });

  // Computed: mapa hu.id → posición global (1-based) según ordenación global.
  // Garantiza que cada HU tenga un número único aunque varios workers usen el mismo orden interno.
  globalIndexMap = computed<Map<string, number>>(() => {
    const map = new Map<string, number>();
    this.husOrdenadas().forEach((hu, i) => map.set(hu.id, i + 1));
    return map;
  });

  get tieneInterruptActivo(): boolean {
    return !!this.interrupt() && this.interrupt()?.estado === 'ESPERANDO_RESPUESTA';
  }

  get esInterruptPlanRevision(): boolean {
    return (this.interrupt()?.tipo as string) === 'PLAN_REVISION';
  }

  get esInterruptHuRevision(): boolean {
    return (this.interrupt()?.tipo as string) === 'HU_REVISION';
  }

  featureId = '';
  private wsSub?: Subscription;
  private queryParamSub?: Subscription;
  private pollTimer?: ReturnType<typeof setInterval>;

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private featureSvc: FeatureService,
    private hitlSvc: HitlService,
    private wsSvc: WebSocketService,
    private toast: ToastService,
  ) {
    effect(() => {
      this.mensajes();
      setTimeout(() => {
        if (this.logEl?.nativeElement) {
          this.logEl.nativeElement.scrollTop = this.logEl.nativeElement.scrollHeight;
        }
      }, 50);
    });
  }

  ngOnInit(): void {
    this.featureId = this.route.snapshot.paramMap.get('id') ?? '';
    this.queryParamSub = this.route.queryParamMap.subscribe(params => {
      const historial = params.get('historial') === 'true';
      const wasHistorial = this.modoHistorial();
      this.modoHistorial.set(historial);
      // When exiting historial mode on the same component instance, reconnect WS
      if (wasHistorial && !historial && this.feature()) {
        const estado = this.feature()!.estado_flujo_feature;
        if (estado === 'GENERANDO_HU') {
          this.wsSub?.unsubscribe();
          this.wsSvc.disconnect();
          this.conectarWS();
          this.cargarInterruptActivo();
        }
      }
    });
    this.cargarFeature();
  }

  ngOnDestroy(): void {
    this.wsSub?.unsubscribe();
    this.queryParamSub?.unsubscribe();
    this.wsSvc.disconnect();
    this.detenerPolling();
  }

  // ── Carga inicial ──────────────────────────────────────────────────────────

  private cargarFeature(): void {
    this.featureSvc.obtener(this.featureId).subscribe({
      next: (f) => {
        this.feature.set(f);
        const estado = f.estado_flujo_feature;
        const estadosValidos = ['GENERANDO_HU'];
        if (!estadosValidos.includes(estado)) {
          this.cargando.set(false);
          // If already approved, redirect to dedicated screen
          if (estado === 'HU_APROBADAS' || estado === 'LISTA_PARA_DESARROLLO') {
            this.router.navigate(['/hu-aprobadas', this.featureId]);
          } else {
            this.toast.info('Estado no coincide', `Feature en "${estado}". Redirigiendo.`);
            this.router.navigate(['/'], { queryParams: { proyecto: f.proyecto_id } });
          }
          return;
        }
        this.cargando.set(false);

        // Siempre intentar cargar plan (puede existir aunque estemos en GENERANDO_HU)
        this.cargarPlanYHUs();

        // GENERANDO_HU: conectar WS + cargar interrupt activo + polling defensivo
        if (!this.modoHistorial()) {
          this.conectarWS();
          this.cargarHistorial();
          this.cargarInterruptActivo();
          this.iniciarPolling();
        }
      },
      error: (e) => {
        this.toast.fromHttpError(e, 'Error al cargar feature');
        this.cargando.set(false);
      },
    });
  }

  // ── Plan y HUs desde API ───────────────────────────────────────────────────

  private cargarPlanYHUs(): void {
    this.http.get<{ id: string; componentes_desarrollo: Record<string, unknown>; total_hus_estimadas: number }[]>(
      `${environment.apiUrl}/planes-desarrollo/?feature_id=${this.featureId}`
    ).subscribe({
      next: (plans) => {
        if (plans.length > 0) {
          const plan = plans[0];
          this.planId.set(plan.id);
          this.planTotalHus.set(plan.total_hus_estimadas ?? 0);
          const planData = plan.componentes_desarrollo;
          if (planData) {
            this.planActual.set({
              objetivos: (planData['objetivos'] as string[] | undefined) ?? [],
              componentes: ((planData['componentes'] as Record<string, unknown>[] | undefined) ?? []).map((c) => ({
                nombre: String(c['nombre'] ?? ''),
                worker: String(c['worker'] ?? ''),
                descripcion: String(c['descripcion'] ?? ''),
                hus_estimadas: Number(c['hus_estimadas'] ?? 0),
                areas_funcionales: (c['areas_funcionales'] as string[] | undefined) ?? [],
              })),
            });
          }
          this.fetchHUsByPlanId(plan.id);
        }
      },
      error: () => {},
    });
  }

  private fetchHUs(): void {
    const planIdVal = this.planId();
    if (planIdVal) {
      this.fetchHUsByPlanId(planIdVal);
    } else {
      this.cargarPlanYHUs();
    }
  }

  private fetchHUsByPlanId(planId: string): void {
    this.cargandoHUs.set(true);
    this.http.get<HuDetalle[]>(
      `${environment.apiUrl}/historias-usuario/?plan_desarrollo_id=${planId}`
    ).subscribe({
      next: (hus) => {
        this.husDetalles.set(hus);
        this.cargandoHUs.set(false);
      },
      error: () => this.cargandoHUs.set(false),
    });
  }

  // ── WebSocket ──────────────────────────────────────────────────────────────

  private conectarWS(): void {
    this.wsSub?.unsubscribe();
    this.wsSub = this.wsSvc.connect(this.featureId, environment.grafo3Url).subscribe({
      next: (msg) => this.procesarMensajeWS(msg as Record<string, unknown>),
    });
  }

  private procesarMensajeWS(msg: Record<string, unknown>): void {
    const tipoEvento = msg['tipo_evento'] as string;
    const payload = (msg['payload'] ?? {}) as Record<string, unknown>;

    if (tipoEvento === WS_RECONECTADO) {
      this.cargarInterruptActivo();
      return;
    }

    switch (tipoEvento) {

      case 'PLAN_HU_LISTO': {
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: 'Plan de Historias de Usuario generado.',
          timestamp: new Date(),
        }]);
        break;
      }

      case 'PLAN_REVISION_INTERRUPT': {
        this.hitlSvc.getInterruptActivoGrafo3(this.featureId).subscribe({
          next: (i) => { if (i?.estado === 'ESPERANDO_RESPUESTA') this.recibirInterrupt(i); },
          error: () => {},
        });
        this.tabDer.set('plan');
        this.toast.info('Plan listo para revision', 'Por favor revisa el Plan de HUs antes de aprobar.');
        break;
      }

      case 'PLAN_APROBADO': {
        this.interrupt.set(null);
        this.iniciarPolling();
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: 'Plan aprobado. Iniciando generacion paralela de Historias de Usuario...',
          timestamp: new Date(),
        }]);
        break;
      }

      case 'PLAN_RECHAZADO': {
        this.interrupt.set(null);
        this.planActual.set(null);
        this.husLista.set([]);
        this.iniciarPolling();
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: `Plan rechazado. Re-planificando...`,
          timestamp: new Date(),
        }]);
        break;
      }

      case 'RONDA_INICIADA': {
        const ronda = Number(payload['ronda'] ?? 0);
        this.rondaActual.set(ronda);
        this.mensajes.update((l) => [...l, {
          tipo: 'ronda',
          rondaNum: ronda,
          texto: `Ronda ${ronda} — Workers generando HUs en paralelo`,
          timestamp: new Date(),
        }]);
        break;
      }

      case 'WORKER_COMPLETADO': {
        const sub = String(payload['subagente'] ?? 'Worker');
        const ronda = Number(payload['ronda'] ?? this.rondaActual());
        const analisis = String(payload['analisis'] ?? '');
        const husGeneradas = Number(payload['n_hus'] ?? payload['husGeneradas'] ?? payload['hus_generadas'] ?? 0);
        const card: WorkerCard = { subagente: sub, ronda, analisis, husGeneradas: husGeneradas || undefined };
        this.mensajes.update((l) => [...l, {
          tipo: 'worker', subagente: sub, workerCard: card, timestamp: new Date(),
        }]);
        break;
      }

      case 'HU_GENERADA': {
        const hu_id = String(payload['hu_id'] ?? '');
        const titulo = String(payload['titulo'] ?? 'HU');
        const worker = String(payload['worker'] ?? '');
        const componente = String(payload['componente'] ?? '');
        this.husLista.update((l) => [...l, { hu_id, titulo, worker, componente }]);
        // Cambiar a pestaña HUs cuando empieza la generacion
        if (this.tabDer() === 'plan') this.tabDer.set('hus');
        break;
      }

      case 'RONDA_COMPLETADA': {
        const ronda = Number(payload['ronda'] ?? 0);
        this.rondaActual.set(ronda);
        break;
      }

      case 'SUB_CRITICO_EVALUACION': {
        const ronda = Number(payload['ronda'] ?? this.rondaActual());
        const card: CriticoCard = {
          ronda,
          analisis: String(payload['analisis'] ?? ''),
          completitudTotal: Boolean(payload['completitudTotal']),
        };
        this.mensajes.update((l) => [...l, {
          tipo: 'critico', subagente: 'Sub Critico', criticoCard: card, timestamp: new Date(),
        }]);
        break;
      }

      case 'HUS_LISTAS': {
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: 'Todas las HUs generadas. Esperando revision del PO.',
          timestamp: new Date(),
        }]);
        break;
      }

      case 'HU_REVISION_INTERRUPT': {
        this.hitlSvc.getInterruptActivoGrafo3(this.featureId).subscribe({
          next: (i) => { if (i?.estado === 'ESPERANDO_RESPUESTA') this.recibirInterrupt(i); },
          error: () => {},
        });
        this.fetchHUs();
        this.tabDer.set('hus');
        this.toast.info('HUs listas para revision', 'Por favor revisa las Historias de Usuario.');
        break;
      }

      case 'HU_APROBADAS': {
        this.interrupt.set(null);
        this.detenerPolling();
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: 'Historias de Usuario aprobadas. Redirigiendo...',
          timestamp: new Date(),
        }]);
        this.router.navigate(['/hu-aprobadas', this.featureId]);
        break;
      }

      case 'HU_EN_ITERACION': {
        this.interrupt.set(null);
        this.modoIteracion.set(false);
        this.iteracionTexto.set('');
        this.husLista.set([]);
        this.husDetalles.set([]);
        this.iniciarPolling();
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: 'Iteracion solicitada. Los workers refinaran las Historias de Usuario...',
          timestamp: new Date(),
        }]);
        break;
      }

      case 'GRAFO_COMPLETADO': {
        this.interrupt.set(null);
        this.detenerPolling();
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: 'Grafo 3 completado. Redirigiendo a HUs aprobadas...',
          timestamp: new Date(),
        }]);
        this.router.navigate(['/hu-aprobadas', this.featureId]);
        break;
      }

      case 'GRAFO_ERROR': {
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: `Error en el Grafo 3: ${payload['error'] ?? payload['mensaje'] ?? 'sin detalle'}`,
          timestamp: new Date(),
        }]);
        this.toast.error('Error en el Grafo 3', String(payload['error'] ?? payload['mensaje'] ?? 'sin detalle'));
        break;
      }

      case 'RESPUESTA_DUPLICADA_IGNORADA': {
        this.toast.info('Respuesta duplicada', 'Esta respuesta ya fue procesada.');
        break;
      }

      case 'INTERRUPT_HITL': {
        const interruptId = payload['interrupt_id'] as string | undefined;
        if (interruptId) {
          this.hitlSvc.getInterruptActivoGrafo3(this.featureId).subscribe({
            next: (i) => { if (i?.estado === 'ESPERANDO_RESPUESTA') this.recibirInterrupt(i); },
            error: () => {},
          });
        }
        break;
      }
    }
  }

  private cargarInterruptActivo(): void {
    this.hitlSvc.getInterruptActivoGrafo3(this.featureId).subscribe({
      next: (interrupt) => {
        if (interrupt?.estado === 'ESPERANDO_RESPUESTA') {
          this.recibirInterrupt(interrupt);
        }
      },
      error: () => {},
    });
  }

  private cargarHistorial(): void {
    this.hitlSvc.getSesionHistorialGrafo3(this.featureId).subscribe({
      next: ({ interrupts }) => {
        if (!interrupts?.length) return;

        for (const interrupt of interrupts) {
          // Solo mostrar interrupts que fueron respondidos
          if (interrupt.estado !== 'RESPONDIDO') continue;

          const payload = interrupt.payload ?? {};
          const respuesta = interrupt.respuesta ?? {};

          // PLAN_REVISION — el PO respondió al plan
          if (interrupt.tipo === 'PLAN_REVISION') {
            const tipo = respuesta['tipo'] as string ?? '';
            this.mensajes.update((l) => [...l, {
              tipo: 'interrupt',
              subagente: 'PO',
              texto: tipo === 'RECHAZAR_PLAN'
                ? 'Plan rechazado. Solicita ajustes.'
                : tipo === 'SOLICITAR_ITERACION'
                  ? 'Iteración solicitada.'
                  : 'Plan aprobado.',
              timestamp: new Date(interrupt.respondido_en ?? interrupt.creado_en),
            }]);
          }

          // HU_REVISION — el PO respondió a las HUs
          if (interrupt.tipo === 'HU_REVISION') {
            const tipo = respuesta['tipo'] as string ?? '';
            this.mensajes.update((l) => [...l, {
              tipo: 'interrupt',
              subagente: 'PO',
              texto: tipo === 'APROBAR_HUS'
                ? 'HUs aprobadas.'
                : tipo === 'SOLICITAR_ITERACION'
                  ? 'Iteración solicitada.'
                  : 'Respuesta registrada.',
              timestamp: new Date(interrupt.respondido_en ?? interrupt.creado_en),
            }]);
          }
        }
      },
      error: () => {},
    });
  }

  // ── Polling defensivo ──────────────────────────────────────────────────────

  private iniciarPolling(): void {
    this.detenerPolling();
    this.pollTimer = setInterval(() => {
      if (!this.interrupt() && !this.grafoTerminado()) {
        this.cargarInterruptActivo();
      }
    }, 15_000);
  }

  private detenerPolling(): void {
    if (this.pollTimer !== undefined) {
      clearInterval(this.pollTimer);
      this.pollTimer = undefined;
    }
  }

  private recibirInterrupt(interrupt: InterruptHITL): void {
    if (this.interrupt()?.id === interrupt.id) return;
    this.interrupt.set(interrupt);
    this.detenerPolling();

    const payload = (interrupt.payload ?? {}) as Record<string, unknown>;
    const esPlan = (interrupt.tipo as string) === 'PLAN_REVISION';

    // Auto-switch de pestaña según tipo de interrupt
    this.tabDer.set(esPlan ? 'plan' : 'hus');

    if (esPlan) {
      // Extraer plan para el panel izquierdo
      const planRaw = payload['plan_desarrollo'] as Record<string, unknown> | undefined;
      const totalHus = Number(payload['total_hus_estimadas'] ?? 0);
      const pId = String(payload['plan_id'] ?? '');
      if (pId) this.planId.set(pId);
      if (totalHus) this.planTotalHus.set(totalHus);
      if (planRaw) {
        const objetivos = (planRaw['objetivos'] as string[] | undefined) ?? [];
        const compRaw = (planRaw['componentes'] as Record<string, unknown>[] | undefined) ?? [];
        this.planActual.set({
          objetivos,
          componentes: compRaw.map((c) => ({
            nombre: String(c['nombre'] ?? ''),
            worker: String(c['worker'] ?? ''),
            descripcion: String(c['descripcion'] ?? ''),
            hus_estimadas: Number(c['hus_estimadas'] ?? 0),
            areas_funcionales: (c['areas_funcionales'] as string[] | undefined) ?? [],
          })),
        });
      }
    }

    // Agregar al log de actividad (tipo interrupt — requiere accion del PO)
    const resumen = String(payload['resumen'] ?? payload['mensaje_al_po'] ?? '');
    this.mensajes.update((l) => [...l, {
      tipo: 'interrupt',
      texto: esPlan
        ? `Plan listo para revision: ${resumen.slice(0, 120)}`
        : `HUs listas para revision del PO`,
      timestamp: new Date(),
    }]);
  }

  // ── Acciones HITL ──────────────────────────────────────────────────────────

  aprobarPlan(): void {
    const interrupt = this.interrupt();
    if (!interrupt) return;
    this.respondiendo.set(true);
    this.hitlSvc.responderGrafo3(this.featureId, {
      interrupt_id: interrupt.id,
      tipo: 'APROBAR_PLAN',
      payload: {},
    }).subscribe({
      next: (resp) => {
        if ((resp as { status?: string }).status === 'DUPLICADO_IGNORADO') {
          this.toast.error('Error al aprobar plan', 'La respuesta fue ignorada (estado duplicado).');
          this.respondiendo.set(false);
          return;
        }
        this.mensajes.update((l) => [...l, { tipo: 'po', texto: 'Plan aprobado.', timestamp: new Date() }]);
        this.interrupt.set(null);
        this.modoRechazoPlan.set(false);
        this.rechazoPlanTexto.set('');
        this.respondiendo.set(false);
        this.iniciarPolling();
        this.toast.info('Plan aprobado', 'Los workers comenzaran a generar HUs.');
      },
      error: (e) => {
        this.toast.error('Error al aprobar plan', e?.error?.detail ?? e?.message);
        this.respondiendo.set(false);
      },
    });
  }

  rechazarPlan(): void {
    const interrupt = this.interrupt();
    const motivo = this.rechazoPlanTexto().trim();
    if (!interrupt || !motivo) return;
    this.respondiendo.set(true);
    this.hitlSvc.responderGrafo3(this.featureId, {
      interrupt_id: interrupt.id,
      tipo: 'RECHAZAR_PLAN',
      payload: { feedback: motivo },
    }).subscribe({
      next: (resp) => {
        if ((resp as { status?: string }).status === 'DUPLICADO_IGNORADO') {
          this.toast.error('Error al rechazar plan', 'La respuesta fue ignorada (estado duplicado).');
          this.respondiendo.set(false);
          return;
        }
        this.mensajes.update((l) => [...l, { tipo: 'po', texto: `Plan rechazado: ${motivo}`, timestamp: new Date() }]);
        this.interrupt.set(null);
        this.modoRechazoPlan.set(false);
        this.rechazoPlanTexto.set('');
        this.respondiendo.set(false);
        this.iniciarPolling();
        this.toast.info('Plan rechazado', 'El agente re-planificara.');
      },
      error: (e) => {
        this.toast.error('Error al rechazar plan', e?.error?.detail ?? e?.message);
        this.respondiendo.set(false);
      },
    });
  }

  aprobarHUs(): void {
    const interrupt = this.interrupt();
    if (!interrupt) return;
    this.respondiendo.set(true);
    this.hitlSvc.responderGrafo3(this.featureId, {
      interrupt_id: interrupt.id,
      tipo: 'APROBAR_HUS',
      payload: {},
    }).subscribe({
      next: () => {
        this.mensajes.update((l) => [...l, { tipo: 'po', texto: 'HUs aprobadas.', timestamp: new Date() }]);
        this.interrupt.set(null);
        this.modoIteracion.set(false);
        this.respondiendo.set(false);
        this.router.navigate(['/hu-aprobadas', this.featureId]);
      },
      error: (e) => {
        this.toast.error('Error al aprobar HUs', e?.error?.detail ?? e?.message);
        this.respondiendo.set(false);
      },
    });
  }

  solicitarIteracion(): void {
    const interrupt = this.interrupt();
    const instrucciones = this.iteracionTexto().trim();
    if (!interrupt || !instrucciones) return;
    this.respondiendo.set(true);
    this.hitlSvc.responderGrafo3(this.featureId, {
      interrupt_id: interrupt.id,
      tipo: 'SOLICITAR_ITERACION',
      payload: { instrucciones },
    }).subscribe({
      next: () => {
        this.mensajes.update((l) => [...l, { tipo: 'po', texto: `Iteracion solicitada: ${instrucciones}`, timestamp: new Date() }]);
        this.interrupt.set(null);
        this.modoIteracion.set(false);
        this.iteracionTexto.set('');
        // Limpiar listas inmediatamente — no esperar al evento WS HU_EN_ITERACION,
        // que puede llegar tarde o perderse en una reconexión.
        this.husLista.set([]);
        this.husDetalles.set([]);
        this.respondiendo.set(false);
        this.toast.info('Iteracion solicitada', 'Los workers refinaran las HUs.');
      },
      error: (e) => {
        this.toast.error('Error al solicitar iteracion', e?.error?.detail ?? e?.message);
        this.respondiendo.set(false);
      },
    });
  }

  // ── Helpers ────────────────────────────────────────────────────────────────

  volver(): void {
    const f = this.feature();
    this.router.navigate(['/'], { queryParams: { proyecto: f?.proyecto_id } });
  }

  volverAlEstadoActual(): void {
    const f = this.feature();
    if (!f) { this.router.navigate(['/']); return; }
    const estado = f.estado_flujo_feature;
    if (['GENERANDO_HU', 'HU_APROBADAS', 'LISTA_PARA_DESARROLLO'].includes(estado)) {
      // Same component — strip query params reactively
      this.router.navigate([], { relativeTo: this.route, queryParams: {} });
    } else {
      this.router.navigate(['/'], { queryParams: { proyecto: f.proyecto_id } });
    }
  }

  chipClase(subagente: string): string    { return chipClasePor(subagente); }
  chipFamilia(subagente: string): string  { return chipFamiliaPor(subagente); }
  nombreSubagente(raw: string): string    { return nombreSubagentePor(raw); }

  accentClase(subagente: string): string {
    const n = (subagente ?? '').toLowerCase();
    if (n.includes('backend'))                               return 'accent-backend';
    if (n.includes('frontend'))                              return 'accent-frontend';
    if (n.includes('datos'))                                 return 'accent-datos';
    if (n.includes('integracion') || n.includes('integraci')) return 'accent-integraciones';
    if (n.includes('devops'))                                return 'accent-devops';
    if (n.includes('seguridad'))                             return 'accent-seguridad';
    if (n.includes('critico'))                               return 'accent-critico';
    return 'accent-orch';
  }

  toggleGrupo(componente: string): void {
    this.gruposColapsados.update(set => {
      const next = new Set(set);
      next.has(componente) ? next.delete(componente) : next.add(componente);
      return next;
    });
  }

  // ── Selección de HUs para PRD ──────────────────────────────────────────────

  toggleHU(id: string): void {
    this.huSeleccionadas.update((s) => {
      const next = new Set(s);
      if (next.has(id)) next.delete(id); else next.add(id);
      return next;
    });
  }

  estaSeleccionada(id: string): boolean {
    return this.huSeleccionadas().has(id);
  }

  seleccionarTodas(seleccionar: boolean): void {
    if (seleccionar) {
      this.huSeleccionadas.set(new Set(this.husDetalles().map((hu) => hu.id)));
    } else {
      this.huSeleccionadas.set(new Set());
    }
  }

  get todasSeleccionadas(): boolean {
    const detalles = this.husDetalles();
    return detalles.length > 0 && this.huSeleccionadas().size === detalles.length;
  }

  generarPRD(): void {
    const huIds = Array.from(this.huSeleccionadas());
    if (!huIds.length) return;
    this.generandoPRD.set(true);
    this.hitlSvc.lanzarPRD({ feature_id: this.featureId, proyecto_id: this.feature()?.proyecto_id ?? '', hu_ids: huIds }).subscribe({
      next: (resp: LanzarPRDResponse) => {
        this.generandoPRD.set(false);
        this.router.navigate(['/generando-prd', resp.prd_id]);
      },
      error: (e) => {
        this.toast.error('Error al lanzar PRD', e?.error?.detail ?? e?.message);
        this.generandoPRD.set(false);
      },
    });
  }
}
