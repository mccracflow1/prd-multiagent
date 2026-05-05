import {
  Component, OnInit, OnDestroy, signal, computed, ViewChild, ElementRef, effect, inject,
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { Subscription } from 'rxjs';
import { HitlService } from '../../core/services/hitl.service';
import { WebSocketService, WS_RECONECTADO } from '../../core/services/websocket.service';
import { ToastService } from '../../core/services/toast.service';
import { ThemeService } from '../../core/services/theme.service';
import { FeatureService } from '../../core/services/feature.service';
import { environment } from '../../../environments/environment';
import { Feature, InterruptHITL, STEPS, StepInfo } from '../../core/models/domain';

// ── Interfaces ────────────────────────────────────────────────────────────────

interface MensajeChat {
  tipo: 'worker' | 'sistema' | 'interrupt' | 'critico' | 'ronda' | 'po';
  subagente?: string;
  texto?: string;
  workerCard?: WorkerCard;
  criticoCard?: CriticoCard;
  interruptCard?: InterruptCard;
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
  husValidas?: number;
  husPendientes?: number;
}

interface InterruptCard {
  tipo: 'PLAN_REVISION' | 'HU_REVISION';
  interruptId: string;
  resumen?: string;
  ronda?: number;
}

// ── Helpers ───────────────────────────────────────────────────────────────────

function chipClasePor(subagente: string): string {
  const n = subagente.toLowerCase();
  if (n.includes('backend'))                                       return 'chip-backend';
  if (n.includes('frontend'))                                      return 'chip-frontend';
  if (n.includes('datos'))                                         return 'chip-datos';
  if (n.includes('integracion') || n.includes('integraci'))        return 'chip-integraciones';
  if (n.includes('devops'))                                        return 'chip-devops';
  if (n.includes('seguridad'))                                     return 'chip-seguridad';
  if (n.includes('critico') || n.includes('critico'))              return 'chip-critico';
  return 'chip-orch';
}

// ── Componente ────────────────────────────────────────────────────────────────

@Component({
  selector: 'app-generando-hu',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterModule],
  templateUrl: './generando-hu.component.html',
  styleUrl: './generando-hu.component.css',
})
export class GenerandoHuComponent implements OnInit, OnDestroy {
  readonly themeSvc = inject(ThemeService);
  steps = STEPS;

  @ViewChild('chatEl') chatEl!: ElementRef<HTMLDivElement>;

  feature      = signal<Feature | null>(null);
  interrupt    = signal<InterruptHITL | null>(null);
  mensajes     = signal<MensajeChat[]>([]);
  cargando     = signal(true);
  respondiendo = signal(false);

  // Estado en tiempo real
  rondaActual    = signal<number>(0);
  grafoTerminado = signal(false);
  husAprobadas   = signal(false);

  // HITL
  rechazoPlanTexto = signal('');
  iteracionTexto   = signal('');
  modoRechazoPlan  = signal(false);
  modoIteracion    = signal(false);

  currentStepIndex = computed(() => {
    const estado = this.feature()?.estado_flujo_feature;
    return STEPS.find((s) => s.estado === estado)?.index ?? 7;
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

  private featureId = '';
  private wsSub?: Subscription;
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
        if (this.chatEl?.nativeElement) {
          this.chatEl.nativeElement.scrollTop = this.chatEl.nativeElement.scrollHeight;
        }
      }, 50);
    });
  }

  ngOnInit(): void {
    this.featureId = this.route.snapshot.paramMap.get('id') ?? '';
    this.cargarFeature();
  }

  ngOnDestroy(): void {
    this.wsSub?.unsubscribe();
    this.wsSvc.disconnect();
    this.detenerPolling();
  }

  // ── Carga inicial ──────────────────────────────────────────────────────────

  private cargarFeature(): void {
    this.featureSvc.obtener(this.featureId).subscribe({
      next: (f) => {
        this.feature.set(f);
        const estado = f.estado_flujo_feature;
        const estadosValidos = ['GENERANDO_HU', 'HU_APROBADAS', 'LISTA_PARA_DESARROLLO'];
        if (!estadosValidos.includes(estado)) {
          this.cargando.set(false);
          this.toast.info('Estado no coincide', `Feature en "${estado}". Redirigiendo.`);
          this.router.navigate(['/']);
          return;
        }
        this.cargando.set(false);

        if (estado === 'HU_APROBADAS' || estado === 'LISTA_PARA_DESARROLLO') {
          this.grafoTerminado.set(true);
          this.husAprobadas.set(true);
          this.mensajes.set([{
            tipo: 'sistema',
            texto: 'Historias de Usuario aprobadas. El equipo puede comenzar el desarrollo.',
            timestamp: new Date(),
          }]);
        } else {
          // GENERANDO_HU: conectar WS + cargar interrupt activo + polling defensivo
          this.conectarWS();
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
          texto: 'Plan de Historias de Usuario generado. Esperando revision del PO.',
          timestamp: new Date(),
        }]);
        break;
      }

      case 'PLAN_REVISION_INTERRUPT': {
        this.hitlSvc.getInterruptActivoGrafo3(this.featureId).subscribe({
          next: (i) => { if (i?.estado === 'ESPERANDO_RESPUESTA') this.recibirInterrupt(i); },
          error: () => {},
        });
        this.toast.info('Plan listo para revision', 'Por favor revisa el Plan de HUs antes de aprobar.');
        break;
      }

      case 'PLAN_APROBADO': {
        this.interrupt.set(null);
        this.iniciarPolling(); // grafo sigue corriendo — reanudar sondeo
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: 'Plan aprobado. Iniciando generacion paralela de Historias de Usuario...',
          timestamp: new Date(),
        }]);
        break;
      }

      case 'PLAN_RECHAZADO': {
        this.interrupt.set(null);
        this.iniciarPolling(); // grafo re-planifica — reanudar sondeo
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: `Plan rechazado. Re-planificando... "${String(payload['motivo'] ?? '').slice(0, 80)}"`,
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
          texto: `Ronda ${ronda} — Workers generando Historias de Usuario en paralelo`,
          timestamp: new Date(),
        }]);
        break;
      }

      case 'WORKER_COMPLETADO': {
        const sub = String(payload['subagente'] ?? 'Worker');
        const ronda = Number(payload['ronda'] ?? this.rondaActual());
        const analisis = String(payload['analisis'] ?? '');
        const husGeneradas = Number(payload['husGeneradas'] ?? payload['hus_generadas'] ?? 0);
        const card: WorkerCard = { subagente: sub, ronda, analisis, husGeneradas: husGeneradas || undefined };
        this.mensajes.update((l) => [...l, {
          tipo: 'worker', subagente: sub, workerCard: card, timestamp: new Date(),
        }]);
        break;
      }

      case 'HU_GENERADA': {
        const titulo = String(payload['titulo'] ?? 'HU');
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: `HU generada: "${titulo}"`,
          timestamp: new Date(),
        }]);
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
          husValidas: Number(payload['husValidas'] ?? 0) || undefined,
          husPendientes: Number(payload['husPendientes'] ?? 0) || undefined,
        };
        this.mensajes.update((l) => [...l, {
          tipo: 'critico', subagente: 'Sub Critico HU', criticoCard: card, timestamp: new Date(),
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
        this.toast.info('HUs listas para revision', 'Por favor revisa las Historias de Usuario.');
        break;
      }

      case 'HU_APROBADAS': {
        this.interrupt.set(null);
        this.grafoTerminado.set(true);
        this.husAprobadas.set(true);
        this.detenerPolling();
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: 'Historias de Usuario aprobadas por el PO. El equipo puede comenzar el desarrollo.',
          timestamp: new Date(),
        }]);
        this.featureSvc.obtener(this.featureId).subscribe((f) => this.feature.set(f));
        this.toast.success('HUs aprobadas', 'El sprint puede comenzar.');
        break;
      }

      case 'HU_EN_ITERACION': {
        this.interrupt.set(null);
        this.modoIteracion.set(false);
        this.iteracionTexto.set('');
        this.iniciarPolling(); // grafo itera — reanudar sondeo
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: 'Iteracion solicitada. Los workers refinaran las Historias de Usuario...',
          timestamp: new Date(),
        }]);
        break;
      }

      case 'GRAFO_COMPLETADO': {
        this.interrupt.set(null);
        this.grafoTerminado.set(true);
        this.husAprobadas.set(true);
        this.detenerPolling();
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: 'Grafo 3 completado. Historias de Usuario listas.',
          timestamp: new Date(),
        }]);
        this.featureSvc.obtener(this.featureId).subscribe((f) => this.feature.set(f));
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

  // ── Polling defensivo ──────────────────────────────────────────────────────
  // Corre cada 15 s mientras el grafo está activo y no hay interrupt visible.
  // Cubre el caso borde donde el WS pierde el evento PLAN_REVISION_INTERRUPT.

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
    this.detenerPolling(); // el PO ya tiene la card — no seguir sondeando

    const payload = (interrupt.payload ?? {}) as Record<string, unknown>;
    const esPlan = (interrupt.tipo as string) === 'PLAN_REVISION';
    const esHu   = (interrupt.tipo as string) === 'HU_REVISION';
    const resumen = String(payload['resumen'] ?? payload['mensaje_al_po'] ?? '');
    const ronda = Number(payload['ronda'] ?? 0);

    const card: InterruptCard = {
      tipo: esPlan ? 'PLAN_REVISION' : 'HU_REVISION',
      interruptId: interrupt.id,
      resumen: resumen || undefined,
      ronda: ronda || undefined,
    };

    this.mensajes.update((l) => [...l, {
      tipo: 'interrupt',
      subagente: esPlan ? 'Orquestador — Revision Plan HU' : `Orquestador — Revision HUs Ronda ${ronda}`,
      interruptCard: card,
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
      next: () => {
        this.mensajes.update((l) => [...l, { tipo: 'po', texto: 'Plan aprobado.', timestamp: new Date() }]);
        this.interrupt.set(null);
        this.modoRechazoPlan.set(false);
        this.rechazoPlanTexto.set('');
        this.respondiendo.set(false);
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
      payload: { motivo },
    }).subscribe({
      next: () => {
        this.mensajes.update((l) => [...l, { tipo: 'po', texto: `Plan rechazado: ${motivo}`, timestamp: new Date() }]);
        this.interrupt.set(null);
        this.modoRechazoPlan.set(false);
        this.rechazoPlanTexto.set('');
        this.respondiendo.set(false);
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
        this.grafoTerminado.set(true);
        this.husAprobadas.set(true);
        this.toast.success('HUs aprobadas', 'El sprint puede comenzar.');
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

  volver(): void { this.router.navigate(['/']); }

  irAStep(step: StepInfo): void {
    if (step.index >= this.currentStepIndex()) return;
    if (step.estado === 'BORRADOR') return;
    if (step.estado === 'DIAGNOSTICANDO') {
      this.router.navigate(['/diagnostico', this.featureId], { queryParams: { historial: 'true' } });
    } else if (['ELICITANDO', 'ELICITACION_COMPLETADA', 'GI_BORRADOR'].includes(step.estado)) {
      this.router.navigate(['/elicitando', this.featureId], { queryParams: { historial: 'true' } });
    } else if (['DEFINIENDO_REQ_TECNICOS', 'GI_FINAL_PENDIENTE', 'REQ_TECNICOS_APROBADOS'].includes(step.estado)) {
      this.router.navigate(['/definiendo', this.featureId], { queryParams: { historial: 'true' } });
    }
  }

  chipClase(subagente: string): string { return chipClasePor(subagente); }
}