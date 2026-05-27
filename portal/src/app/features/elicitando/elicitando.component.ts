import {
  Component, OnInit, OnDestroy, signal, computed, ViewChild, ElementRef, effect, inject, HostListener,
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { Subscription } from 'rxjs';
import { FeatureService } from '../../core/services/feature.service';
import { AutoResizeDirective } from '../../shared/directives/auto-resize.directive';
import { HitlService } from '../../core/services/hitl.service';
import { AuthService } from '../../core/services/auth.service';
import { WebSocketService } from '../../core/services/websocket.service';
import { ToastService } from '../../core/services/toast.service';
import { ThemeService } from '../../core/services/theme.service';
import { environment } from '../../../environments/environment';
import { Feature, InterruptHITL, GiBorrador, STEPS, StepInfo } from '../../core/models/domain';
import { FeatureShellComponent } from '../../shared/feature-shell/feature-shell.component';
import { LoadingScreenComponent } from '../../shared/loading-screen/loading-screen.component';

// ── Interfaces de chat ────────────────────────────────────────────────────────

interface MensajeChat {
  tipo: 'worker' | 'po' | 'sistema' | 'tanda' | 'critico';
  subagente?: string;
  texto?: string;
  tandaCard?: TandaCard;
  workerCard?: WorkerCard;
  timestamp: Date;
}

interface WorkerCard {
  subagente: string;
  analisis: string;
  preguntasGeneradas: Array<{id: string; texto: string; worker: string; itemAbierto: string}>;
  itemsNuevos?: string[];
  itemsCerrados?: string[];
  // Sub Crítico extra
  itemsAbiertos?: string[];
  completitudTotal?: boolean;
}

interface TandaCard {
  numero: number;
  fase: string;
  preguntas: Array<{texto: string; worker: string; id: string; opciones?: {A: string; B: string; C: string}}>;
}

// ── Helpers ───────────────────────────────────────────────────────────────────

function toArr(val: unknown): string[] {
  if (Array.isArray(val)) return val.map((v) =>
    v && typeof v === 'object' ? String((v as Record<string,unknown>)['texto'] ?? JSON.stringify(v)) : String(v)
  );
  if (typeof val === 'string' && val.trim()) return [val];
  return [];
}

/** Extrae preguntas como objetos completos (con worker) desde el payload del interrupt */
function toPreguntasObj(val: unknown): Array<{texto: string; worker: string; id: string}> {
  if (!Array.isArray(val)) return [];
  return val.map((v) => {
    if (v && typeof v === 'object') {
      const r = v as Record<string, unknown>;
      return { texto: String(r['texto'] ?? ''), worker: String(r['worker'] ?? ''), id: String(r['id'] ?? '') };
    }
    return { texto: String(v), worker: '', id: '' };
  });
}

/** Nombre visible por clave de subagente (substring matching) */
function nombreSubagentePor(raw: string): string {
  const n = raw.toLowerCase();
  if (n.includes('critico') || n.includes('crítico'))           return 'Revisor Crítico';
  if (n.includes('funcional'))                                  return 'Analista Funcional';
  if (n.includes('ux') || n.includes('experiencia'))            return 'Diseñador UX';
  if (n.includes('datos') || n.includes('data'))                return 'Especialista de Datos';
  if (n.includes('tecnico') || n.includes('técnico'))           return 'Arquitecto Técnico';
  if (n.includes('arquitecto'))                                 return 'Arquitecto de Sistemas';
  if (n.includes('backend'))                                    return 'Ingeniero Backend';
  if (n.includes('frontend'))                                   return 'Desarrollador Frontend';
  if (n.includes('integraci'))                                  return 'Integrador de Sistemas';
  if (n.includes('devops') || n.includes('infraestructura'))    return 'Ingeniero DevOps';
  if (n.includes('seguridad') || n.includes('privacidad'))      return 'Especialista en Seguridad';
  if (n.includes('performance'))                                return 'Analista de Rendimiento';
  if (n.includes('riesgo'))                                     return 'Analista de Riesgos';
  if (n.includes('deuda'))                                      return 'Auditor de Deuda Técnica';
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

/** Clase CSS del chip por nombre de sub-agente */
function chipClasePor(subagente: string): string {
  const n = subagente.toLowerCase();
  if (n.includes('critico') || n.includes('crítico'))           return 'chip-critico';
  if (n.includes('funcional'))                                  return 'chip-funcional';
  if (n.includes('ux') || n.includes('experiencia'))            return 'chip-ux';
  if (n.includes('datos') || n.includes('data'))                return 'chip-data';
  if (n.includes('tecnico') || n.includes('técnico'))           return 'chip-tecnico';
  if (n.includes('arquitecto'))                                 return 'chip-arquitecto';
  if (n.includes('backend'))                                    return 'chip-backend';
  if (n.includes('frontend'))                                   return 'chip-frontend';
  if (n.includes('integraci'))                                  return 'chip-integraciones';
  if (n.includes('devops') || n.includes('infraestructura'))    return 'chip-devops';
  if (n.includes('seguridad') || n.includes('privacidad'))      return 'chip-seguridad';
  if (n.includes('performance'))                                return 'chip-performance';
  if (n.includes('riesgo'))                                     return 'chip-riesgos';
  if (n.includes('deuda'))                                      return 'chip-deuda';
  if (n.includes('impacto') || n.includes('legal') || n.includes('contexto')) return 'chip-funcional';
  return 'chip-orch';
}

/** Familia del chip para aplicar el borde de color por dominio */
function chipFamiliaPor(subagente: string): string {
  const n = subagente.toLowerCase();
  if (n.includes('critico') || n.includes('crítico') || n.includes('riesgo') || n.includes('deuda')) return 'chip-familia-control';
  if (n.includes('datos') || n.includes('data'))                return 'chip-familia-datos';
  if (n.includes('backend') || n.includes('frontend') || n.includes('arquitecto') || n.includes('tecnico') || n.includes('técnico') || n.includes('integraci') || n.includes('devops') || n.includes('infraestructura') || n.includes('seguridad') || n.includes('privacidad') || n.includes('performance')) return 'chip-familia-tecnica';
  if (n.includes('funcional') || n.includes('ux') || n.includes('experiencia') || n.includes('impacto') || n.includes('legal') || n.includes('contexto') || n.includes('objetivo') || n.includes('vision') || n.includes('requisito')) return 'chip-familia-negocio';
  return 'chip-familia-orch';
}

/** Clase CSS del bubble-worker por nombre de sub-agente */
function bubbleAgentClasePor(subagente: string): string {
  const n = subagente.toLowerCase();
  if (n.includes('funcional'))                       return 'bubble-agent-funcional';
  if (n.includes('ux'))                              return 'bubble-agent-ux';
  if (n.includes('datos') || n.includes('data'))     return 'bubble-agent-data';
  if (n.includes('tecnico') || n.includes('técnico')) return 'bubble-agent-tecnico';
  if (n.includes('critico') || n.includes('crítico')) return 'bubble-agent-critico';
  if (n.includes('po'))                              return 'bubble-agent-po';
  return 'bubble-agent-orch';
}

/** Clave normalizada de subagente para el set de activos */
function agentKeyPor(raw: string): string {
  const n = raw.toLowerCase();
  if (n.includes('funcional'))                       return 'funcional';
  if (n.includes('ux'))                              return 'ux';
  if (n.includes('datos') || n.includes('data'))     return 'data';
  if (n.includes('tecnico') || n.includes('técnico')) return 'tecnico';
  if (n.includes('critico') || n.includes('crítico')) return 'critico';
  if (n.includes('po'))                              return 'po';
  return 'orch';
}

/** Lista estática de los 6 subagentes para el grid de chips */
const SUBAGENTES_LISTA = [
  { key: 'po',       nombre: 'Product Owner',      clase: 'chip-po' },
  { key: 'funcional',nombre: 'Analista Funcional',  clase: 'chip-funcional' },
  { key: 'critico',  nombre: 'Revisor Crítico',     clase: 'chip-critico' },
  { key: 'tecnico',  nombre: 'Asesor Técnico',      clase: 'chip-tecnico' },
  { key: 'ux',       nombre: 'Diseñador UX',        clase: 'chip-ux' },
  { key: 'data',     nombre: 'Analista de Datos',   clase: 'chip-data' },
] as const;

// ── Componente ────────────────────────────────────────────────────────────────

@Component({
  selector: 'app-elicitando',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterModule, FeatureShellComponent, LoadingScreenComponent, AutoResizeDirective],
  templateUrl: './elicitando.component.html',
  styleUrl: './elicitando.component.css',
})
export class ElicitandoComponent implements OnInit, OnDestroy {
  readonly themeSvc = inject(ThemeService);
  private readonly authSvc = inject(AuthService);
  readonly nombreUsuario = computed(() => {
    const s = this.authSvc.session();
    return s ? `${s.firstName} ${s.lastName}` : 'Usuario';
  });

  @ViewChild('chatEl') chatEl!: ElementRef<HTMLDivElement>;
  @ViewChild('chatInputEl') chatInputEl?: ElementRef<HTMLTextAreaElement | HTMLInputElement>;

  feature     = signal<Feature | null>(null);
  interrupt   = signal<InterruptHITL | null>(null);
  giBorrador  = signal<GiBorrador | null>(null);
  giArtefactoId = signal<string | null>(null);  // persiste el id del GI para el PATCH de cierre
  historialTandas = signal<Array<{ tanda: Record<string, unknown>; respuesta: Record<string, unknown> | null }>>([]);

  mensajes    = signal<MensajeChat[]>([]);
  cargando    = signal(true);
  respondiendo = signal(false);

  // Input de respuesta a tanda
  respuestaTexto = signal('');

  // Panel derecho — patrón idéntico a DiagnosticoComponent
  vistaPanel  = signal<'gi' | 'sesion' | 'contexto'>('gi');
  panelAbierto = signal(true);

  readonly PANEL_MIN_WIDTH = 200;
  readonly PANEL_MAX_WIDTH = 680;
  panelWidth = signal(420);

  // Badge de notificación en el toggle GI cuando el panel está cerrado y llega nuevo GI
  badgeGI = signal(false);

  private resizing = false;
  private resizeStartX = 0;
  private resizeStartW = 0;
  giTab = signal<'resumen' | 'casos' | 'reglas' | 'datos' | 'calidad' | 'ux'>('resumen');

  // Checklist S4 — 5 ítems para habilitar confirmar cierre
  checklist = signal<boolean[]>([false, false, false, false, false]);

  // Filtro de workers activos en el chat
  filtroWorker = signal<string>('todos');

  // Subagentes activos durante la sesión (para el grid de chips)
  subagentesActivos = signal<Set<string>>(new Set());

  // Lista estática de subagentes para el grid
  readonly subagentesLista = SUBAGENTES_LISTA;

  // Estado de la sesión
  sesionCerrada = signal(false);
  totalRondas   = signal(0);
  totalPreguntas = signal(0);

  // Modo historial — true cuando se navega desde el stepper de un estado posterior
  modoHistorial = signal(false);

  readonly checklistLabels = [
    'He revisado la Descripción General completa',
    'He revisado todos los Criterios de Aceptación',
    'He revisado los Requisitos No Funcionales',
    'He revisado los Flujos principales (resumen)',
    'He revisado el Impacto en módulos existentes',
  ];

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
  }

  // ── Panel lateral — toggles, resize, shortcuts ────────────────────────────

  /**
   * Alterna entre vistas del panel lateral.
   * - Panel colapsado → expande y activa la vista
   * - Panel expandido + misma vista → colapsa
   * - Panel expandido + vista distinta → solo cambia la vista
   */
  toggleVista(vista: 'gi' | 'sesion' | 'contexto'): void {
    if (!this.panelAbierto()) {
      // Colapsado → expandir con la vista solicitada
      this.vistaPanel.set(vista);
      this.panelAbierto.set(true);
    } else if (this.vistaPanel() === vista) {
      // Expandido + misma vista → colapsar
      this.panelAbierto.set(false);
    } else {
      // Expandido + vista distinta → solo cambiar vista
      this.vistaPanel.set(vista);
    }
    if (vista === 'gi') this.badgeGI.set(false);
  }

  onResizeStart(event: MouseEvent): void {
    this.resizing = true;
    this.resizeStartX = event.clientX;
    this.resizeStartW = this.panelWidth();
    event.preventDefault();
  }

  @HostListener('document:mousemove', ['$event'])
  onResizeMove(event: MouseEvent): void {
    if (!this.resizing) return;
    const delta = this.resizeStartX - event.clientX;
    const newW = Math.min(this.PANEL_MAX_WIDTH, Math.max(this.PANEL_MIN_WIDTH, this.resizeStartW + delta));
    this.panelWidth.set(newW);
  }

  @HostListener('document:mouseup')
  onResizeEnd(): void {
    this.resizing = false;
  }

  @HostListener('document:keydown', ['$event'])
  onKeyDown(event: KeyboardEvent): void {
    const tag = (event.target as HTMLElement).tagName;
    const isEditing = tag === 'TEXTAREA' || tag === 'INPUT';
    const metaOrCtrl = event.metaKey || event.ctrlKey;

    if (metaOrCtrl && event.key === '1') {
      event.preventDefault();
      this.toggleVista('gi');
      return;
    }
    if (metaOrCtrl && event.key === '2') {
      event.preventDefault();
      this.toggleVista('contexto');
      return;
    }
    if (metaOrCtrl && event.key === '3') {
      event.preventDefault();
      if (this.sesionCerrada()) this.toggleVista('sesion');
      return;
    }
    if (metaOrCtrl && event.key === 'k') {
      event.preventDefault();
      this.chatInputEl?.nativeElement.focus();
      return;
    }
    if (event.key === 'Escape' && !isEditing) {
      if (this.panelAbierto()) { this.panelAbierto.set(false); return; }
    }
  }

  ngOnInit(): void {
    // Suscripción reactiva a query params — necesaria porque Angular reutiliza la
    // instancia del componente en navegación mismo-componente (irAStep / volverAlEstadoActual)
    // y ngOnInit no vuelve a ejecutarse.
    this.queryParamSub = this.route.queryParamMap.subscribe(params => {
      const historial = params.get('historial') === 'true';
      const wasHistorial = this.modoHistorial();
      this.modoHistorial.set(historial);
      // Al salir del modo historial con feature ya cargada, reconectar WS si aplica
      if (wasHistorial && !historial && this.feature()) {
        const estado = this.feature()!.estado_flujo_feature;
        if (estado === 'ELICITANDO') {
          this.conectarWS();
        }
        // ELICITACION_COMPLETADA / GI_BORRADOR: sesionCerrada ya es true, no necesita WS
      }
    });
    this.featureId = this.route.snapshot.paramMap.get('id') ?? '';
    this.cargarFeature();
  }

  ngOnDestroy(): void {
    this.wsSub?.unsubscribe();
    this.queryParamSub?.unsubscribe();
    this.wsSvc.disconnect();
  }

  // ── Carga inicial ──────────────────────────────────────────────────────────

  private cargarFeature(): void {
    if (!this.featureId) {
      this.toast.error('Error', 'ID de feature no válido.');
      this.router.navigate(['/']);
      return;
    }
    this.featureSvc.obtener(this.featureId).subscribe({
      next: (f) => {
        this.feature.set(f);
        const estado = f.estado_flujo_feature;
        const estadoIndex = STEPS.find(s => s.estado === estado)?.index ?? -1;
        const estadosValidos = ['ELICITANDO', 'ELICITACION_COMPLETADA', 'GI_BORRADOR'];

        // Modo historial: la feature debe haber pasado por ELICITANDO (index ≥ 2)
        // Modo normal: debe estar en uno de los estados válidos
        const esValido = this.modoHistorial()
          ? estadoIndex >= 2
          : estadosValidos.includes(estado);

        if (!esValido) {
          this.cargando.set(false);
          if (this.modoHistorial()) {
            this.toast.error('No disponible', 'Esta feature no pasó por el estado de Elicitación.');
            this.router.navigate(['/'], { queryParams: { proyecto: f.proyecto_id } });
          } else {
            this.redirigirPorEstado(estado);
          }
          return;
        }

        this.cargando.set(false);
        if (f.gi_artefacto_id) this.giArtefactoId.set(f.gi_artefacto_id);
        if (estado === 'ELICITACION_COMPLETADA' || estado === 'GI_BORRADOR') {
          this.sesionCerrada.set(true);
        }
        this.cargarHistorial();
        this.cargarGiBorrador();
        if (!this.modoHistorial()) {
          // Solo conectar WS en modo activo
          this.conectarWS();
        }
      },
      error: (e) => {
        this.toast.fromHttpError(e, 'Error al cargar feature');
        this.cargando.set(false);
      },
    });
  }

  /** Redirige al componente correcto según el estado actual de la feature */
  private redirigirPorEstado(estado: string): void {
    if (estado === 'DIAGNOSTICANDO') {
      this.toast.info('Estado actualizado', 'La feature está en diagnóstico.');
      this.router.navigate(['/diagnostico', this.featureId]);
    } else {
      // BORRADOR u otros estados — volver al dashboard
      this.toast.info('Estado no coincide', `Esta feature está en estado "${estado}". Redirigiendo al dashboard.`);
      const f = this.feature();
      this.router.navigate(['/'], { queryParams: { proyecto: f?.proyecto_id } });
    }
  }

  /** Vuelve a la pantalla del estado actual (sale del modo historial) */
  volverAlEstadoActual(): void {
    const f = this.feature();
    if (!f) { this.router.navigate(['/']); return; }
    const estado = f.estado_flujo_feature;
    if (estado === 'DIAGNOSTICANDO') {
      this.router.navigate(['/diagnostico', this.featureId]);
    } else if (['ELICITANDO', 'ELICITACION_COMPLETADA', 'GI_BORRADOR'].includes(estado)) {
      // Mismo componente — quitar query param reactivamente
      this.router.navigate([], { relativeTo: this.route, queryParams: {} });
    } else if (['DEFINIENDO_REQ_TECNICOS', 'GI_FINAL_PENDIENTE', 'REQ_TECNICOS_APROBADOS'].includes(estado)) {
      this.router.navigate(['/definiendo', this.featureId]);
    } else if (['GENERANDO_HU', 'HU_APROBADAS', 'LISTA_PARA_DESARROLLO'].includes(estado)) {
      this.router.navigate(['/generando-hu', this.featureId]);
    } else {
      this.router.navigate(['/'], { queryParams: { proyecto: f.proyecto_id } });
    }
  }

  /** Hidrata el historial de mensajes desde el MCP al cargar la página */
  private cargarHistorial(): void {
    this.hitlSvc.getSesionHistorial(this.featureId).subscribe({
      next: ({ tandas }) => {
        // Siempre almacenamos el historial completo de tandas para la tab Sesión
        this.historialTandas.set(tandas);

        if (!tandas.length) {
          // Sin historial — cargar solo interrupt activo
          this.cargarInterruptActivo();
          return;
        }

        const msgs: MensajeChat[] = [];
        let totalPregs = 0;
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

          // ── Rehidratar aportes de workers ──────────────────────────────────
          const pwMap = (tanda['preguntas_por_worker'] ?? {}) as Record<string, unknown[]>;

          // Mensaje de sistema indicando inicio de ronda
          msgs.push({
            tipo: 'sistema',
            texto: `Ronda ${ronda} — workers analizando…`,
            timestamp: new Date(String(tanda['creada_en'] ?? '')),
          });

          // Una WorkerCard por subagente — usa aportes_workers si está disponible
          for (const [worker, pArr] of Object.entries(pwMap)) {
            const pregsWorker = (pArr as Array<Record<string, unknown>>).map((p) => ({
              id: String(p['id'] ?? ''),
              texto: String(p['texto'] ?? ''),
              worker,
              itemAbierto: String(p['itemAbierto'] ?? ''),
            }));
            totalPregs += pregsWorker.length;

            // Buscar el aporte persistido de este worker para obtener su analisis real
            const workerAporte = workerAportes.find(
              (a) => String(a['subagente'] ?? '').toLowerCase() === worker.toLowerCase()
            );
            const analisis = workerAporte
              ? String(workerAporte['analisis'] ?? (pregsWorker[0]?.itemAbierto || `Ronda ${ronda}`))
              : (pregsWorker[0]?.itemAbierto || `Ronda ${ronda}`);

            const card: WorkerCard = {
              subagente: worker,
              analisis,
              preguntasGeneradas: pregsWorker,
              itemsNuevos: workerAporte ? toArr(workerAporte['itemsNuevos']) : [],
              itemsCerrados: workerAporte ? toArr(workerAporte['itemsCerrados']) : [],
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

            const criticoCard: WorkerCard = {
              subagente: 'SUB_CRITICO',
              analisis: analisis || (itemsAbiertos.length
                ? `${itemsAbiertos.length} ítem(s) pendiente(s) de cubrir.`
                : 'Evaluación completada.'),
              preguntasGeneradas: preguntasSubCritico.map((p) => ({
                id: String(p['id'] ?? ''),
                texto: String(p['texto'] ?? ''),
                worker: String(p['worker'] ?? 'SUB_CRITICO'),
                itemAbierto: String(p['itemAbierto'] ?? ''),
              })),
              itemsAbiertos,
              itemsCerrados,
              completitudTotal: completitud,
            };
            msgs.push({
              tipo: 'critico',
              subagente: 'SUB_CRITICO',
              workerCard: criticoCard,
              timestamp: new Date(String(tanda['creada_en'] ?? '')),
            });
          }

          // ── Tanda consolidada (interrupt card) ─────────────────────────────
          const pregsObj = Object.entries(pwMap).flatMap(([worker, pArr]) =>
            (pArr as Array<Record<string, unknown>>).map((p) => ({
              id: String(p['id'] ?? ''),
              texto: String(p['texto'] ?? ''),
              worker,
            }))
          );

          msgs.push({
            tipo: 'tanda',
            subagente: 'Orquestador — Grafo 1',
            tandaCard: {
              numero: ronda,
              fase: respuesta
                ? `Tanda #${ronda} · respondida`
                : `Tanda #${ronda} · esperando respuesta PO`,
              preguntas: pregsObj,
            },
            timestamp: new Date(String(tanda['creada_en'] ?? '')),
          });

          if (respuesta) {
            // respuesta_leer devuelve { respuestas: {pregunta_id: texto}, respondida_en }
            // El PO responde en texto libre mapeado contra cada pregunta — tomamos el primer valor.
            const respuestasDict = (respuesta as Record<string,unknown>)['respuestas'];
            let texto = '';
            if (respuestasDict && typeof respuestasDict === 'object') {
              texto = Object.values(respuestasDict as Record<string,unknown>)[0] as string ?? '';
            }
            // Compatibilidad con campo legacy 'respuesta' o 'contenido'
            if (!texto) {
              texto = String(
                (respuesta as Record<string,unknown>)['respuesta'] ??
                (respuesta as Record<string,unknown>)['contenido'] ?? ''
              );
            }
            if (texto) {
              msgs.push({
                tipo: 'po',
                texto,
                timestamp: new Date(String(
                  (respuesta as Record<string,unknown>)['respondida_en'] ??
                  (respuesta as Record<string,unknown>)['creada_en'] ?? ''
                )),
              });
            }
          }
        }

        this.mensajes.set(msgs);
        this.totalRondas.set(maxRonda);
        this.totalPreguntas.set(totalPregs);

        // Cargar interrupt activo DESPUÉS de hidratar historial,
        // pasando los tanda_ids ya representados para dedup
        this.cargarInterruptActivo(tandaIdsHidratadas);
      },
      error: (e) => {
        if (e) this.toast.fromHttpError(e, 'Error al cargar historial');
        this.cargarInterruptActivo();
      },
    });
  }

  private cargarInterruptActivo(tandaIdsHidratadas?: Set<string>): void {
    this.hitlSvc.getInterruptActivoGrafo1(this.featureId).subscribe({
      next: (interrupt) => {
        if (interrupt?.estado === 'ESPERANDO_RESPUESTA') {
          // Dedup: si el interrupt pertenece a una tanda ya hidratada,
          // solo registrar el interrupt (para que el PO pueda responder)
          // sin añadir un nuevo mensaje de tanda al chat.
          const payload = (interrupt.payload ?? {}) as Record<string, unknown>;
          const tandaId = String(payload['tanda_id'] ?? '');
          const yaHidratada = tandaIdsHidratadas?.has(tandaId) ?? false;
          this.recibirInterrupt(interrupt, undefined, undefined, yaHidratada);
        }
      },
      error: () => {},
    });
  }

  private cargarGiBorrador(): void {
    // El API backend expone GET /features/{id}/gi-borrador
    this.featureSvc.getGiBorrador(this.featureId).subscribe({
      next: (gi) => { if (gi) this.giBorrador.set(gi); },
      error: () => {},
    });
  }

  // ── WebSocket ──────────────────────────────────────────────────────────────

  private conectarWS(): void {
    this.wsSub = this.wsSvc.connect(this.featureId, environment.grafo1Url).subscribe({
      next: (msg) => this.procesarMensajeWS(msg as Record<string, unknown>),
    });
  }

  private procesarMensajeWS(msg: Record<string, unknown>): void {
    const tipoEvento = msg['tipo_evento'] as string;
    const payload = (msg['payload'] ?? {}) as Record<string, unknown>;

    switch (tipoEvento) {

      // ── Plan de activación (inicio del grafo 1) ───────────────────────────
      case 'PLAN_ACTIVACION_LISTO': {
        const workers = toArr(payload['workers_activos']);
        const workersStr = workers.length
          ? `${workers.length} workers activados: ${workers.join(', ')}.`
          : 'Workers activándose...';
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: `Sesión iniciada. ${workersStr}`,
          timestamp: new Date(),
        }]);
        break;
      }

      // ── Mensaje de un worker ──────────────────────────────────────────────
      case 'WORKER_APORTE': {
        const sub = String(payload['subagente'] ?? 'Worker');
        const analisis = String(payload['analisis'] ?? payload['contenido'] ?? payload['mensaje'] ?? '');
        const preguntasRaw = payload['preguntasGeneradas'] ?? payload['preguntas'] ?? [];
        const preguntas = Array.isArray(preguntasRaw)
          ? preguntasRaw.map((p: unknown) => {
              if (p && typeof p === 'object') {
                const r = p as Record<string, unknown>;
                return { id: String(r['id'] ?? ''), texto: String(r['texto'] ?? ''), worker: String(r['worker'] ?? sub), itemAbierto: String(r['itemAbierto'] ?? '') };
              }
              return { id: '', texto: String(p), worker: sub, itemAbierto: '' };
            })
          : [];
        const isCritico = sub.toLowerCase().includes('critico') || sub.toLowerCase().includes('crítico');
        const card: WorkerCard = {
          subagente: sub,
          analisis,
          preguntasGeneradas: preguntas,
          itemsNuevos: toArr(payload['itemsNuevos']),
          itemsCerrados: toArr(payload['itemsCerrados']),
          itemsAbiertos: isCritico ? toArr(payload['itemsAbiertos']) : undefined,
          completitudTotal: isCritico ? Boolean(payload['completitudTotal']) : undefined,
        };
        this.mensajes.update((l) => [...l, {
          tipo: isCritico ? 'critico' : 'worker',
          subagente: sub,
          workerCard: card,
          timestamp: new Date(),
        }]);
        // Marcar el subagente como activo en el grid de chips
        this.subagentesActivos.update((s) => {
          const next = new Set(s);
          next.add(agentKeyPor(sub));
          return next;
        });
        break;
      }

      // ── Sub Crítico evaluation ────────────────────────────────────────────
      case 'SUB_CRITICO_EVALUACION': {
        const resumen = String(payload['resumen'] ?? payload['evaluacion'] ?? '');
        const abiertas = payload['items_abiertos'] as unknown[];
        const texto = resumen || (abiertas?.length
          ? `${abiertas.length} ítems pendientes de cubrir.`
          : 'Evaluación completada.');
        this.mensajes.update((l) => [...l, {
          tipo: 'critico',
          subagente: 'Sub Crítico',
          texto,
          timestamp: new Date(),
        }]);
        break;
      }

      // ── Tanda de preguntas HITL ───────────────────────────────────────────
      case 'INTERRUPT_HITL': {
        const interruptId = payload['interrupt_id'] as string | undefined;
        const numero = Number(payload['numero_tanda'] ?? payload['ronda'] ?? 1);
        const preguntas = toArr(payload['preguntas']);
        if (interruptId) {
          this.cargarInterruptPorId(interruptId, numero, preguntas);
        }
        this.toast.info('Nueva pregunta disponible', 'El agente requiere tu respuesta.');
        break;
      }

      // ── GI Borrador listo — interrupt de revisión del PO (S4) ──────────────
      case 'GI_BORRADOR_LISTO': {
        const giId = payload['gi_artefacto_id'] as string | undefined;
        if (giId) this.giArtefactoId.set(giId);
        const interruptId = payload['interrupt_id'] as string | undefined;
        if (interruptId) {
          // Cargar el interrupt para que confirmarCierre() lo use
          this.hitlSvc.getInterruptActivoGrafo1(this.featureId).subscribe({
            next: (i) => { if (i) this.interrupt.set(i); },
      error: (e) => {
        this.toast.fromHttpError(e, 'Error al cargar GI borrador');
      },
          });
        }
        const rondas = Number(payload['rondas_completadas'] ?? 0);
        if (rondas) this.totalRondas.set(rondas);
        // Mostrar action zone S4
        this.sesionCerrada.set(true);
        // Cargar el GI en el panel derecho
        this.cargarGiBorrador();
        // Mensaje del Sub Crítico (fiel al mockup S4)
        this.mensajes.update((l) => [...l, {
          tipo: 'critico' as const,
          subagente: 'Sub Crítico',
          texto: `He revisado el contenido acumulado de las ${rondas || 'todas las'} rondas. Todos los ítems están cerrados. El Borrador ha sido consolidado. Puede confirmar el cierre para avanzar a la Definición Técnica.`,
          timestamp: new Date(),
        }]);
        if (!this.panelAbierto() || this.vistaPanel() !== 'gi') {
          this.badgeGI.set(true);
        } else {
          this.vistaPanel.set('gi');
          this.panelAbierto.set(true);
        }
        this.toast.success('GI Borrador listo', 'Revisa el borrador del GI antes de confirmar el cierre.');
        break;
      }

      // ── GI Borrador actualizado ───────────────────────────────────────────
      case 'GI_BORRADOR_ACTUALIZADO': {
        const gi = payload['gi_borrador'] as GiBorrador | undefined;
        if (gi) {
          this.giBorrador.set(gi);
          if (!this.panelAbierto() || this.vistaPanel() !== 'gi') {
            this.badgeGI.set(true);
          } else {
            this.vistaPanel.set('gi');
            this.panelAbierto.set(true);
          }
        }
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: `GI Borrador actualizado — ${gi?.estado === 'BORRADOR' ? 'completo' : 'en construcción'}.`,
          timestamp: new Date(),
        }]);
        this.toast.info('GI Borrador actualizado', '');
        break;
      }

      // ── Ronda completada ──────────────────────────────────────────────────
      case 'RONDA_COMPLETADA': {
        const ronda = Number(payload['ronda'] ?? 0);
        this.totalRondas.set(ronda);
        // Resetear chips activos al completar la ronda
        this.subagentesActivos.set(new Set());
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: `Ronda ${ronda} completada.`,
          timestamp: new Date(),
        }]);
        break;
      }

      // ── Respuesta del PO procesada ────────────────────────────────────────
      case 'RESPUESTA_PO_RECIBIDA': {
        const resumen = String(payload['resumen'] ?? '');
        if (resumen) {
          this.mensajes.update((l) => [...l, {
            tipo: 'sistema',
            texto: `✓ Respuesta procesada: ${resumen}`,
            timestamp: new Date(),
          }]);
        }
        break;
      }

      // ── Cierre confirmado (Sub Crítico propone cerrar) ────────────────────
      case 'CIERRE_CONFIRMADO': {
        this.interrupt.set(null);
        this.sesionCerrada.set(true);
        const gi = payload['gi_borrador'] as GiBorrador | undefined;
        if (gi) this.giBorrador.set(gi);
        const rondas = Number(payload['total_rondas'] ?? this.totalRondas());
        const preguntas = Number(payload['total_preguntas'] ?? this.totalPreguntas());
        this.totalRondas.set(rondas);
        this.totalPreguntas.set(preguntas);
        this.mensajes.update((l) => [...l, {
          tipo: 'critico',
          subagente: 'Sub Crítico',
          texto: 'He revisado el contenido acumulado. Todos los ítems están cerrados. Propongo cerrar la sesión de elicitación.',
          timestamp: new Date(),
        }]);
        // Recargar feature para obtener estado actualizado
        this.featureSvc.obtener(this.featureId).subscribe((f) => this.feature.set(f));
        this.toast.success('Cierre confirmado', 'El agente ha procesado el cierre de la sesión.');
        break;
      }

      // ── Grafo completado (señal final del grafo 1) ────────────────────────
      case 'GRAFO_COMPLETADO': {
        this.interrupt.set(null);
        this.sesionCerrada.set(true);
        const giId = payload['gi_artefacto_id'] as string | undefined;
        if (giId) this.giArtefactoId.set(giId);
        // Contar rondas y preguntas desde el historial acumulado
        const rondas = Number(payload['total_rondas'] ?? this.totalRondas());
        const pregs  = Number(payload['total_preguntas'] ?? this.totalPreguntas());
        if (rondas) this.totalRondas.set(rondas);
        if (pregs)  this.totalPreguntas.set(pregs);
        // Mensaje del Sub Crítico declarando completitud (fiel al mockup S4)
        this.mensajes.update((l) => [...l, {
          tipo: 'critico' as const,
          subagente: 'Sub Crítico',
          texto: 'He revisado el contenido acumulado de las rondas. Todos los ítems están cerrados: flujos funcionales ✓, criterios UX ✓, atributos de datos ✓, impacto en módulos ✓, regulación aplicable ✓, coherencia de producto ✓, dependencias externas ✓. El Borrador ha sido consolidado. Propongo cerrar la sesión de elicitación.',
          timestamp: new Date(),
        }]);
        // Cargar el GI generado para mostrarlo en el panel derecho
        this.cargarGiBorrador();
        this.featureSvc.obtener(this.featureId).subscribe((f) => this.feature.set(f));
        this.toast.success('Elicitación completada', 'El GI Borrador está listo para revisión.');
        break;
      }

      // ── Error del grafo ────────────────────────────────────────────────────
      case 'GRAFO_ERROR': {
        const error = payload['error'] as string | undefined;
        this.mensajes.update((l) => [...l, {
          tipo: 'sistema',
          texto: `✗ Error en el agente: ${error ?? 'sin detalle'}`,
          timestamp: new Date(),
        }]);
        this.toast.error('Error en el agente', error ?? 'sin detalle');
        break;
      }
    }
  }

  private cargarInterruptPorId(interruptId: string, numero: number, preguntasWs: string[]): void {
    this.hitlSvc.getInterruptActivoGrafo1(this.featureId).subscribe({
      next: (interrupt) => {
        if (interrupt?.estado === 'ESPERANDO_RESPUESTA') {
          this.recibirInterrupt(interrupt, numero, preguntasWs);
        }
      },
      error: () => {
        // Fallback con datos del WS
        const fakeInterrupt: InterruptHITL = {
          id: interruptId,
          feature_id: this.featureId,
          tipo: 'TANDA_PREGUNTAS',
          payload: { preguntas: preguntasWs, numero_tanda: numero },
          estado: 'ESPERANDO_RESPUESTA',
          creado_en: new Date().toISOString(),
        };
        this.recibirInterrupt(fakeInterrupt, numero, preguntasWs);
      },
    });
  }

  private recibirInterrupt(interrupt: InterruptHITL, numero?: number, _preguntasOverride?: string[], yaHidratada = false): void {
    if (this.interrupt()?.id === interrupt.id) return;
    this.interrupt.set(interrupt);

    const payload = interrupt.payload as Record<string, unknown>;

    // Si el interrupt tiene gi_artefacto_id → es revisión de GI (S4), no tanda de preguntas
    const giId = payload['gi_artefacto_id'] as string | undefined;
    if (giId || interrupt.tipo === 'GI_BORRADOR_REVISION') {
      if (giId) this.giArtefactoId.set(giId);
      const rondas = Number(payload['rondas_completadas'] ?? 0);
      if (rondas) this.totalRondas.set(rondas);
      this.sesionCerrada.set(true);
      this.cargarGiBorrador();
      this.mensajes.update((l) => [...l, {
        tipo: 'critico' as const,
        subagente: 'Sub Crítico',
        texto: `He revisado el contenido acumulado de las ${rondas || 'todas las'} rondas. Todos los ítems están cerrados. El Borrador ha sido consolidado. Puede confirmar el cierre para avanzar a la Definición Técnica.`,
        timestamp: new Date(),
      }]);
      if (!this.panelAbierto() || this.vistaPanel() !== 'gi') {
        this.badgeGI.set(true);
      } else {
        this.vistaPanel.set('gi');
        this.panelAbierto.set(true);
      }
      return;
    }

    // Si la tanda ya fue hidratada desde el historial, solo registrar el interrupt
    // sin añadir duplicado al chat — el PO verá el input de respuesta al pie.
    if (yaHidratada) return;

    const preguntas = toPreguntasObj(payload['preguntas'] ?? payload['items']);
    const numTanda = numero ?? Number(payload['numero_tanda'] ?? payload['ronda'] ?? 1);
    this.totalPreguntas.update((n) => n + preguntas.length);

    this.mensajes.update((l) => [...l, {
      tipo: 'tanda' as const,
      subagente: 'Orquestador — Grafo 1',
      tandaCard: {
        numero: numTanda,
        fase: `Tanda #${numTanda} · esperando respuesta PO`,
        preguntas,
      },
      timestamp: new Date(),
    }]);
  }

  // ── Acciones HITL ──────────────────────────────────────────────────────────

  /** Enviar respuesta a la tanda de preguntas */
  enviarRespuesta(): void {
    const interrupt = this.interrupt();
    const texto = this.respuestaTexto().trim();
    if (!interrupt || !texto) return;
    this.respondiendo.set(true);
    this.hitlSvc.responderGrafo1(this.featureId, {
      interrupt_id: interrupt.id,
      tipo: 'RESPUESTA_TANDA',
      payload: { respuesta: texto },
    }).subscribe({
      next: () => {
        this.mensajes.update((l) => [...l, {
          tipo: 'po', texto, timestamp: new Date(),
        }]);
        this.toast.info('Respuesta enviada', 'El agente procesará tu respuesta.');
        this.interrupt.set(null);
        this.respuestaTexto.set('');
        this.respondiendo.set(false);
      },
        error: (e) => {
          this.toast.error('Error al responder tanda', e?.error?.detail ?? e?.message);
          this.respondiendo.set(false);
        },
    });
  }

  /** Confirmar cierre de elicitación — S4 */
  confirmarCierre(): void {
    if (!this.todosCheckeados()) return;
    const estadoActual = this.feature()?.estado_flujo_feature;

    // Si ya está en GI_BORRADOR (o posterior), no hay nada que hacer
    if (!estadoActual || estadoActual === 'GI_BORRADOR') return;

    this.respondiendo.set(true);
    const interrupt = this.interrupt();

    if (estadoActual === 'ELICITACION_COMPLETADA') {
      // La feature ya pasó por ELICITACION_COMPLETADA — avanzar directamente a GI_BORRADOR
      const giId = this.giArtefactoId();
      this.featureSvc.transicionarEstado(this.featureId, {
        estado_flujo_feature: 'GI_BORRADOR',
        ...(giId ? { gi_artefacto_id: giId } : {}),
      }).subscribe({
        next: (f) => {
          this.feature.set(f);
          this.postConfirmarCierre();
        },
        error: (e) => {
          this.toast.error('Error al transicionar estado', e?.error?.detail ?? e?.message);
          this.respondiendo.set(false);
        },
      });
    } else if (interrupt?.estado === 'ESPERANDO_RESPUESTA') {
      // Hay un interrupt activo de cierre — responder con CONFIRMAR_CIERRE
      this.hitlSvc.responderGrafo1(this.featureId, {
        interrupt_id: interrupt.id,
        tipo: 'CONFIRMAR_CIERRE',
        payload: {},
      }).subscribe({
        next: () => this.postConfirmarCierre(),
        error: (e) => {
          this.toast.error('Error al confirmar cierre', e?.error?.detail ?? e?.message);
          this.respondiendo.set(false);
        },
      });
    } else {
      // Estado ELICITANDO sin interrupt activo — hacer PATCH a ELICITACION_COMPLETADA
      // (el backend avanza automáticamente a GI_BORRADOR si gi_artefacto_id está presente)
      const giId = this.giArtefactoId();
      this.featureSvc.transicionarEstado(this.featureId, {
        estado_flujo_feature: 'ELICITACION_COMPLETADA',
        ...(giId ? { gi_artefacto_id: giId } : {}),
      }).subscribe({
        next: (f) => {
          this.feature.set(f);
          this.postConfirmarCierre();
        },
        error: (e) => {
          this.toast.error('Error al transicionar estado', e?.error?.detail ?? e?.message);
          this.respondiendo.set(false);
        },
      });
    }
  }

  private postConfirmarCierre(): void {
    this.respondiendo.set(false);

    // Actualizar el estado local de inmediato para que el template
    // oculte los bloques de confirmación y checklist sin esperar al refresh HTTP.
    this.feature.update((f) => f ? { ...f, estado_flujo_feature: 'GI_BORRADOR' } : f);
    // Limpiar el interrupt activo para que no reaparezca el botón de confirmación.
    this.interrupt.set(null);

    this.mensajes.update((l) => [...l, {
      tipo: 'po',
      texto: 'Confirmo el cierre.',
      timestamp: new Date(),
    }]);
    this.mensajes.update((l) => [...l, {
      tipo: 'sistema',
      texto: '✓ Sesión cerrada. El estado avanza a GI_BORRADOR.',
      timestamp: new Date(),
    }]);
    this.toast.success('Sesión cerrada', 'El estado avanza a GI Borrador.');
    // Refrescar feature desde el servidor para sincronizar otros campos (gi_artefacto_id, etc.)
    this.featureSvc.obtener(this.featureId).subscribe((f) => this.feature.set(f));

    // Redirigir al dashboard principal para que el PO vea el estado actualizado
    setTimeout(() => {
      const f = this.feature();
      this.router.navigate(['/'], { queryParams: { proyecto: f?.proyecto_id } });
    }, 2000);
  }

  toggleChecklist(i: number): void {
    this.checklist.update((arr) => {
      const next = [...arr];
      next[i] = !next[i];
      return next;
    });
  }

  volver(): void {
    const f = this.feature();
    this.router.navigate(['/'], { queryParams: { proyecto: f?.proyecto_id } });
  }

  // ── Computeds & getters ────────────────────────────────────────────────────

  todosCheckeados = computed(() => this.checklist().every(Boolean));

  get tieneInterruptActivo(): boolean {
    return !!this.interrupt() && this.interrupt()?.estado === 'ESPERANDO_RESPUESTA';
  }

  get esInterruptCierre(): boolean {
    return this.interrupt()?.tipo === 'GI_BORRADOR_REVISION';
  }

  chipClase(subagente: string): string {
    return chipClasePor(subagente);
  }

  chipFamilia(subagente: string): string {
    return chipFamiliaPor(subagente);
  }

  /** Nombre visible del subagente (sin jerga técnica) */
  nombreSubagente(raw: string): string {
    return nombreSubagentePor(raw);
  }

  /** Clase CSS de bubble según el subagente */
  bubbleAgentClase(subagente: string): string {
    return bubbleAgentClasePor(subagente);
  }

  /** Retorna los worker entries de preguntas_por_worker para iterar en el template */
  ppwEntries(tanda: Record<string, unknown>): Array<{ key: string; preguntas: any[] }> {
    const ppw = tanda['preguntas_por_worker'];
    if (!ppw || typeof ppw !== 'object') return [];
    return Object.entries(ppw as Record<string, any[]>).map(([key, preguntas]) => ({ key, preguntas: preguntas ?? [] }));
  }

  /** Retorna los respuesta entries para iterar en el template */
  respuestasEntries(respuesta: Record<string, unknown> | null): Array<{ key: string; valor: string }> {
    if (!respuesta) return [];
    const resp = respuesta['respuestas'];
    if (!resp || typeof resp !== 'object') return [];
    const seen = new Set<string>();
    const entries: Array<{ key: string; valor: string }> = [];
    for (const [key, valor] of Object.entries(resp as Record<string, string>)) {
      const v = String(valor ?? '').trim();
      if (v && !seen.has(v)) { seen.add(v); entries.push({ key, valor: v }); }
    }
    return entries;
  }

  moscowClass(moscow: string): string {
    switch (moscow) {
      case 'MUST':   return 'moscow-must';
      case 'SHOULD': return 'moscow-should';
      case 'COULD':  return 'moscow-could';
      case 'WONT':   return 'moscow-wont';
      default:       return 'moscow-other';
    }
  }

  impactoClass(impacto: string): string {
    const i = impacto?.toUpperCase();
    if (i === 'ALTO')  return 'ci-tag-red';
    if (i === 'MEDIO') return 'ci-tag-amber';
    return 'ci-tag-blue';
  }

  tipoRnClass(tipo: string): string {
    if (tipo === 'RESTRICCION') return 'ci-tag-red';
    if (tipo === 'PROCESO')     return 'ci-tag-blue';
    if (tipo === 'DISPARADOR')  return 'ci-tag-amber';
    return 'ci-tag-slate';
  }

  mensajesFiltrados = computed(() => {
    const filtro = this.filtroWorker();
    if (filtro === 'todos') return this.mensajes();
    return this.mensajes().filter((m) =>
      m.tipo === 'sistema' ||
      m.tipo === 'tanda' ||
      m.tipo === 'po' ||
      (m.subagente?.toLowerCase().includes(filtro.toLowerCase()))
    );
  });

  /** GI parseado para render en el panel derecho */
  giParsed = computed(() => {
    const gi = this.giBorrador();
    if (!gi) return null;
    return gi;
  });

  /** Contenido rico del GI (Grafo 1 nuevo formato) */
  giContenido = computed(() => {
    const gi = this.giBorrador();
    if (!gi) return null;
    // El backend puede envolver el contenido en gi.contenido
    return (gi as any).contenido ?? gi as any;
  });

  /** Porcentaje de completitud del GI */
  giProgreso = computed(() => {
    const c = this.giContenido();
    if (!c) return 0;
    const secciones = [
      !!(c.alcanceMVP || c.evaluacionAlcance),
      !!(c.casosDeUso?.length),
      !!(c.reglasNegocio?.length || c.criteriosAceptacionPreliminares?.length),
      !!(c.entidadesDatos?.length || c.requisitosLegales?.length),
    ];
    return Math.round((secciones.filter(Boolean).length / secciones.length) * 100);
  });
}
