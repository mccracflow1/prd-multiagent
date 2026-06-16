import {
  Component, OnInit, OnDestroy, signal, computed, ViewChild, ElementRef, effect, inject,
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { Subscription, of } from 'rxjs';
import { switchMap } from 'rxjs/operators';
import { AutoResizeDirective } from '../../shared/directives/auto-resize.directive';
import { FeatureService, DSRChecklist } from '../../core/services/feature.service';
import { HitlService } from '../../core/services/hitl.service';
import { AuthService } from '../../core/services/auth.service';
import { WebSocketService, WS_RECONECTADO } from '../../core/services/websocket.service';
import { ToastService } from '../../core/services/toast.service';
import { environment } from '../../../environments/environment';
import { Feature, InterruptHITL, STEPS } from '../../core/models/domain';
import { FeatureShellComponent } from '../../shared/feature-shell/feature-shell.component';
import { LoadingScreenComponent } from '../../shared/loading-screen/loading-screen.component';

// ── Interfaces ────────────────────────────────────────────────────────────────

interface MensajeChat {
  tipo: 'worker' | 'lt' | 'sistema' | 'interrupt' | 'critico' | 'ronda';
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
  adrs?: Array<{ titulo: string; tipo: string }>;
  nfrs?: Array<{ metrica: string; valor: string | number; unidad: string; tipo?: string }>;
  itemsNuevos?: string[];
  itemsCerrados?: string[];
  adrsEscritos?: number;
  preguntasLT?: string[];
}

interface CriticoCard {
  ronda: number;
  analisis: string;
  itemsAbiertos: string[];
  itemsCerrados: string[];
  completitudTotal: boolean;
  preguntasLT?: number;
}

interface InterruptCard {
  tipo: 'TANDA_PREGUNTAS' | 'GI_REVISION';
  interruptId: string;
  preguntasLT?: Array<{ id?: string; texto: string; itemAbierto?: string }>;
  ronda?: number;
  itemsAbiertos?: string[];
  resumenGI?: string;
}

// ── Helpers ───────────────────────────────────────────────────────────────────

function toArr(val: unknown): string[] {
  if (Array.isArray(val)) return val.map((v) =>
    v && typeof v === 'object' ? String((v as Record<string, unknown>)['texto'] ?? JSON.stringify(v)) : String(v)
  );
  if (typeof val === 'string' && val.trim()) return [val];
  return [];
}

function toPreguntas(val: unknown): Array<{ id?: string; texto: string; itemAbierto?: string }> {
  if (!Array.isArray(val)) return [];
  return val.map((v) => {
    if (typeof v === 'string') return { texto: v };
    if (v && typeof v === 'object') {
      const o = v as Record<string, unknown>;
      return { id: o['id'] as string | undefined, texto: String(o['texto'] ?? o['pregunta'] ?? JSON.stringify(o)), itemAbierto: o['itemAbierto'] as string | undefined };
    }
    return { texto: String(v) };
  });
}

function nombreSubagentePor(raw: string): string {
  const n = raw.toLowerCase();
  if (n.includes('critico') || n.includes('crítico'))           return 'Revisor Crítico';
  if (n.includes('arquitecto'))                                 return 'Arquitecto de Sistemas';
  if (n.includes('funcional'))                                  return 'Analista Funcional';
  if (n.includes('datos') || n.includes('data'))                return 'Especialista de Datos';
  if (n.includes('integraci'))                                  return 'Integrador de Sistemas';
  if (n.includes('performance'))                                return 'Analista de Rendimiento';
  if (n.includes('devops') || n.includes('infraestructura'))    return 'Ingeniero DevOps';
  if (n.includes('riesgo'))                                     return 'Analista de Riesgos';
  if (n.includes('deuda'))                                      return 'Auditor de Deuda Técnica';
  if (n.includes('backend'))                                    return 'Ingeniero Backend';
  if (n.includes('frontend'))                                   return 'Desarrollador Frontend';
  if (n.includes('seguridad') || n.includes('privacidad'))      return 'Especialista en Seguridad';
  if (n.includes('ux') || n.includes('experiencia'))            return 'Diseñador UX';
  if (n.includes('tecnico') || n.includes('técnico'))           return 'Arquitecto Técnico';
  if (n.includes('impacto'))                                    return 'Evaluador de Impacto';
  if (n.includes('legal'))                                      return 'Asesor Legal';
  if (n.includes('contexto'))                                   return 'Analista de Contexto';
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
  if (n.includes('arquitecto'))                                 return 'chip-arquitecto';
  if (n.includes('funcional'))                                  return 'chip-funcional';
  if (n.includes('datos'))                                      return 'chip-datos';
  if (n.includes('integracion') || n.includes('integración'))   return 'chip-integraciones';
  if (n.includes('performance'))                                return 'chip-performance';
  if (n.includes('devops'))                                     return 'chip-devops';
  if (n.includes('riesgo'))                                     return 'chip-riesgos';
  if (n.includes('deuda'))                                      return 'chip-deuda';
  return 'chip-orch';
}

function chipFamiliaPor(subagente: string): string {
  const n = subagente.toLowerCase();
  if (n.includes('critico') || n.includes('crítico') || n.includes('riesgo') || n.includes('deuda')) return 'chip-familia-control';
  if (n.includes('datos') || n.includes('data'))                return 'chip-familia-datos';
  if (n.includes('arquitecto') || n.includes('tecnico') || n.includes('técnico') || n.includes('integraci') || n.includes('devops') || n.includes('infraestructura') || n.includes('performance') || n.includes('backend') || n.includes('frontend') || n.includes('seguridad') || n.includes('privacidad')) return 'chip-familia-tecnica';
  if (n.includes('funcional') || n.includes('ux') || n.includes('experiencia') || n.includes('impacto') || n.includes('legal') || n.includes('contexto') || n.includes('objetivo') || n.includes('vision') || n.includes('requisito')) return 'chip-familia-negocio';
  return 'chip-familia-orch';
}

// ── Componente ────────────────────────────────────────────────────────────────

@Component({
  selector: 'app-definiendo',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterModule, FeatureShellComponent, LoadingScreenComponent, AutoResizeDirective],
  templateUrl: './definiendo.component.html',
  styleUrl: './definiendo.component.css',
})
export class DefiniendoComponent implements OnInit, OnDestroy {

  @ViewChild('chatEl') chatEl!: ElementRef<HTMLDivElement>;

  private readonly authSvc = inject(AuthService);
  readonly nombreUsuario = computed(() => {
    const s = this.authSvc.session();
    return s ? `${s.firstName} ${s.lastName}` : 'Usuario';
  });

  feature      = signal<Feature | null>(null);
  interrupt    = signal<InterruptHITL | null>(null);
  giFinal      = signal<Record<string, unknown> | null>(null);
  giBorrador   = signal<Record<string, unknown> | null>(null);
  seDiag       = signal<Record<string, unknown> | null>(null);

  mensajes     = signal<MensajeChat[]>([]);
  cargando     = signal(true);
  respondiendo = signal(false);
  iniciando    = signal(false);

  // Estado del grafo en tiempo real (no va al chat)
  nodoActual   = signal<string>('');
  rondaActual  = signal<number>(0);
  workersActivos = signal<string[]>([]);

  // Historial mode — read-only, cargado desde ?historial=true
  modoHistorial = signal(false);

  // Filtro de workers en el chat
  filtroWorker = signal<string>('todos');

  readonly workerFiltros: Array<{ key: string; label: string }> = [
    { key: 'todos',       label: 'Todos' },
    { key: 'arquitecto',  label: 'Arquitecto' },
    { key: 'funcional',   label: 'Funcional' },
    { key: 'datos',       label: 'Datos' },
    { key: 'integraci',   label: 'Integraciones' },
    { key: 'performance', label: 'Performance' },
    { key: 'devops',      label: 'DevOps' },
    { key: 'riesgo',      label: 'Riesgos' },
    { key: 'deuda',       label: 'Deuda' },
    { key: 'critico',     label: 'Crítico' },
  ];

  mensajesFiltrados = computed((): MensajeChat[] => {
    const filtro = this.filtroWorker();
    const msgs = this.mensajes();
    if (filtro === 'todos') return msgs;
    if (filtro === 'critico') {
      return msgs.filter(m =>
        m.tipo === 'critico' ||
        m.tipo === 'sistema' ||
        m.tipo === 'ronda' ||
        m.tipo === 'interrupt' ||
        m.tipo === 'lt'
      );
    }
    return msgs.filter(m => {
      if (m.tipo !== 'worker') return true;
      const sub = (m.subagente ?? '').toLowerCase();
      return sub.includes(filtro);
    });
  });

  // HITL
  respuestaTexto     = signal('');
  modoAjuste         = signal(false);
  ajusteTexto        = signal('');

  // Panel derecho — presentación
  panelAbierto = signal(true);
  panelWidth   = signal(380);

  onResizeStart(event: MouseEvent): void {
    event.preventDefault();
    const startX     = event.clientX;
    const startWidth = this.panelWidth();
    const onMove = (e: MouseEvent) => {
      const delta = startX - e.clientX;
      const next  = Math.min(640, Math.max(260, startWidth + delta));
      this.panelWidth.set(next);
    };
    const onUp = () => {
      window.removeEventListener('mousemove', onMove);
      window.removeEventListener('mouseup',   onUp);
    };
    window.addEventListener('mousemove', onMove);
    window.addEventListener('mouseup',   onUp);
  }

  // Panel derecho — tabs
  tabActivo = signal<'gi-borrador' | 'gi-final'>('gi-borrador');
  giFinalTab = signal<'resumen' | 'nfrs' | 'adrs' | 'componentes' | 'riesgos' | 'devops' | 'deuda'>('resumen');

  // Sub-tabs del panel GI Borrador
  giTab = signal<'resumen' | 'casos' | 'reglas' | 'datos' | 'calidad' | 'ux' | 'dependencias' | 'transicion'>('resumen');

  // Sub-tabs del panel GI Final (alias usado en el template)
  giFinalTabActivo = signal<'resumen' | 'nfrs' | 'adrs' | 'componentes' | 'integraciones' | 'riesgos' | 'devops' | 'migraciones' | 'cambiosEsquema' | 'deuda'>('resumen');

  /** IDs de cards actualmente expandidas (tab-key + index, ej. "cu-0", "rb-3") */
  expandedCards = signal<Set<string>>(new Set());

  toggleCard(key: string): void {
    this.expandedCards.update(s => {
      const next = new Set(s);
      next.has(key) ? next.delete(key) : next.add(key);
      return next;
    });
  }

  isExpanded(key: string): boolean {
    return this.expandedCards().has(key);
  }

  getVisibleLinesCount(panelWidth: number): number {
    return Math.floor(panelWidth / 20);
  }

  shouldShowExpandButton(key: string, content: string | undefined | null): boolean {
    if (!this.panelAbierto() || !content) return false;
    const lines = this.countContentLines(content, this.panelWidth());
    return lines > 3 && !this.isExpanded(key);
  }

  countContentLines(text: string, panelWidth: number = 380): number {
    if (!text) return 0;
    // Ancho disponible menos padding lateral (~24px), ~6.6px por caracter a font-size 12px
    const charsPerLine = Math.floor((panelWidth - 24) / 6.6);
    const naturalLines = text.split('\n');
    return naturalLines.reduce((total, line) => {
      return total + Math.max(1, Math.ceil((line.length || 1) / charsPerLine));
    }, 0);
  }

  shouldCollapseCard(key: string, content: string | undefined | null): boolean {
    if (!this.panelAbierto()) return false;
    if (!content) return false;
    return this.countContentLines(content, this.panelWidth()) > 3 && !this.isExpanded(key);
  }

  // Contenido del GI Borrador aplanado y listo para el template.
  // getGiBorrador() ya fusiona GI_BORRADOR + CONTEXTO_SESION — el resultado
  // viene directamente con los campos en el nivel raíz (casosDeUso, reglasNegocio…).
  giContenido = computed((): Record<string, any> | null => {
    const gi = this.giBorrador();
    if (!gi) return null;
    // Si el servicio wrapeó en { contenido: {...} } lo desempaquetamos,
    // de lo contrario usamos el objeto directamente.
    const inner = gi['contenido'] as Record<string, any> | undefined;
    const base = (inner && Object.keys(inner).length > 0) ? inner : gi as Record<string, any>;
    return Object.keys(base).length > 0 ? base : null;
  });

  // Estado de sesión
  grafoTerminado = signal(false);
  totalRondas    = signal(0);

  giFinalTabs = computed((): {
    resumen: string | null;
    nfrs: any[];
    adrs: any[];
    componentes: any[];
    integraciones: any[];
    devops: any | null;
    riesgos: any[];
    migraciones: any[];
    cambiosEsquema: any[];
    deuda: any | null;
  } => {
    const gi = this.giFinal();
    if (!gi) return { resumen: null, nfrs: [], adrs: [], componentes: [], integraciones: [], devops: null, riesgos: [], migraciones: [], cambiosEsquema: [], deuda: null };
    const src = (gi['contenido'] as Record<string, any> | null) ?? gi;
    return {
      resumen:      (src['descripcionFuncional'] as string | null) ?? null,
      nfrs:         Array.isArray(src['nfrs'])                ? src['nfrs']                : [],
      adrs:         Array.isArray(src['adrs'])                ? src['adrs']                : [],
      componentes:  Array.isArray(src['componentesTecnicos']) ? src['componentesTecnicos'] : [],
      integraciones:Array.isArray(src['integraciones'])       ? src['integraciones']       : [],
      devops:       src['devops'] ?? null,
      riesgos:      Array.isArray(src['riesgos'])             ? src['riesgos']             : [],
      migraciones:  Array.isArray(src['migraciones'])         ? src['migraciones']         : [],
      cambiosEsquema: Array.isArray(src['cambiosEsquema'])    ? src['cambiosEsquema']      : [],
      deuda:        src['deudaTecnica'] ?? null,
    };
  });

  /** Mapa ID → descripción corta para cruzar dependenciasEntreRequisitos */
  reqLookup = computed((): Record<string, string> => {
    const gi = this.giContenido();
    if (!gi) return {};
    const map: Record<string, string> = {};
    const add = (arr: any[], idKey: string, textKey: string) =>
      (arr || []).forEach((r: any) => { if (r[idKey]) map[r[idKey]] = r[textKey] || ''; });
    add(gi['reglasNegocio'],                 'id', 'descripcion');
    add(gi['casosDeUso'],                    'id', 'titulo');
    add(gi['criteriosAceptacion'],           'id', 'descripcion');
    add(gi['criteriosAceptacionPreliminares'],'id', 'descripcion');
    return map;
  });

  get tieneInterruptActivo(): boolean {
    return !!this.interrupt() && this.interrupt()?.estado === 'ESPERANDO_RESPUESTA';
  }

  get esInterruptGIRevision(): boolean {
    const i = this.interrupt();
    if (!i) return false;
    return (i.tipo as string) === 'GI_REVISION';
  }

  get estaEnGIBorrador(): boolean {
    return this.feature()?.estado_flujo_feature === 'GI_BORRADOR';
  }

  get estaEnREQAprobados(): boolean {
    return this.feature()?.estado_flujo_feature === 'REQ_TECNICOS_APROBADOS';
  }

  /** DSR Checklist — 6 items that must be green before PO can generate HUs */
  dsrChecklist = computed(() => {
    const gf = this.giFinalTabs();
    const gi = this.giContenido();
    const giFinalRaw = this.giFinal();
    const src = giFinalRaw
      ? ((giFinalRaw['contenido'] as Record<string, any> | null) ?? giFinalRaw)
      : null;

    const nfrsOk = gf.nfrs.length > 0 && gf.nfrs.every((n: any) =>
      n['valor'] !== null && n['valor'] !== undefined && n['valor'] !== '' && n['unidad']
    );
    const adrsOk = gf.adrs.length >= 2 && gf.adrs.every((a: any) =>
      a['alternativas'] || a['consecuencias']
    );
    const compOk = gf.componentes.length > 0 && gf.componentes.every((c: any) =>
      c['nombre'] && c['responsabilidad']
    );
    const tbds = src ? (src['tbds'] as any[] | undefined) ?? [] : [];
    const noTbds = tbds.length === 0;
    const sesionCerrada = this.feature()?.estado_flujo_feature === 'REQ_TECNICOS_APROBADOS' ||
                          this.grafoTerminado() ||
                          (!!this.interrupt() && this.interrupt()?.tipo === 'GI_REVISION');
    const criticoOk = !gf.riesgos.some((r: any) => r['impacto'] === 'CRITICO' && !r['mitigacion']);

    return [
      { label: 'GI Final completo con NFRs numéricos', ok: nfrsOk },
      { label: 'ADRs aprobados con tradeoffs explícitos (mín. 2)', ok: adrsOk },
      { label: 'Componentes técnicos definidos con responsabilidades', ok: compOk },
      { label: 'Sin TBDs sin dueño ni deadline', ok: noTbds },
      { label: 'Sesión de elicitación cerrada formalmente', ok: sesionCerrada },
      { label: 'Sub Crítico de Grafo 2 aprobó el cierre', ok: criticoOk },
    ];
  });

  get dsrAllGreen(): boolean {
    return this.dsrChecklist().every(item => item.ok);
  }

  featureId = '';
  private wsSub?: Subscription;
  private queryParamSub?: Subscription;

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

    // Resetear tarjetas expandidas cuando el panel se cierra
    effect(() => {
      if (!this.panelAbierto()) {
        this.expandedCards.set(new Set());
      }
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
        if (estado === 'DEFINIENDO_REQ_TECNICOS' || estado === 'GI_FINAL_PENDIENTE') {
          this.wsSub?.unsubscribe();
          this.wsSvc.disconnect();
          this.conectarWS();
        }
      }
    });
    this.cargarFeature();
  }

  ngOnDestroy(): void {
    this.wsSub?.unsubscribe();
    this.queryParamSub?.unsubscribe();
    this.wsSvc.disconnect();
  }

  // ── Carga inicial ──────────────────────────────────────────────────────────

  private cargarFeature(): void {
    this.featureSvc.obtener(this.featureId).subscribe({
      next: (f) => {
        this.feature.set(f);
        const estado = f.estado_flujo_feature;
        const estadoIndex = STEPS.find(s => s.estado === estado)?.index ?? -1;
        const estadosValidos = ['GI_BORRADOR', 'DEFINIENDO_REQ_TECNICOS', 'GI_FINAL_PENDIENTE', 'REQ_TECNICOS_APROBADOS'];

        // Modo historial: feature must have reached GI_BORRADOR (index ≥ 4) or beyond.
        // Modo normal: must be exactly in one of the valid states.
        const esValido = this.modoHistorial()
          ? estadoIndex >= 4
          : estadosValidos.includes(estado);

        if (!esValido) {
          this.cargando.set(false);
          if (this.modoHistorial()) {
            this.toast.error('No disponible', 'Esta feature no pasó por el estado de Definición Técnica.');
          } else {
            this.toast.info('Estado no coincide', `Feature en "${estado}". Redirigiendo.`);
          }
          this.router.navigate(['/'], { queryParams: { proyecto: f.proyecto_id } });
          return;
        }
        this.cargando.set(false);
        this.cargarGiBorrador();
        this.cargarSeDiag();

        if (estado === 'DEFINIENDO_REQ_TECNICOS' || estado === 'GI_FINAL_PENDIENTE') {
          this.cargarGiFinal();
          if (!this.modoHistorial()) {
            this.conectarWS();
            this.cargarHistorial();
          }
        } else if (estado === 'REQ_TECNICOS_APROBADOS' || (this.modoHistorial() && estadoIndex > 7)) {
          // REQ_TECNICOS_APROBADOS is the last state this component handles (index 7).
          // In historial mode, states beyond index 7 (GENERANDO_HU, HU_APROBADAS, LISTA_PARA_DESARROLLO)
          // are shown as the completed view.
          this.grafoTerminado.set(true);
          this.cargarGiFinal();
          if (estado === 'REQ_TECNICOS_APROBADOS') {
            // No forzamos tab — GI Borrador sigue siendo el contexto principal
            this.mensajes.set([{
              tipo: 'sistema',
              texto: 'Definición Técnica completada. GI Final aprobado por el LT.',
              timestamp: new Date(),
            }]);
          }
        }
        // GI_BORRADOR: mostrar botón "Iniciar Definición Técnica"
      },
      error: (e) => {
        this.toast.fromHttpError(e, 'Error al cargar feature');
        this.cargando.set(false);
      },
    });
  }

  private cargarGiBorrador(): void {
    this.featureSvc.getGiBorrador(this.featureId).subscribe({
      next: (gi) => { if (gi) this.giBorrador.set(gi as unknown as Record<string, unknown>); },
      error: () => {},
    });
  }

  private cargarSeDiag(): void {
    this.featureSvc.getDiagnostico(this.featureId).subscribe({
      next: ({ diagnostico }) => {
        if (diagnostico?.contenido) this.seDiag.set(diagnostico.contenido as Record<string, unknown>);
      },
      error: () => {},
    });
  }

  private cargarGiFinal(): void {
    this.featureSvc.obtenerGiFinal(this.featureId).subscribe({
      next: (gi) => {
        if (gi && Object.keys(gi).length > 0) {
          this.giFinal.set(gi);
          // No cambiamos tabActivo — el LT decide cuándo mirar el GI Final
        }
      },
      error: () => {},
    });
  }

  private cargarHistorial(): void {
    this.hitlSvc.getSesionHistorialGrafo2(this.featureId).subscribe({
      next: ({ tandas }) => {
        if (!tandas.length) {
          this.cargarInterruptActivo();
          return;
        }

        const msgs: MensajeChat[] = [];
        let maxRonda = 0;

        // Track tanda_ids ya representadas en el chat para dedup de interrupt activo
        const tandaIdsHidratadas = new Set<string>();

        for (const { tanda, respuesta } of tandas) {
          const ronda = Number(tanda['numero_ronda'] ?? 0);
          if (ronda > maxRonda) maxRonda = ronda;

          const tandaId = String(tanda['id'] ?? '');
          if (tandaId) tandaIdsHidratadas.add(tandaId);

          // aportes_workers contiene { workers: [...], sub_critico: {...} } si fue persistido
          const aportesWorkers = (tanda['aportes_workers'] ?? null) as Record<string, unknown> | null;
          const workerAportes = (aportesWorkers?.['workers'] ?? []) as Array<Record<string, unknown>>;
          const subCriticoAporte = (aportesWorkers?.['sub_critico'] ?? null) as Record<string, unknown> | null;

          msgs.push({
            tipo: 'ronda',
            rondaNum: ronda,
            texto: `Ronda ${ronda} — workers en ejecución paralela`,
            timestamp: new Date(String(tanda['creada_en'] ?? '')),
          });

          // ── Rehidratar aportes de workers ──────────────────────────────────
          const pwMap = (tanda['preguntas_por_worker'] ?? {}) as Record<string, unknown[]>;
          for (const [worker, pArr] of Object.entries(pwMap)) {
            const pregsWorker = (pArr as Array<Record<string, unknown>>).map((p) => ({
              id: String(p['id'] ?? ''),
              texto: String(p['texto'] ?? ''),
              itemAbierto: String(p['itemAbierto'] ?? ''),
            }));

            // Buscar el aporte persistido de este worker para obtener su analisis real
            const workerAporte = workerAportes.find(
              (a) => String(a['subagente'] ?? '').toLowerCase() === worker.toLowerCase()
            );
            const analisis = workerAporte
              ? String(workerAporte['analisis'] ?? (pregsWorker[0]?.itemAbierto || `Ronda ${ronda}`))
              : (pregsWorker[0]?.itemAbierto || `Ronda ${ronda}`);

            const card: WorkerCard = {
              subagente: worker,
              ronda,
              analisis,
              preguntasLT: pregsWorker.map((p) => p.texto).filter(Boolean),
            };
            msgs.push({
              tipo: 'worker',
              subagente: worker,
              workerCard: card,
              timestamp: new Date(String(tanda['creada_en'] ?? '')),
            });
          }

          // ── Card del Sub Crítico (si fue persistido) ───────────────────────
          if (subCriticoAporte) {
            const preguntasSubCritico = (subCriticoAporte['preguntasGeneradas'] ?? []) as Array<Record<string, unknown>>;
            const itemsAbiertos = toArr(subCriticoAporte['itemsAbiertos']);
            const itemsCerrados = toArr(subCriticoAporte['itemsCerrados']);
            const completitud = Boolean(subCriticoAporte['completitudTotal']);
            const analisis = String(subCriticoAporte['analisis'] ?? '');

            const criticoCard: CriticoCard = {
              ronda,
              analisis: analisis || (itemsAbiertos.length
                ? `${itemsAbiertos.length} ítem(s) técnico(s) pendiente(s).`
                : 'Evaluación técnica completada.'),
              itemsAbiertos,
              itemsCerrados,
              completitudTotal: completitud,
              preguntasLT: preguntasSubCritico.length,
            };
            msgs.push({
              tipo: 'critico',
              subagente: 'SUB_CRITICO',
              criticoCard,
              timestamp: new Date(String(tanda['creada_en'] ?? '')),
            });
          }

          // ── Interrupt card para la tanda ───────────────────────────────────
          const todasPregs = Object.entries(pwMap).flatMap(([, pArr]) =>
            (pArr as Array<Record<string, unknown>>).map((p) => ({
              id: String(p['id'] ?? ''),
              texto: String(p['texto'] ?? ''),
              itemAbierto: String(p['itemAbierto'] ?? ''),
            }))
          );
          msgs.push({
            tipo: 'interrupt',
            subagente: `Orquestador — Tanda ${ronda}`,
            interruptCard: {
              tipo: 'TANDA_PREGUNTAS',
              interruptId: String(tanda['interrupt_id'] ?? tanda['id'] ?? ''),
              preguntasLT: todasPregs.length ? todasPregs : undefined,
              ronda,
            },
            timestamp: new Date(String(tanda['creada_en'] ?? '')),
          });

          if (respuesta) {
            const respuestasDict = (respuesta as Record<string, unknown>)['respuestas'];
            let texto = '';
            if (respuestasDict && typeof respuestasDict === 'object') {
              texto = Object.values(respuestasDict as Record<string, unknown>)[0] as string ?? '';
            }
            if (!texto) {
              texto = String(
                (respuesta as Record<string, unknown>)['respuesta'] ??
                (respuesta as Record<string, unknown>)['contenido'] ?? ''
              );
            }
            if (texto) {
              msgs.push({
                tipo: 'lt',
                texto,
                timestamp: new Date(String(
                  (respuesta as Record<string, unknown>)['respondida_en'] ??
                  (respuesta as Record<string, unknown>)['creada_en'] ?? ''
                )),
              });
            }
          }
        }

        this.mensajes.set(msgs);
        this.totalRondas.set(maxRonda);

        // Cargar interrupt activo DESPUÉS de hidratar historial,
        // pasando los tanda_ids ya representados para dedup.
        // También pasamos las tandas para construir un interrupt sintético
        // como fallback si el endpoint no devuelve nada válido.
        this.cargarInterruptActivo(tandaIdsHidratadas, tandas);
      },
      error: () => {
        this.cargarInterruptActivo();
      },
    });
  }

  private cargarInterruptActivo(
    tandaIdsHidratadas?: Set<string>,
    tandas?: Array<{ tanda: unknown; respuesta: unknown }>,
  ): void {
    this.hitlSvc.getInterruptActivoGrafo2(this.featureId).subscribe({
      next: (interrupt) => {
        if (interrupt?.estado === 'ESPERANDO_RESPUESTA') {
          // Dedup: si el interrupt pertenece a una tanda ya hidratada,
          // solo registrar el interrupt (para que el LT pueda responder)
          // sin añadir un nuevo mensaje de tanda al chat.
          const payload = (interrupt.payload ?? {}) as Record<string, unknown>;
          const tandaId = String(payload['tanda_id'] ?? '');
          const yaHidratada = tandaIdsHidratadas?.has(tandaId) ?? false;
          this.recibirInterrupt(interrupt, yaHidratada);
        } else {
          // Fallback: el endpoint no devolvió un interrupt válido (p. ej. devuelve {}).
          // Si hay una tanda pendiente sin respuesta en el historial, construimos
          // un interrupt sintético para que el LT pueda responder.
          this.intentarInterruptSintetico(tandas, tandaIdsHidratadas);
        }
      },
      error: () => {
        this.intentarInterruptSintetico(tandas, tandaIdsHidratadas);
      },
    });
  }

  /** Construye un InterruptHITL sintético desde la última tanda pendiente del historial.
   *  Se usa cuando el endpoint /hitl/activo no devuelve un interrupt válido. */
  private intentarInterruptSintetico(
    tandas?: Array<{ tanda: unknown; respuesta: unknown }>,
    tandaIdsHidratadas?: Set<string>,
  ): void {
    if (!tandas?.length) return;

    // Buscar la última tanda sin respuesta
    const ultima = [...tandas].reverse().find(({ respuesta }) => !respuesta);
    if (!ultima) return;

    const tanda = ultima.tanda as Record<string, unknown>;
    const tandaEstado = String(tanda['estado'] ?? '');
    // Solo si está PENDIENTE (no respondida)
    if (tandaEstado === 'RESPONDIDA' || tandaEstado === 'RESPONDIDO') return;

    const tandaId   = String(tanda['id'] ?? '');
    const ronda     = Number(tanda['numero_ronda'] ?? 0);
    const interruptId = String(tanda['interrupt_id'] ?? tandaId);

    // Extraer todas las preguntas de preguntas_por_worker
    const pwMap = (tanda['preguntas_por_worker'] ?? {}) as Record<string, unknown[]>;
    const preguntas = Object.values(pwMap).flatMap((pArr) =>
      (pArr as Array<Record<string, unknown>>).map((p) => ({
        id: String(p['id'] ?? ''),
        texto: String(p['texto'] ?? ''),
        itemAbierto: String(p['itemAbierto'] ?? p['item_abierto'] ?? ''),
      }))
    );

    const interruptSintetico: InterruptHITL = {
      id: interruptId,
      feature_id: this.featureId,
      tipo: 'TANDA_PREGUNTAS',
      estado: 'ESPERANDO_RESPUESTA',
      creado_en: String(tanda['creada_en'] ?? ''),
      payload: {
        tanda_id: tandaId,
        ronda,
        preguntas,
      },
    };

    // yaHidratada=true: la tanda ya está en el chat, solo registramos el interrupt
    // para habilitar el input de respuesta sin duplicar el mensaje.
    const yaHidratada = tandaIdsHidratadas?.has(tandaId) ?? true;
    this.recibirInterrupt(interruptSintetico, yaHidratada);
  }

  // ── Acción LT — Iniciar Definición Técnica ────────────────────────────────

  iniciarDefinicionTecnica(): void {
    this.iniciando.set(true);
    this.featureSvc.iniciarDefinicionTecnica(this.featureId).subscribe({
      next: (f) => {
        this.feature.set(f);
        this.iniciando.set(false);
        this.mensajes.set([{
          tipo: 'sistema',
          texto: 'Definición técnica iniciada. El Grafo 2 está arrancando con 8 workers especializados...',
          timestamp: new Date(),
        }]);
        this.toast.info('Definición técnica iniciada', 'El Grafo 2 está arrancando con 8 workers especializados.');
        // Asegurar que no hay WS previo antes de reconectar
        this.wsSub?.unsubscribe();
        this.wsSvc.disconnect();
        this.conectarWS();
      },
      error: (e) => {
        this.toast.fromHttpError(e, 'Error al iniciar definición técnica');
        this.iniciando.set(false);
      },
    });
  }

  // ── WebSocket ──────────────────────────────────────────────────────────────

  private conectarWS(): void {
    // Desuscribir la suscripción anterior antes de crear una nueva.
    // Sin esto, si conectarWS() se llama dos veces (ej. cargarFeature + iniciarDefinicionTecnica),
    // ambas suscripciones quedan vivas en el mismo Subject → mensajes duplicados.
    this.wsSub?.unsubscribe();
    this.wsSub = this.wsSvc.connect(this.featureId, environment.grafo2Url).subscribe({
      next: (msg) => this.procesarMensajeWS(msg as Record<string, unknown>),
    });
  }

  private procesarMensajeWS(msg: Record<string, unknown>): void {
    const tipoEvento = msg['tipo_evento'] as string;
    const payload = (msg['payload'] ?? {}) as Record<string, unknown>;

    // Reconexión WS — recargar interrupt activo para no perder el interrupt emitido durante la caída
    if (tipoEvento === WS_RECONECTADO) {
      this.cargarInterruptActivo();
      return;
    }

    switch (tipoEvento) {

      // ── Nodo en ejecución — solo actualiza spinner, NO va al chat ──────────
      case 'ANALIZANDO': {
        this.nodoActual.set(String(payload['nodo'] ?? payload['mensaje'] ?? ''));
        break;
      }

      // ── Plan de activación de workers ──────────────────────────────────────
      case 'PLAN_ACTIVACION_LISTO': {
        const workers = payload['workersActivos'] as string[] | undefined;
        if (workers) this.workersActivos.set(workers);
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: `Plan de activación: ${(workers ?? []).join(', ')}`,
          timestamp: new Date(),
        }]);
        break;
      }

      // ── Inicio de ronda ────────────────────────────────────────────────────
      case 'RONDA_INICIADA': {
        const ronda = Number(payload['ronda'] ?? 0);
        this.rondaActual.set(ronda);
        this.mensajes.update((l) => [...l, {
          tipo: 'ronda',
          rondaNum: ronda,
          texto: `Ronda ${ronda} — Workers en ejecución paralela`,
          timestamp: new Date(),
        }]);
        break;
      }

      // ── Aporte de worker (WORKER_COMPLETADO tiene el análisis completo) ────
      case 'WORKER_COMPLETADO': {
        const sub = String(payload['subagente'] ?? 'Worker');
        const analisis = String(payload['analisis'] ?? '');
        const itemsNuevos = toArr(payload['itemsNuevos']);
        const itemsCerrados = toArr(payload['itemsCerrados']);
        const adrsEscritos = Number(payload['adrsEscritos'] ?? 0);
        const ronda = Number(payload['ronda'] ?? this.rondaActual());

        const card: WorkerCard = { subagente: sub, ronda, analisis, itemsNuevos, itemsCerrados, adrsEscritos };
        // preguntasLT del worker (strings, diferente a preguntas del interrupt)
        const pltRaw = toArr(payload['preguntasLT'] ?? payload['preguntas'] ?? []);
        if (pltRaw.length) card.preguntasLT = pltRaw;
        this.mensajes.update((l) => [...l, {
          tipo: 'worker',
          subagente: sub,
          workerCard: card,
          timestamp: new Date(),
        }]);
        break;
      }

      // ── WORKER_APORTE viene del sub_critico (análisis con preguntas) ───────
      case 'WORKER_APORTE': {
        const sub = String(payload['subagente'] ?? 'Worker');
        const isCritico = sub.toLowerCase().includes('critico') || sub.toLowerCase().includes('crítico');
        if (isCritico) {
          // El aporte del sub crítico llega aquí también, pero SUB_CRITICO_EVALUACION es más completo
          break;
        }
        const analisis = String(payload['analisis'] ?? '');
        const ronda = Number(payload['ronda'] ?? this.rondaActual());
        const card: WorkerCard = { subagente: sub, ronda, analisis };
        this.mensajes.update((l) => [...l, {
          tipo: 'worker',
          subagente: sub,
          workerCard: card,
          timestamp: new Date(),
        }]);
        break;
      }

      // ── Evaluación del Sub Crítico ─────────────────────────────────────────
      case 'SUB_CRITICO_EVALUACION': {
        const ronda = Number(payload['ronda'] ?? this.rondaActual());
        const card: CriticoCard = {
          ronda,
          analisis: String(payload['analisis'] ?? ''),
          itemsAbiertos: toArr(payload['itemsAbiertos']),
          itemsCerrados: toArr(payload['itemsCerrados']),
          completitudTotal: Boolean(payload['completitudTotal']),
          preguntasLT: Number(payload['preguntasLT'] ?? 0),
        };
        this.mensajes.update((l) => [...l, {
          tipo: 'critico',
          subagente: 'Sub Crítico',
          criticoCard: card,
          timestamp: new Date(),
        }]);
        break;
      }

      // ── Fin de ronda ───────────────────────────────────────────────────────
      case 'RONDA_COMPLETADA': {
        const ronda = Number(payload['ronda'] ?? 0);
        this.totalRondas.set(ronda);
        this.nodoActual.set('');
        break;
      }

      // ── ADR escrito ────────────────────────────────────────────────────────
      case 'ADR_ESCRITO': {
        const titulo = String(payload['titulo'] ?? 'ADR');
        const tipo = String(payload['tipo_adr'] ?? '');
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: `ADR registrado: "${titulo}" [${tipo}]`,
          timestamp: new Date(),
        }]);
        this.toast.info('ADR registrado', `"${titulo}" [${tipo}]`);
        break;
      }

      // ── Interrupt HITL genérico (TANDA_PREGUNTAS desde persistir_tanda) ───
      case 'INTERRUPT_HITL': {
        const interruptId = payload['interrupt_id'] as string | undefined;
        if (interruptId) {
          this.hitlSvc.getInterruptActivoGrafo2(this.featureId).subscribe({
            next: (i) => { if (i?.estado === 'ESPERANDO_RESPUESTA') this.recibirInterrupt(i); },
            error: () => {},
          });
        }
        this.toast.info('Nueva pregunta disponible', 'El agente requiere tu respuesta.');
        break;
      }

      // ── GI Revisión interrupt (viene de consolidar_gi_final) ───────────────
      case 'GI_REVISION_INTERRUPT': {
        this.hitlSvc.getInterruptActivoGrafo2(this.featureId).subscribe({
          next: (i) => { if (i?.estado === 'ESPERANDO_RESPUESTA') this.recibirInterrupt(i); },
          error: () => {},
        });
        this.toast.info('GI Final listo para revisión', 'Por favor revisa el documento antes de aprobar.');
        break;
      }

      // ── GI Final consolidado por primera vez ───────────────────────────────
      case 'GI_FINAL_LISTO': {
        this.nodoActual.set('');
        this.cargarGiFinal();
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: 'GI Final consolidado. Esperando revisión del LT.',
          timestamp: new Date(),
        }]);
        this.toast.info('GI Final consolidado', 'Listo para revisión del LT.');
        break;
      }

      // ── GI Final re-consolidado tras ajuste del LT ─────────────────────────
      case 'GI_FINAL_ACTUALIZADO': {
        this.nodoActual.set('');
        this.cargarGiFinal();
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: 'GI Final actualizado con los ajustes del LT. Esperando revisión.',
          timestamp: new Date(),
        }]);
        this.toast.info('GI Final actualizado', 'Los ajustes han sido incorporados.');
        break;
      }

      // ── Respuesta del LT recibida (confirmación de procesamiento) ──────────
      case 'RESPUESTA_LT_RECIBIDA': {
        const tipo = String(payload['tipo'] ?? '');
        const resumen = String(payload['resumen'] ?? '').slice(0, 120);
        if (resumen) {
          this.mensajes.update((l) => [...l, {
            tipo: 'sistema',
            texto: `Respuesta LT procesada [${tipo}]: "${resumen}..."`,
            timestamp: new Date(),
          }]);
        }
        break;
      }

      // ── LT confirmó el cierre ──────────────────────────────────────────────
      case 'CIERRE_CONFIRMADO': {
        this.interrupt.set(null);
        this.grafoTerminado.set(true);
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: 'GI Final aprobado. El Grafo 2 está finalizando...',
          timestamp: new Date(),
        }]);
        this.toast.success('GI Final aprobado', 'El Grafo 2 está finalizando.');
        break;
      }

      // ── LT solicitó ajustes ────────────────────────────────────────────────
      case 'AJUSTES_SOLICITADOS': {
        this.interrupt.set(null);
        this.modoAjuste.set(false);
        const ajustes = String(payload['ajustes'] ?? '').slice(0, 100);
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: `Ajustes solicitados. Re-ejecutando workers relevantes...${ajustes ? ` "${ajustes}"` : ''}`,
          timestamp: new Date(),
        }]);
        break;
      }

      // ── Grafo terminó completamente ────────────────────────────────────────
      case 'GRAFO_COMPLETADO': {
        this.interrupt.set(null);
        this.grafoTerminado.set(true);
        this.nodoActual.set('');
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: 'Grafo 2 completado. GI Final listo — el LT puede aprobar los requisitos técnicos.',
          timestamp: new Date(),
        }]);
        this.cargarGiFinal();
        this.featureSvc.obtener(this.featureId).subscribe((f) => this.feature.set(f));
        this.toast.success('Grafo 2 completado', 'El GI Final está listo para aprobación.');
        break;
      }

      // ── Error del grafo ────────────────────────────────────────────────────
      case 'GRAFO_ERROR': {
        this.nodoActual.set('');
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: `Error en el Grafo 2: ${payload['error'] ?? payload['mensaje'] ?? 'sin detalle'}`,
          timestamp: new Date(),
        }]);
        this.toast.error('Error en el Grafo 2', String(payload['error'] ?? payload['mensaje'] ?? 'sin detalle'));
        break;
      }
    }
  }

  private recibirInterrupt(interrupt: InterruptHITL, yaHidratada = false): void {
    if (this.interrupt()?.id === interrupt.id) return;
    this.interrupt.set(interrupt);

    const payload = interrupt.payload as Record<string, unknown>;
    const esTanda = (interrupt.tipo as string) === 'TANDA_PREGUNTAS';
    const esRevision = (interrupt.tipo as string) === 'GI_REVISION';

    // Si la tanda ya fue rehidratada desde el historial, no duplicamos el mensaje en el chat.
    // Aún así registramos el interrupt (arriba) para que el LT pueda responder.
    if (yaHidratada && esTanda) return;

    const preguntasRaw = payload['preguntas'] ?? payload['preguntas_lt'] ?? [];
    const preguntas = toPreguntas(preguntasRaw);
    const ronda = Number(payload['ronda'] ?? 0);
    const itemsAbiertos = toArr(payload['items_abiertos'] ?? payload['itemsAbiertos']);

    const card: InterruptCard = {
      tipo: esRevision ? 'GI_REVISION' : 'TANDA_PREGUNTAS',
      interruptId: interrupt.id,
      preguntasLT: preguntas.length ? preguntas : undefined,
      ronda: ronda || undefined,
      itemsAbiertos: itemsAbiertos.length ? itemsAbiertos : undefined,
      resumenGI: esRevision ? String(payload['resumen'] ?? payload['resumenGI'] ?? payload['mensaje_al_lt'] ?? '') || undefined : undefined,
    };

    // Cuando llega GI_REVISION, el payload contiene el GI Final completo —
    // lo usamos directamente para poblar el panel derecho sin esperar al endpoint.
    if (esRevision) {
      const giFinalDesdePay = payload['gi_final'] as Record<string, unknown> | undefined;
      if (giFinalDesdePay && Object.keys(giFinalDesdePay).length > 0) {
        this.giFinal.set(giFinalDesdePay);
      }
    }

    this.mensajes.update((l) => [...l, {
      tipo: 'interrupt',
      subagente: esRevision ? 'Orquestador — Revisión GI Final' : `Orquestador — Tanda ${ronda}`,
      interruptCard: card,
      timestamp: new Date(),
    }]);

    // Al llegar GI_REVISION, notificamos pero NO cambiamos el tab automáticamente
    // El LT puede ver el GI Final haciendo clic en la tab cuando quiera
  }

  // ── Acciones HITL ──────────────────────────────────────────────────────────

  enviarRespuestaTanda(): void {
    const interrupt = this.interrupt();
    const texto = this.respuestaTexto().trim();
    if (!interrupt || !texto) return;
    this.respondiendo.set(true);
    this.hitlSvc.responderGrafo2(this.featureId, {
      interrupt_id: interrupt.id,
      tipo: 'RESPUESTA_TANDA',
      payload: { respuesta: texto },
    }).subscribe({
      next: () => {
        this.mensajes.update((l) => [...l, {
          tipo: 'lt', texto, timestamp: new Date(),
        }]);
        this.toast.info('Respuesta enviada', 'El agente procesará tu respuesta.');
        this.interrupt.set(null);
        this.respuestaTexto.set('');
        this.respondiendo.set(false);
      },
      error: (e) => {
        this.toast.error('Error al responder', e?.error?.detail ?? e?.message);
        this.respondiendo.set(false);
      },
    });
  }

  confirmarGIFinal(): void {
    const interrupt = this.interrupt();
    if (!interrupt) return;
    this.respondiendo.set(true);

    const dsr: DSRChecklist = {
      gi_final_con_nfrs_numericos: true,
      adrs_con_tradeoffs: true,
      componentes_con_responsabilidades: true,
      sin_tbds_sin_responsable: true,
      sesion_elicitacion_cerrada: true,
      sub_critico_grafo2_aprobo: true,
    };

    // If already at GI_FINAL_PENDIENTE, the Grafo 2 signal already ran (possibly with error).
    // Skip the HITL resume call to avoid a second 422 in the background, and go straight
    // to the public aprobar-gi endpoint which does the real state transition.
    const estado = this.feature()?.estado_flujo_feature;
    const hitl$ = estado === 'GI_FINAL_PENDIENTE'
      ? of({ status: 'SKIPPED' })
      : this.hitlSvc.responderGrafo2(this.featureId, {
          interrupt_id: interrupt.id,
          tipo: 'CONFIRMAR_CIERRE',
          payload: {},
        });

    hitl$.pipe(
      switchMap(() => this.featureSvc.aprobarGi(this.featureId, dsr)),
    ).subscribe({
      next: (feature) => {
        this.feature.set(feature);
        this.interrupt.set(null);
        this.respondiendo.set(false);
        this.grafoTerminado.set(true);
        this.toast.success('GI Final aprobado', 'Iniciando generación de Historias de Usuario...');
        // El backend auto-avanza a GENERANDO_HU y lanza Grafo 3 — navegamos directo
        this.router.navigate(['/generando-hu', this.featureId]);
      },
      error: (e) => {
        this.toast.error('Error al aprobar GI Final', e?.error?.detail ?? e?.message);
        this.respondiendo.set(false);
      },
    });
  }

  solicitarAjustesGI(): void {
    const interrupt = this.interrupt();
    const texto = this.ajusteTexto().trim();
    if (!interrupt || !texto) return;
    this.respondiendo.set(true);
    this.hitlSvc.responderGrafo2(this.featureId, {
      interrupt_id: interrupt.id,
      tipo: 'SOLICITAR_AJUSTES',
      payload: { ajustes: texto, secciones: [] as string[] },
    }).subscribe({
      next: () => {
        this.mensajes.update((l) => [...l, {
          tipo: 'lt', texto: `Ajuste solicitado: ${texto}`, timestamp: new Date(),
        }]);
        this.toast.info('Ajuste solicitado', 'El agente incorporará los cambios.');
        this.interrupt.set(null);
        this.modoAjuste.set(false);
        this.ajusteTexto.set('');
        this.respondiendo.set(false);
      },
      error: (e) => {
        this.toast.error('Error al solicitar ajustes', e?.error?.detail ?? e?.message);
        this.respondiendo.set(false);
      },
    });
  }

  generarHistoriasUsuario(): void {
    this.iniciando.set(true);
    this.featureSvc.iniciarGeneracionHU(this.featureId).subscribe({
      next: (f) => {
        this.feature.set(f);
        this.iniciando.set(false);
        this.toast.info('Generación de HUs iniciada', 'Redirigiendo al generador...');
        this.router.navigate(['/generando-hu', this.featureId]);
      },
      error: (e) => {
        this.toast.error('Error al iniciar generación de HUs', e?.error?.detail ?? e?.message);
        this.iniciando.set(false);
      },
    });
  }

  volver(): void {
    const f = this.feature();
    this.router.navigate(['/'], { queryParams: { proyecto: f?.proyecto_id } });
  }

  volverAlEstadoActual(): void {
    const f = this.feature();
    if (!f) { this.router.navigate(['/']); return; }
    const estado = f.estado_flujo_feature;
    if (estado === 'DIAGNOSTICANDO') {
      this.router.navigate(['/diagnostico', this.featureId]);
    } else if (['ELICITANDO', 'ELICITACION_COMPLETADA', 'GI_BORRADOR'].includes(estado)) {
      this.router.navigate(['/elicitando', this.featureId]);
    } else if (['DEFINIENDO_REQ_TECNICOS', 'GI_FINAL_PENDIENTE', 'REQ_TECNICOS_APROBADOS'].includes(estado)) {
      // Same component — strip query params reactively
      this.router.navigate([], { relativeTo: this.route, queryParams: {} });
    } else if (['GENERANDO_HU', 'HU_APROBADAS', 'LISTA_PARA_DESARROLLO'].includes(estado)) {
      this.router.navigate(['/generando-hu', this.featureId]);
    } else {
      this.router.navigate(['/'], { queryParams: { proyecto: f.proyecto_id } });
    }
  }

  // ── Helpers de template ────────────────────────────────────────────────────

  chipClase(subagente: string): string    { return chipClasePor(subagente); }
  chipFamilia(subagente: string): string  { return chipFamiliaPor(subagente); }
  nombreSubagente(raw: string): string    { return nombreSubagentePor(raw); }
  isString(val: unknown): boolean         { return typeof val === 'string'; }
  toStr(val: any): string                 { if (!val) return ''; if (typeof val === 'string') return val; if (Array.isArray(val)) return val.join(', '); return String(val); }

  /** Devuelve la clase CSS de color de burbuja según el subagente */
  bubbleAgentClase(subagente: string): string {
    const n = subagente.toLowerCase();
    if (n.includes('arquitecto'))                               return 'bubble-agent-arquitecto';
    if (n.includes('funcional'))                               return 'bubble-agent-funcional';
    if (n.includes('datos'))                                   return 'bubble-agent-datos';
    if (n.includes('integracion') || n.includes('integración'))return 'bubble-agent-integraciones';
    if (n.includes('performance'))                             return 'bubble-agent-performance';
    if (n.includes('devops'))                                  return 'bubble-agent-devops';
    if (n.includes('riesgo'))                                  return 'bubble-agent-riesgos';
    if (n.includes('deuda'))                                   return 'bubble-agent-deuda';
    if (n.includes('critico') || n.includes('crítico'))        return 'bubble-agent-critico';
    return 'bubble-agent-orch';
  }

  nfrIcon(tipo: string): string {
    return tipo === 'LATENCIA' ? '⚡' : tipo === 'DISPONIBILIDAD' ? '◉' : tipo === 'THROUGHPUT' ? '⬆' : tipo === 'SEGURIDAD' ? '🔒' : '◉';
  }

  nfrClase(tipo: string): string {
    return tipo === 'LATENCIA' ? 'ci-card-indigo' : tipo === 'DISPONIBILIDAD' ? 'ci-card-green' : tipo === 'THROUGHPUT' ? 'ci-card-blue' : tipo === 'SEGURIDAD' ? 'ci-card-red' : 'ci-card-slate';
  }

  capaIcon(capa: string): string {
    const m: Record<string, string> = {
      FRONTEND: '🖼', BACKEND: '⚙', BFF: '🔰', MCP: '🔌',
      INFRA: '🏗', BASE_DE_DATOS: '💾', DATOS: '💾', INTEGRACIONES: '🔗', TRANSVERSAL: '🔀',
    };
    return m[capa] ?? '◉';
  }

  deudaCount(): number {
    const d = this.giFinalTabs().deuda;
    if (!d) return 0;
    return (d['tbds']?.length ?? 0) + (d['atajos']?.length ?? 0) + (d['refactorizaciones']?.length ?? 0);
  }
}