import {
  Component, OnInit, OnDestroy, signal, computed, ViewChild, ElementRef, effect, inject,
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { DomSanitizer, SafeHtml } from '@angular/platform-browser';
import { Subscription } from 'rxjs';
import { marked } from 'marked';
import { HitlService } from '../../core/services/hitl.service';
import { WebSocketService, WS_RECONECTADO } from '../../core/services/websocket.service';
import { ToastService } from '../../core/services/toast.service';
import { ThemeService } from '../../core/services/theme.service';
import { FeatureService } from '../../core/services/feature.service';
import { environment } from '../../../environments/environment';
import {
  Feature,
  InterruptHITL,
  PRDInterruptPayload,
  PRDConflicto,
  TipoRespuestaHITLGrafo4,
} from '../../core/models/domain';
import { LoadingScreenComponent } from '../../shared/loading-screen/loading-screen.component';
import { FeatureShellComponent } from '../../shared/feature-shell/feature-shell.component';
import { AutoResizeDirective } from '../../shared/directives/auto-resize.directive';

// ── Interfaces locales ────────────────────────────────────────────────────────

interface MensajeChat {
  tipo: 'worker' | 'sistema' | 'interrupt' | 'critico' | 'ronda' | 'lt';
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
}

interface CriticoCard {
  ronda: number;
  analisis: string;
  implementable: boolean;
}

// ── Helpers ───────────────────────────────────────────────────────────────────

/** Strip leading/trailing ``` markdown ``` fences that the API wraps around contenido_markdown. */
function stripMarkdownFences(raw: string): string {
  // Matches ```markdown\n...``` or ```\n...``` at start/end (with optional whitespace)
  return raw.replace(/^```(?:markdown)?\s*\n?/i, '').replace(/\n?```\s*$/i, '').trim();
}

function nombreSubagentePor(raw: string): string {
  const n = raw.toLowerCase();
  if (n.includes('critico') || n.includes('crítico'))           return 'Revisor Crítico';
  if (n.includes('objetivo') || n.includes('vision'))           return 'Visionario de Producto';
  if (n.includes('funcional') || n.includes('requisito'))       return 'Analista Funcional';
  if (n.includes('ux') || n.includes('experiencia'))            return 'Diseñador UX';
  if (n.includes('datos') || n.includes('dato') || n.includes('modelo')) return 'Especialista de Datos';
  if (n.includes('integraci'))                                  return 'Integrador de Sistemas';
  if (n.includes('devops') || n.includes('infraestructura'))    return 'Ingeniero DevOps';
  if (n.includes('seguridad') || n.includes('privacidad'))      return 'Especialista en Seguridad';
  if (n.includes('backend'))                                    return 'Ingeniero Backend';
  if (n.includes('frontend'))                                   return 'Desarrollador Frontend';
  if (n.includes('performance'))                                return 'Analista de Rendimiento';
  if (n.includes('riesgo'))                                     return 'Analista de Riesgos';
  if (n.includes('deuda'))                                      return 'Auditor de Deuda Técnica';
  if (n.includes('arquitecto'))                                 return 'Arquitecto de Sistemas';
  if (n.includes('orch'))                                       return 'Coordinador IA';
  if (n.includes('po'))                                         return 'Product Owner';
  if (n.includes('lt'))                                         return 'Lead Técnico';
  return 'Agente IA';
}

function chipClasePor(seccion: string): string {
  const n = seccion.toLowerCase();
  if (n.includes('critico') || n.includes('crítico'))                       return 'chip-critico';
  if (n.includes('backend') || n.includes('funcional') || n.includes('requisito')) return 'chip-backend';
  if (n.includes('frontend') || n.includes('ux') || n.includes('experiencia'))     return 'chip-frontend';
  if (n.includes('dato') || n.includes('modelo'))                           return 'chip-datos';
  if (n.includes('seguridad') || n.includes('privacidad'))                  return 'chip-seguridad';
  if (n.includes('qa') || n.includes('calidad') || n.includes('prueba'))    return 'chip-qa';
  if (n.includes('arquitect'))                                              return 'chip-arquitecto';
  if (n.includes('alcance') || n.includes('negocio') || n.includes('tecnico')) return 'chip-alcance';
  if (n.includes('integraci'))                                              return 'chip-integraciones';
  if (n.includes('devops') || n.includes('infraestructura'))                return 'chip-devops';
  if (n.includes('objetivo') || n.includes('vision'))                       return 'chip-orch';
  return 'chip-orch';
}

function chipFamiliaPor(subagente: string): string {
  const n = subagente.toLowerCase();
  if (n.includes('critico') || n.includes('crítico') || n.includes('riesgo') || n.includes('deuda')) return 'chip-familia-control';
  if (n.includes('datos') || n.includes('dato') || n.includes('data') || n.includes('modelo')) return 'chip-familia-datos';
  if (n.includes('backend') || n.includes('frontend') || n.includes('arquitecto') || n.includes('integraci') || n.includes('devops') || n.includes('infraestructura') || n.includes('seguridad') || n.includes('privacidad') || n.includes('performance') || n.includes('tecnico') || n.includes('técnico')) return 'chip-familia-tecnica';
  if (n.includes('funcional') || n.includes('ux') || n.includes('experiencia') || n.includes('objetivo') || n.includes('vision') || n.includes('requisito')) return 'chip-familia-negocio';
  return 'chip-familia-orch';
}

// ── Componente ────────────────────────────────────────────────────────────────

@Component({
  selector: 'app-generando-prd',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterModule, FeatureShellComponent, LoadingScreenComponent, AutoResizeDirective],
  templateUrl: './generando-prd.component.html',
  styleUrl: './generando-prd.component.css',
})
export class GenerandoPrdComponent implements OnInit, OnDestroy {
  readonly themeSvc = inject(ThemeService);
  private readonly sanitizer = inject(DomSanitizer);

  @ViewChild('logEl') logEl!: ElementRef<HTMLDivElement>;
  @ViewChild('panelLogEl') panelLogEl!: ElementRef<HTMLDivElement>;

  // Core state
  prdId        = '';
  featureId    = signal('');
  feature      = signal<Feature | null>(null);
  mensajes     = signal<MensajeChat[]>([]);
  cargando     = signal(true);
  respondiendo = signal(false);

  // PRD progress
  rondaActual      = signal(0);
  grafoTerminado   = signal(false);
  prdAprobado      = signal(false);
  grafoError       = signal(false);
  grafoErrorMsg    = signal('');
  documentoFinal   = signal('');
  conflictos       = signal<PRDConflicto[]>([]);
  seccionesActivas = signal<string[]>([]);

  // HITL state
  interrupt        = signal<InterruptHITL | null>(null);
  modoRevisionText = signal('');
  modoRevision     = signal(false);
  modoReconstruir  = signal(false);

  // Panel resize — null = flex:1 (50/50), number = ancho fijo tras drag
  panelLogWidth = signal<number | null>(null);

  onResizeStart(e: MouseEvent): void {
    e.preventDefault();
    const startX = e.clientX;
    // Leer el ancho real actual del panel (ya sea flex o fijo)
    const startW = this.panelLogEl?.nativeElement.offsetWidth ?? 0;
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

  // View
  tabDer = signal<'actividad' | 'prd'>('actividad');

  // Computed
  tieneInterruptActivo = computed(() =>
    !!this.interrupt() && this.interrupt()?.estado === 'ESPERANDO_RESPUESTA'
  );
  conflictosSinResolver = computed(() =>
    this.conflictos().filter((c) => !c.resuelto)
  );

  /** Rendered HTML from documentoFinal — strips markdown fences and converts to HTML. */
  prdHtml = computed<SafeHtml>(() => {
    const raw = this.documentoFinal();
    if (!raw) return '';
    const stripped = stripMarkdownFences(raw);
    const html = marked.parse(stripped) as string;
    return this.sanitizer.bypassSecurityTrustHtml(html);
  });

  private wsSub?: Subscription;
  private pollTimer?: ReturnType<typeof setInterval>;

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private hitlSvc: HitlService,
    private wsSvc: WebSocketService,
    private toast: ToastService,
    private featureSvc: FeatureService,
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
    this.prdId = this.route.snapshot.paramMap.get('id') ?? '';
    this.cargando.set(false);

    // Usar la feature pasada por router state para que el stepper
    // muestre el estado correcto desde el primer render (sin esperar HTTP)
    const navFeature = history.state?.feature as Feature | undefined;
    if (navFeature) {
      this.feature.set(navFeature);
      this.featureId.set(navFeature.id);
    }

    this.cargarFeatureId();
    this.conectarWS();
    this.cargarHistorial();
    this.cargarInterruptActivo();
    this.iniciarPolling();
  }

  ngOnDestroy(): void {
    this.wsSub?.unsubscribe();
    this.wsSvc.disconnect();
    this.detenerPolling();
  }

  // ── WebSocket ──────────────────────────────────────────────────────────────

  /** Loads feature_id from the API on init so it's available even after a page reload. */
  private cargarFeatureId(): void {
    if (this.featureId()) return; // already set (e.g. from WS GRAFO_INICIADO)
    this.hitlSvc.getPRD(this.prdId).subscribe({
      next: (prd) => {
        if (prd.feature_id) {
          this.featureId.set(prd.feature_id);
          this.featureSvc.obtener(prd.feature_id).subscribe({
            next: (f) => this.feature.set(f),
            error: () => {}, // non-fatal
          });
        }
        // Populate the document whenever content exists (covers REVISION_PENDIENTE too)
        if (prd.contenido_markdown && !this.documentoFinal()) {
          this.documentoFinal.set(prd.contenido_markdown);
          this.tabDer.set('prd');
        }
        if (prd.estado === 'APROBADO') {
          this.grafoTerminado.set(true);
          this.prdAprobado.set(true);
          this.detenerPolling();
        }
      },
      error: () => {}, // non-fatal — WS events will still populate featureId
    });
  }

  private conectarWS(): void {
    this.wsSub?.unsubscribe();
    this.wsSub = this.wsSvc.connect(this.prdId, environment.grafo4Url, '/ws/prds/').subscribe({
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

      case 'GRAFO_INICIADO': {
        const fid = String(payload['feature_id'] ?? '');
        if (fid) this.featureId.set(fid);
        this.agregarSistema('Grafo 4 iniciado. Generando secciones del PRD...');
        break;
      }

      case 'RONDA_INICIADA': {
        const ronda = Number(payload['ronda'] ?? 0);
        this.rondaActual.set(ronda);
        this.mensajes.update((l) => [...l, {
          tipo: 'ronda',
          rondaNum: ronda,
          texto: `Ronda ${ronda} — Workers generando secciones del PRD en paralelo`,
          timestamp: new Date(),
        }]);
        break;
      }

      case 'WORKER_COMPLETADO': {
        const sub = String(payload['worker'] ?? payload['seccion'] ?? payload['subagente'] ?? 'Worker');
        const ronda = Number(payload['ronda'] ?? this.rondaActual());
        const analisis = String(payload['resumen'] ?? payload['analisis'] ?? '');
        // Solo pintar en el chat si hay contenido visible
        if (analisis.trim()) {
          const card: WorkerCard = { subagente: sub, ronda, analisis };
          this.mensajes.update((l) => [...l, {
            tipo: 'worker', subagente: sub, workerCard: card, timestamp: new Date(),
          }]);
        }
        // Track active sections independientemente del contenido
        this.seccionesActivas.update((s) => s.includes(sub) ? s : [...s, sub]);
        break;
      }

      case 'SUB_CRITICO_EVALUACION': {
        const ronda = Number(payload['ronda'] ?? this.rondaActual());
        const card: CriticoCard = {
          ronda,
          analisis: String(payload['analisis'] ?? payload['razon'] ?? ''),
          implementable: Boolean(payload['implementable']),
        };
        // No actualizar conflictos desde este evento — el backend envía solo IDs (strings),
        // no objetos PRDConflicto completos. Los datos reales llegan vía recibirInterrupt().
        this.mensajes.update((l) => [...l, {
          tipo: 'critico', subagente: 'Sub Critico', criticoCard: card, timestamp: new Date(),
        }]);
        break;
      }

      case 'PRD_ENSAMBLADO': {
        const doc = String(payload['documento'] ?? '');
        if (doc) {
          this.documentoFinal.set(doc);
          this.tabDer.set('prd');
        }
        this.agregarSistema('PRD ensamblado. Esperando revision del LT.');
        break;
      }

      case 'PRD_REVISION_INTERRUPT': {
        // WS payload contains prd_markdown — set it immediately
        const docWs = String(payload['prd_markdown'] ?? '');
        if (docWs) this.documentoFinal.set(docWs);
        this.hitlSvc.getInterruptActivoGrafo4(this.prdId).subscribe({
          next: (i) => { if (i?.estado === 'ESPERANDO_RESPUESTA') this.recibirInterrupt(i); },
          error: () => {},
        });
        this.tabDer.set('prd');
        this.toast.info('PRD listo para revision', 'El Lead Técnico debe revisar el PRD.');
        break;
      }

      case 'PRD_APROBADO': {
        this.interrupt.set(null);
        this.grafoTerminado.set(true);
        this.prdAprobado.set(true);
        this.detenerPolling();
        const doc = String(payload['documento'] ?? this.documentoFinal());
        if (doc) this.documentoFinal.set(doc);
        this.agregarSistema('PRD aprobado por el Lead Técnico.');
        this.toast.success('PRD aprobado', 'El documento está listo.');
        break;
      }

      case 'PRD_EN_REVISION_PUNTUAL': {
        this.interrupt.set(null);
        this.modoRevision.set(false);
        this.modoRevisionText.set('');
        this.agregarSistema('Revisión puntual solicitada. Workers refinando secciones afectadas...');
        this.iniciarPolling();
        break;
      }

      case 'PRD_RECONSTRUYENDO': {
        this.interrupt.set(null);
        this.modoReconstruir.set(false);
        this.documentoFinal.set('');
        this.agregarSistema('Reconstrucción solicitada. Generando PRD desde cero con instrucciones del LT...');
        this.iniciarPolling();
        break;
      }

      case 'GRAFO_COMPLETADO': {
        this.interrupt.set(null);
        this.grafoTerminado.set(true);
        this.prdAprobado.set(true);
        this.detenerPolling();
        this.agregarSistema('Grafo 4 completado. PRD finalizado.');
        this.toast.success('PRD aprobado', 'El PRD fue generado. Puedes generar más PRDs o pasar a desarrollo.');
        // Volver al loop de HUs — la transición a LISTA_PARA_DESARROLLO ocurre
        // desde /hu-aprobadas cuando TODAS las HUs estén cubiertas.
        setTimeout(() => {
          const fid = this.featureId();
          if (fid) this.router.navigate(['/hu-aprobadas', fid]);
        }, 1500);
        break;
      }

      case 'GRAFO_ERROR': {
        const error = String(payload['error'] ?? payload['mensaje'] ?? 'sin detalle');
        this.grafoError.set(true);
        this.grafoErrorMsg.set(error);
        this.detenerPolling();
        this.agregarSistema(`Error en el Grafo 4: ${error}`);
        this.toast.error('Error en el Grafo 4', error);
        break;
      }

      case 'RESPUESTA_DUPLICADA_IGNORADA': {
        this.toast.info('Respuesta duplicada', 'Esta respuesta ya fue procesada.');
        break;
      }
    }
  }

  private cargarInterruptActivo(): void {
    this.hitlSvc.getInterruptActivoGrafo4(this.prdId).subscribe({
      next: (interrupt) => {
        if (interrupt?.estado === 'ESPERANDO_RESPUESTA') this.recibirInterrupt(interrupt);
      },
      error: () => {},
    });
  }

  private cargarHistorial(): void {
    this.hitlSvc.getSesionHistorialGrafo4(this.prdId).subscribe({
      next: ({ interrupts }) => {
        if (!interrupts?.length) return;

        for (const interrupt of interrupts) {
          if (interrupt.estado !== 'RESPONDIDO') continue;

          const respuesta = interrupt.respuesta ?? {};
          const tipo = respuesta['tipo'] as string ?? '';

          if (interrupt.tipo === 'PRD_REVISION') {
            this.mensajes.update((l) => [...l, {
              tipo: 'interrupt',
              subagente: 'LT',
              texto: tipo === 'APROBADO'
                ? 'PRD aprobado.'
                : tipo === 'REVISION_PUNTUAL'
                  ? 'Revisión puntual solicitada.'
                  : tipo === 'RECONSTRUIR'
                    ? 'PRD reconstruido.'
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

    const payload = (interrupt.payload ?? {}) as PRDInterruptPayload & Record<string, unknown>;
    // Interrupt payload key is 'prd_markdown' (set by persistir_prd.py)
    const doc = String(payload['prd_markdown'] ?? '');
    if (doc) this.documentoFinal.set(doc);

    const conflictosRaw = payload.conflictos_sin_resolver ?? [];
    if (conflictosRaw.length) this.conflictos.set(conflictosRaw);

    this.tabDer.set('prd');
    this.agregarSistema('PRD listo para revisión del Lead Técnico.');
  }

  // ── Acciones HITL ──────────────────────────────────────────────────────────

  private enviarRespuestaHITL(
    tipo: TipoRespuestaHITLGrafo4,
    extraPayload: Record<string, unknown> = {},
  ): void {
    const interrupt = this.interrupt();
    if (!interrupt) return;
    this.respondiendo.set(true);
    this.hitlSvc.responderGrafo4(this.prdId, {
      interrupt_id: interrupt.id,
      tipo,
      payload: extraPayload,
    }).subscribe({
      next: (resp) => {
        if (resp.status === 'DUPLICADO_IGNORADO') {
          this.toast.error('Respuesta duplicada', 'El interrupt ya fue procesado.');
          this.respondiendo.set(false);
          return;
        }
        const textoLog = tipo === 'APROBADO' ? 'PRD aprobado.'
          : tipo === 'REVISION_PUNTUAL' ? `Revisión puntual solicitada: ${extraPayload['notas_lt'] ?? ''}`
          : `Reconstrucción solicitada: ${extraPayload['notas_lt'] ?? ''}`;
        this.mensajes.update((l) => [...l, { tipo: 'lt', texto: textoLog, timestamp: new Date() }]);
        this.interrupt.set(null);
        this.modoRevision.set(false);
        this.modoReconstruir.set(false);
        this.modoRevisionText.set('');
        this.respondiendo.set(false);
        if (tipo !== 'APROBADO') this.iniciarPolling();
      },
      error: (e) => {
        this.toast.error(`Error al enviar ${tipo}`, e?.error?.detail ?? e?.message);
        this.respondiendo.set(false);
      },
    });
  }

  aprobarPRD(): void {
    this.enviarRespuestaHITL('APROBADO');
  }

  solicitarRevisionPuntual(): void {
    const notas = this.modoRevisionText().trim();
    if (!notas) return;
    this.enviarRespuestaHITL('REVISION_PUNTUAL', { notas_lt: notas });
  }

  solicitarReconstruir(): void {
    const notas = this.modoRevisionText().trim();
    if (!notas) return;
    this.enviarRespuestaHITL('RECONSTRUIR', { notas_lt: notas });
  }

  // ── Helpers ────────────────────────────────────────────────────────────────

  private agregarSistema(texto: string): void {
    this.mensajes.update((l) => [...l, { tipo: 'sistema', texto, timestamp: new Date() }]);
  }

  volver(): void {
    // Sin proyecto_id disponible en este componente — navegar al dashboard genérico
    this.router.navigate(['/']);
  }

  volverAHuAprobadas(): void {
    const fid = this.featureId();
    if (fid) {
      this.router.navigate(['/hu-aprobadas', fid]);
      return;
    }
    // featureId aún no cargado — lo obtenemos de la API antes de navegar
    this.hitlSvc.getPRD(this.prdId).subscribe({
      next: (prd) => {
        if (prd.feature_id) {
          this.featureId.set(prd.feature_id);
          this.router.navigate(['/hu-aprobadas', prd.feature_id]);
        } else {
          this.router.navigate(['/']);
        }
      },
      error: () => this.router.navigate(['/'])
    });
  }

  reintentar(): void {
    this.grafoError.set(false);
    this.grafoErrorMsg.set('');
    this.agregarSistema('Retomando generación desde el último checkpoint...');
    this.hitlSvc.continuarGrafo4(this.prdId).subscribe({
      next: () => {
        this.iniciarPolling();
        this.toast.info('Retomando', 'El grafo está retomando desde el último checkpoint.');
      },
      error: (e) => {
        this.grafoError.set(true);
        this.grafoErrorMsg.set(e?.error?.detail ?? e?.message ?? 'No se pudo retomar el grafo.');
        this.toast.error('Error al reintentar', e?.error?.detail ?? e?.message);
      },
    });
  }

  generarNuevoPRD(): void {
    const fid = this.featureId();
    if (fid) {
      this.router.navigate(['/hu-aprobadas', fid]);
    } else {
      this.router.navigate(['/']);
    }
  }

  chipClase(seccion: string): string      { return chipClasePor(seccion); }
  chipFamilia(subagente: string): string  { return chipFamiliaPor(subagente); }
  nombreSubagente(raw: string): string    { return nombreSubagentePor(raw); }
  accentClase(subagente: string): string  { return chipClasePor(subagente).replace('chip-', 'accent-'); }
}
