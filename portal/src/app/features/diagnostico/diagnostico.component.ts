import { Component, OnInit, OnDestroy, signal, computed, ViewChild, ElementRef, effect, inject, HostListener } from '@angular/core';
import { CommonModule, JsonPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { Subscription } from 'rxjs';
import { AutoResizeDirective } from '../../shared/directives/auto-resize.directive';
import { FeatureService } from '../../core/services/feature.service';
import { HitlService } from '../../core/services/hitl.service';
import { WebSocketService, WS_RECONECTADO } from '../../core/services/websocket.service';
import { ToastService } from '../../core/services/toast.service';
import { EpicoDecomposerService } from '../../core/services/epico-decomposer.service';
import { ThemeService } from '../../core/services/theme.service';
import { ProyectoService } from '../../core/services/proyecto.service';
import { UsuarioService } from '../../core/services/usuario.service';
import { AuthService } from '../../core/services/auth.service';
import { environment } from '../../../environments/environment';
import { FeatureShellComponent } from '../../shared/feature-shell/feature-shell.component';
import { LoadingScreenComponent } from '../../shared/loading-screen/loading-screen.component';
import {
  Feature,
  InterruptHITL,
  ArtefactoMemoria,
  STEPS,
  Proyecto,
  Usuario,
  BSS_ROLE_LABELS,
  BssRole,
} from '../../core/models/domain';

// ── Interfaces de chat ────────────────────────────────────────────────────────

interface MensajeChat {
  tipo: 'agente' | 'po' | 'sistema';
  subagente?: string;
  texto?: string;
  diagCard?: DiagCard;
  fase1Card?: Fase1Card;
  interruptCard?: InterruptCard;
  timestamp: Date;
}

// ── Tipos de render estructurado — fiel al pen ────────────────────────────────

export interface DiagCard {
  info_presente: string[];
  vacios: string[];        // fill: #fde68a / #fbbf24
  supuestos: string[];     // fill: #fca5a5 / #f87171
  contradicciones?: string[];
}

export interface Fase1Card {
  resumen: string;   // contenido del bloque de comprensión
}

export interface InterruptCard {
  fase: string;             // "Fase 1 · esperando confirmación PO"
  preguntas: string[];      // lista de preguntas del interrupt
}

// ── Helpers de parse ──────────────────────────────────────────────────────────

function toArr(val: unknown): string[] {
  if (Array.isArray(val)) return val.map(String);
  if (typeof val === 'string' && val.trim()) return [val];
  return [];
}

function parseDiagnostico(payload: Record<string, unknown>): DiagCard {
  // Backend real: SE_DIAG — campos reales del grafo 0
  // vaciosDetectados: { area: string, descripcion: string }[]
  const vaciosRaw = Array.isArray(payload['vaciosDetectados']) ? payload['vaciosDetectados'] : [];
  const vacios = (vaciosRaw as Array<Record<string, string>>).map(
    (v) => v['area'] && v['descripcion'] ? `${v['area']}: ${v['descripcion']}` : (v['descripcion'] ?? v['area'] ?? String(v))
  );

  // supuestosImplicitos: { supuesto: string, riesgo: string }[]
  const supuestosRaw = Array.isArray(payload['supuestosImplicitos']) ? payload['supuestosImplicitos'] : [];
  const supuestos = (supuestosRaw as Array<Record<string, string>>).map(
    (s) => s['supuesto'] && s['riesgo'] ? `${s['supuesto']} (riesgo: ${s['riesgo']})` : (s['supuesto'] ?? String(s))
  );

  // contradiccionesDetectadas: string[] o { descripcion }[]
  const contraRaw = Array.isArray(payload['contradiccionesDetectadas']) ? payload['contradiccionesDetectadas'] : [];
  const contradicciones = contraRaw.map((c) =>
    typeof c === 'string' ? c : ((c as Record<string, string>)['descripcion'] ?? String(c))
  );

  // info_presente: se deriva de evaluacionAlcance.justificacion si existe
  const alcance = payload['evaluacionAlcance'] as Record<string, string> | undefined;
  const info_presente = alcance?.['justificacion'] ? [alcance['justificacion']] : [];

  return { info_presente, vacios, supuestos, contradicciones };
}

function parseComprension(payload: Record<string, unknown>): Fase1Card {
  const resumen = payload['resumen'] ?? payload['descripcion'] ?? payload['contenido'];
  const objetivos = toArr(payload['objetivos']);
  const alcance = payload['alcance'];

  const partes: string[] = [];
  if (resumen) partes.push(String(resumen));
  if (objetivos.length) partes.push('Objetivos: ' + objetivos.join('; '));
  if (alcance) partes.push('Alcance: ' + String(alcance));
  return { resumen: partes.join('\n') || JSON.stringify(payload, null, 2) };
}

// ── Componente ────────────────────────────────────────────────────────────────

@Component({
  selector: 'app-diagnostico',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterModule, JsonPipe, FeatureShellComponent, LoadingScreenComponent, AutoResizeDirective],
  templateUrl: './diagnostico.component.html',
  styleUrl: './diagnostico.component.css',
})
export class DiagnosticoComponent implements OnInit, OnDestroy {
  readonly themeSvc = inject(ThemeService);
  private readonly authSvc = inject(AuthService);

  readonly nombreUsuario   = this.authSvc.session;
  readonly activeRoleLabel = computed(() => {
    const role = this.authSvc.activeRole();
    return BSS_ROLE_LABELS[role as BssRole] ?? role ?? 'Usuario';
  });

  @ViewChild('chatEl') chatEl!: ElementRef<HTMLDivElement>;
  @ViewChild('chatInputEl') chatInputEl?: ElementRef<HTMLTextAreaElement>;

  feature = signal<Feature | null>(null);
  interrupt = signal<InterruptHITL | null>(null);
  diagnostico = signal<ArtefactoMemoria | null>(null);
  comprension = signal<ArtefactoMemoria | null>(null);

  mensajes = signal<MensajeChat[]>([]);
  cargando = signal(true);
  respondiendo = signal(false);
  // true entre "Confirmar diagnóstico" y la llegada de COMPRENSION_LISTA
  esperandoComprension = signal(false);

  // Corrección inline en el inputBox del pen
  correccionTexto = signal('');
  modoCorreccion = signal(false);   // true → muestra textarea expandida

  // Paneles laterales colapsables
  panelDerAbierto = signal(true);   // abierto por defecto
  vistaPanel      = signal<'idea' | 'artefacto' | 'comprension'>('idea');

  // Computed: controla visibilidad de tabs hasta que llegue el artefacto
  hayArtefacto  = computed(() => this.diagnostico() !== null);
  hayComprension = computed(() => this.comprension() !== null);

  // Ancho del panel (resize con mouse)
  readonly PANEL_WIDTH_IDEA      = 420;
  readonly PANEL_WIDTH_ARTEFACTO = 420;
  readonly PANEL_MIN_WIDTH       = 200;
  readonly PANEL_MAX_WIDTH       = 640;
  panelWidth = signal(this.PANEL_WIDTH_ARTEFACTO);

  private resizing = false;
  private resizeStartX = 0;
  private resizeStartW = 0;

  // Badge de notificación en el toggle Artefacto cuando el panel está cerrado
  badgeArtefacto   = signal(false);
  badgeComprension = signal(false);

  // Fase del grafo (para phaseIndicator)
  faseActiva = signal<'fase0' | 'fase1'>('fase0');

  // Modo historial — true cuando se navega desde el stepper de un estado posterior
  modoHistorial = signal(false);

  // Resolución de nombres para el panel "Idea Original"
  proyectoNombre = signal<string>('');
  ltNombre       = signal<string>('Sin asignar');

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
    private proyectoSvc: ProyectoService,
    private usuarioSvc: UsuarioService,
    private epicoDecomposer: EpicoDecomposerService,
  ) {
    // Auto-scroll al fondo cada vez que llegan mensajes nuevos
    effect(() => {
      this.mensajes(); // suscripción reactiva
      setTimeout(() => {
        if (this.chatEl?.nativeElement) {
          this.chatEl.nativeElement.scrollTop = this.chatEl.nativeElement.scrollHeight;
        }
      }, 50);
    });
  }

  // ── Paneles laterales ─────────────────────────────────────────────────────

  /**
   * Alterna entre vistas del panel lateral.
   * - Panel colapsado → expande y activa la vista
   * - Panel expandido + misma vista → colapsa
   * - Panel expandido + vista distinta → solo cambia la vista
   */
  toggleVista(vista: 'idea' | 'artefacto' | 'comprension'): void {
    if (!this.panelDerAbierto()) {
      // Colapsado → expandir con la vista solicitada
      this.vistaPanel.set(vista);
      this.panelDerAbierto.set(true);
      this.panelWidth.set(this.PANEL_WIDTH_ARTEFACTO);
    } else if (this.vistaPanel() === vista) {
      // Expandido + misma vista → colapsar
      this.panelDerAbierto.set(false);
    } else {
      // Expandido + vista distinta → solo cambiar vista
      this.vistaPanel.set(vista);
      this.panelWidth.set(this.PANEL_WIDTH_ARTEFACTO);
    }
    if (vista === 'artefacto')    this.badgeArtefacto.set(false);
    if (vista === 'comprension')  this.badgeComprension.set(false);
  }

  // ── Resize del panel ──────────────────────────────────────────────────────

  onResizeStart(event: MouseEvent): void {
    this.resizing = true;
    this.resizeStartX = event.clientX;
    this.resizeStartW = this.panelWidth();
    event.preventDefault();
  }

  @HostListener('document:mousemove', ['$event'])
  onResizeMove(event: MouseEvent): void {
    if (!this.resizing) return;
    // Panel a la derecha: arrastrar el handle hacia la izquierda lo agranda
    const delta = this.resizeStartX - event.clientX;
    const newW = Math.min(this.PANEL_MAX_WIDTH, Math.max(this.PANEL_MIN_WIDTH, this.resizeStartW + delta));
    this.panelWidth.set(newW);
  }

  @HostListener('document:mouseup')
  onResizeEnd(): void {
    this.resizing = false;
  }

  // ── Keyboard shortcuts ────────────────────────────────────────────────────

  @HostListener('document:keydown', ['$event'])
  onKeyDown(event: KeyboardEvent): void {
    const tag = (event.target as HTMLElement).tagName;
    const isEditing = tag === 'TEXTAREA' || tag === 'INPUT';

    const metaOrCtrl = event.metaKey || event.ctrlKey;

    if (metaOrCtrl && event.key === '1') {
      event.preventDefault();
      this.toggleVista('idea');
      return;
    }
    if (metaOrCtrl && event.key === '2') {
      event.preventDefault();
      this.toggleVista('artefacto');
      return;
    }
    if (metaOrCtrl && event.key === '3') {
      event.preventDefault();
      if (this.faseActiva() === 'fase1') this.toggleVista('comprension');
      return;
    }
    if (metaOrCtrl && event.key === 'k') {
      event.preventDefault();
      this.chatInputEl?.nativeElement.focus();
      return;
    }
    if (event.key === 'Escape' && !isEditing) {
      if (this.panelDerAbierto()) { this.panelDerAbierto.set(false); return; }
    }
  }

  ngOnInit(): void {    this.featureId = this.route.snapshot.paramMap.get('id') ?? '';
    // Suscripción reactiva — Angular reutiliza la instancia en navegación mismo-componente
    this.queryParamSub = this.route.queryParamMap.subscribe(params => {
      const historial = params.get('historial') === 'true';
      const wasHistorial = this.modoHistorial();
      this.modoHistorial.set(historial);
      if (wasHistorial && !historial && this.feature()) {
        const estado = this.feature()!.estado_flujo_feature;
        if (estado === 'DIAGNOSTICANDO') {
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
        this.resolverNombresIdea(f);
        const estado = f.estado_flujo_feature;
        const estadoIndex = STEPS.find(s => s.estado === estado)?.index ?? -1;

        // Modo historial: la feature debe haber pasado por DIAGNOSTICANDO (index ≥ 1)
        // Modo normal: debe ser exactamente DIAGNOSTICANDO
        const esValido = this.modoHistorial()
          ? estadoIndex >= 1
          : estado === 'DIAGNOSTICANDO';

        if (!esValido) {
          this.cargando.set(false);
          if (this.modoHistorial()) {
            this.toast.error('No disponible', 'Esta feature no pasó por el estado de Diagnóstico.');
            this.router.navigate(['/']);
          } else {
            this.redirigirPorEstado(estado);
          }
          return;
        }

        this.cargando.set(false);
        this.cargarArtefactos();
        if (!this.modoHistorial()) {
          // Solo conectar WS e interrupt en modo activo
          this.cargarInterruptActivo();
          this.conectarWS();
        }
      },
      error: (e) => {
        this.toast.fromHttpError(e, 'Error al cargar feature');
        this.cargando.set(false);
      },
    });
  }

  /** Resuelve nombres de proyecto y LT para el panel "Idea Original" */
  private resolverNombresIdea(f: Feature): void {
    // Proyecto: fetch directo por ID
    this.proyectoSvc.obtener(f.proyecto_id).subscribe({
      next: (p) => this.proyectoNombre.set(p.nombre),
      error: () => this.proyectoNombre.set(f.proyecto_id),
    });
    // LT responsable: buscar en lista de usuarios
    if (f.lt_responsable_id) {
      this.usuarioSvc.listar().subscribe({
        next: (usuarios) => {
          const u = usuarios.find((x) => x.id === f.lt_responsable_id);
          this.ltNombre.set(u?.nombre ?? f.lt_responsable_id ?? 'Sin asignar');
        },
        error: () => this.ltNombre.set(f.lt_responsable_id ?? 'Sin asignar'),
      });
    } else {
      this.ltNombre.set('Sin asignar');
    }
  }

  /** Redirige al componente correcto según el estado actual de la feature */
  private redirigirPorEstado(estado: string): void {    const estadosElicitando = ['ELICITANDO', 'ELICITACION_COMPLETADA', 'GI_BORRADOR'];
    if (estadosElicitando.includes(estado)) {
      this.toast.info('Estado actualizado', 'La feature avanzó a la etapa de elicitación.');
      this.router.navigate(['/elicitando', this.featureId]);
    } else {
      // BORRADOR u otros estados futuros — volver al dashboard
      this.toast.info('Estado no coincide', `Esta feature está en estado "${estado}". Redirigiendo al dashboard.`);
      const f = this.feature();
      this.router.navigate(['/'], { queryParams: { proyecto: f?.proyecto_id } });
    }
  }

  private cargarInterruptActivo(): void {
    this.hitlSvc.getInterruptActivo(this.featureId).subscribe({
      next: (interrupt) => {
        if (interrupt?.estado === 'ESPERANDO_RESPUESTA') {
          this.recibirInterrupt(interrupt);
        }
      },
      error: (e) => {
        if (e) this.toast.fromHttpError(e, 'Error al cargar interrupt');
      },
    });
  }

  private cargarArtefactos(): void {
    this.featureSvc.getDiagnosticoHistorial(this.featureId).subscribe({
      next: ({ diagnosticos, comprensiones }) => {
        if (!diagnosticos.length) {
          // Si es sub-feature sin artefactos, relanzar Grafo 0 automáticamente
          // (puede que el Grafo 0 no haya corrido o haya fallado silenciosamente)
          const f = this.feature();
          if (f?.feature_padre_id && !this.modoHistorial()) {
            this.featureSvc.relanzarDiagnostico(this.featureId).subscribe({
              next: () => this.toast.info('Diagnóstico iniciado', 'El agente está analizando la sub-feature...'),
              error: () => { /* Ya está corriendo — ignorar */ },
            });
          }
          return;
        }

        const msgs: MensajeChat[] = [];

        // ── Reconstruir hilo de diagnósticos ────────────────────────────────
        diagnosticos.forEach((diag, i) => {
          const contenido = diag.contenido as Record<string, unknown>;
          const correccion = contenido['correccionesPO'] as string | undefined;
          const esUltimo = i === diagnosticos.length - 1;

          if (i === 0) {
            // Primera versión: mensaje inicial del agente
            msgs.push({
              tipo: 'agente',
              subagente: 'Orquestador — Grafo 0',
              texto: 'He analizado la idea. A continuación presento mi diagnóstico inicial.',
              timestamp: new Date(diag.creado_en ?? Date.now()),
            });
          }

          // DiagCard de esta versión
          msgs.push({
            tipo: 'agente',
            subagente: 'Orquestador — Grafo 0',
            diagCard: parseDiagnostico(contenido),
            timestamp: new Date(diag.creado_en ?? Date.now()),
          });

          // Si no es el último, la corrección del PO viene en el SIGUIENTE artefacto
          if (!esUltimo) {
            const siguienteContenido = diagnosticos[i + 1].contenido as Record<string, unknown>;
            const corrSiguiente = siguienteContenido['correccionesPO'] as string | undefined;
            if (corrSiguiente) {
              msgs.push({
                tipo: 'po',
                texto: `Corrección: "${corrSiguiente}"`,
                timestamp: new Date(diagnosticos[i + 1].creado_en ?? Date.now()),
              });
            }
          }
        });

        // Actualizar signal con el último diagnóstico
        const ultimo = diagnosticos[diagnosticos.length - 1];
        this.diagnostico.set(ultimo);
        // Auto-abrir panel derecho cuando hay diagnóstico
        if (!this.panelDerAbierto()) this.panelDerAbierto.set(true);

        // ── Detección automática de ÉPICO al cargar historial ─────────────────
        // Solo en modo activo (no historial) y si no hay comprensión todavía
        if (!this.modoHistorial() && !comprensiones.length) {
          const contenidoUltimo = ultimo.contenido as Record<string, unknown>;
          const alcance = contenidoUltimo['evaluacionAlcance'] as Record<string, string> | undefined;
          if (alcance?.['tipo'] === 'EPICO') {
            this.descomponerAutomaticamente(contenidoUltimo);
          }
        }

        // ── Reconstruir hilo de comprensiones ───────────────────────────────
        comprensiones.forEach((comp, i) => {
          const contenido = comp.contenido as Record<string, unknown>;
          const esUltima = i === comprensiones.length - 1;

          if (i === 0) {
            msgs.push({
              tipo: 'agente',
              subagente: 'Orquestador — Grafo 0',
              texto: 'He elaborado mi comprensión completa de la feature.',
              timestamp: new Date(comp.creado_en ?? Date.now()),
            });
          }

          msgs.push({
            tipo: 'agente',
            subagente: 'Orquestador — Grafo 0',
            fase1Card: parseComprension(contenido),
            timestamp: new Date(comp.creado_en ?? Date.now()),
          });

          if (!esUltima) {
            const siguienteContenido = comprensiones[i + 1].contenido as Record<string, unknown>;
            const corrSiguiente = siguienteContenido['correccionesPO'] as string | undefined;
            if (corrSiguiente) {
              msgs.push({
                tipo: 'po',
                texto: `Corrección: "${corrSiguiente}"`,
                timestamp: new Date(comprensiones[i + 1].creado_en ?? Date.now()),
              });
            }
          }
        });

        if (comprensiones.length) {
          this.comprension.set(comprensiones[comprensiones.length - 1]);
          this.faseActiva.set('fase1');
          // Auto-abrir panel derecho en vista comprensión cuando hay comprensión
          if (!this.panelDerAbierto()) {
            this.panelDerAbierto.set(true);
          }
          this.vistaPanel.set('comprension');
        }

        this.mensajes.set(msgs);
      },
    });
  }

  // ── WebSocket ──────────────────────────────────────────────────────────────

  private conectarWS(): void {
    this.wsSub = this.wsSvc.connect(this.featureId, environment.grafo0Url).subscribe({
      next: (msg) => this.procesarMensajeWS(msg as Record<string, unknown>),
    });
  }

  private procesarMensajeWS(msg: Record<string, unknown>): void {
    // El servidor emite { tipo_evento, feature_id, timestamp, payload }
    const tipoEvento = msg['tipo_evento'] as string;
    const payload = (msg['payload'] ?? {}) as Record<string, unknown>;

    switch (tipoEvento) {

      // ── Reconexión WS — re-fetch estado actual ────────────────────────────
      case WS_RECONECTADO: {
        // El WS se cayó (probablemente durante el LLM call) y volvió a conectar.
        // Re-cargamos artefactos e interrupt para no perdernos eventos emitidos
        // mientras no había cliente conectado.
        this.cargarArtefactos();
        this.cargarInterruptActivo();
        break;
      }

      // ── Diagnóstico listo por primera vez ─────────────────────────────────
      case 'DIAGNOSTICO_LISTO': {
        const seDiag = payload['se_diag'] as Record<string, unknown> | undefined;
        const interruptId = payload['interrupt_id'] as string | undefined;
        if (!seDiag) break;
        this.diagnostico.set({ contenido: seDiag } as any);
        this.mensajes.update((l) => [
          ...l,
          { tipo: 'agente', subagente: 'Orquestador — Grafo 0',
            texto: 'He analizado la idea. A continuación presento mi diagnóstico inicial.',
            timestamp: new Date() },
          { tipo: 'agente', subagente: 'Orquestador — Grafo 0',
            diagCard: parseDiagnostico(seDiag),
            timestamp: new Date() },
        ]);
        // ── Detección automática de ÉPICO ─────────────────────────────────────
        const alcance = seDiag['evaluacionAlcance'] as Record<string, string> | undefined;
        if (alcance?.['tipo'] === 'EPICO') {
          this.descomponerAutomaticamente(seDiag);
          break; // no cargar interrupt — el flujo ÉPICO no pasa por HITL
        }

        this.toast.info('Diagnóstico generado', 'El análisis inicial está listo para revisión.');
        // Auto-abrir panel con el artefacto
        this.toggleVista('artefacto');
        if (interruptId) this.cargarInterruptPorId(interruptId);
        break;
      }

      // ── Diagnóstico actualizado tras corrección ────────────────────────────
      case 'DIAGNOSTICO_ACTUALIZADO': {
        const seDiag = payload['se_diag'] as Record<string, unknown> | undefined;
        const interruptId = payload['interrupt_id'] as string | undefined;
        if (!seDiag) break;
        this.diagnostico.set({ contenido: seDiag } as any);
        this.toast.success('Corrección aplicada', 'Diagnóstico actualizado.');
        this.mensajes.update((l) => [
          ...l,
          { tipo: 'agente', subagente: 'Orquestador — Grafo 0',
            diagCard: parseDiagnostico(seDiag),
            timestamp: new Date() },
        ]);
if (!this.panelDerAbierto() || this.vistaPanel() !== 'artefacto') { this.badgeArtefacto.set(true); }
        if (interruptId) this.cargarInterruptPorId(interruptId);
        break;
      }

      // ── Comprensión lista por primera vez ─────────────────────────────────
      case 'COMPRENSION_LISTA': {
        const seComp = payload['se_comp'] as Record<string, unknown> | undefined;
        const interruptId = payload['interrupt_id'] as string | undefined;
        if (!seComp) break;
        this.comprension.set({ contenido: seComp } as any);
        this.faseActiva.set('fase1');
        this.esperandoComprension.set(false);
        this.toast.info('Comprensión generada', 'El artefacto de comprensión está listo para revisión.');
        this.mensajes.update((l) => [
          ...l,
          { tipo: 'agente', subagente: 'Orquestador — Grafo 0',
            fase1Card: parseComprension(seComp),
            timestamp: new Date() },
        ]);
        // Auto-abrir panel con la comprensión
        this.toggleVista('comprension');
        if (interruptId) this.cargarInterruptPorId(interruptId);
        break;
      }

      // ── Comprensión actualizada tras corrección ────────────────────────────
      case 'COMPRENSION_ACTUALIZADA': {
        const seComp = payload['se_comp'] as Record<string, unknown> | undefined;
        const interruptId = payload['interrupt_id'] as string | undefined;
        if (!seComp) break;
        this.comprension.set({ contenido: seComp } as any);
        this.faseActiva.set('fase1');
        this.toast.success('Corrección aplicada', 'Comprensión actualizada.');
        this.mensajes.update((l) => [
          ...l,
          { tipo: 'agente', subagente: 'Orquestador — Grafo 0',
            fase1Card: parseComprension(seComp),
            timestamp: new Date() },
        ]);
if (!this.panelDerAbierto() || this.vistaPanel() !== 'comprension') { this.badgeComprension.set(true); }
        if (interruptId) this.cargarInterruptPorId(interruptId);
        break;
      }

      // ── Interrupt HITL — recordatorio o tipo no reconocido ────────────────
      case 'INTERRUPT_HITL': {
        // El servidor emite esto solo en casos de recordatorio / tipo inválido.
        // El interrupt real se gestiona via DIAGNOSTICO_LISTO / COMPRENSION_LISTA.
        const interruptId = payload['interrupt_id'] as string | undefined;
        if (interruptId) this.cargarInterruptPorId(interruptId);
        this.toast.info('Nueva pregunta disponible', 'El agente requiere tu respuesta.');
        break;
      }

      // ── Grafo completado — la comprensión fue aprobada ────────────────────
      case 'GRAFO_COMPLETADO': {
        this.interrupt.set(null);
        this.toast.success('Comprensión aprobada', 'La feature avanza a ELICITANDO — iniciando sesión de elicitación...');
        // Recargar la feature y navegar a S3
        this.featureSvc.obtener(this.featureId).subscribe((f) => {
          this.feature.set(f);
          setTimeout(() => this.router.navigate(['/elicitando', this.featureId]), 1500);
        });
        break;
      }

      // ── Tokens streaming del LLM (typing indicator opcional) ──────────────
      case 'ANALIZANDO':
        // No mostramos tokens individuales — el diagCard llega completo
        break;

      // ── Contenido inválido ────────────────────────────────────────────────
      // La idea no pudo procesarse. Se elimina la feature y se vuelve al dashboard.
      case 'CONTENIDO_INVALIDO': {
        const motivo = payload['motivo'] as string | undefined;
        this.toast.error(
          'Contenido inválido',
          motivo ?? 'La idea no pudo procesarse. La feature será eliminada.',
        );
        const proyectoId = this.feature()?.proyecto_id;
        this.featureSvc.eliminar(this.featureId).subscribe({
          next: () => this.router.navigate(['/'], { queryParams: { proyecto: proyectoId } }),
          error: () => this.router.navigate(['/'], { queryParams: { proyecto: proyectoId } }),
        });
        break;
      }

      // ── Error del grafo ────────────────────────────────────────────────────
      case 'GRAFO_ERROR': {
        const error = payload['error'] as string | undefined;
        this.esperandoComprension.set(false);
        this.toast.error('Error en el agente', error ?? 'sin detalle');
        break;
      }
    }
  }

  /** Carga un interrupt por ID y actualiza el signal — habilita los botones HITL */
  private cargarInterruptPorId(interruptId: string): void {
    this.hitlSvc.getInterruptActivo(this.featureId).subscribe({
      next: (interrupt) => {
        if (interrupt?.id === interruptId || interrupt?.estado === 'ESPERANDO_RESPUESTA') {
          this.recibirInterrupt(interrupt);
        }
      },
      error: (e) => {
        if (e) this.toast.fromHttpError(e, 'Error al cargar interrupt');
      },
    });
  }

  private recibirInterrupt(interrupt: InterruptHITL): void {
    if (this.interrupt()?.id === interrupt.id) return;
    this.interrupt.set(interrupt);

    const payload = interrupt.payload as Record<string, unknown>;
    const preguntas = toArr(payload['preguntas'] ?? payload['items']);

    const fase = interrupt.tipo === 'COMPRENSION_REVISION'
      ? 'Fase 1 · esperando aprobación PO'
      : 'Fase 0 · esperando confirmación PO';

    if (interrupt.tipo === 'COMPRENSION_REVISION') {
      this.faseActiva.set('fase1');
    }

    // Si el interrupt trae el artefacto actualizado, refrescamos el signal para
    // que el panel derecho muestre la versión más reciente sin esperar al MCP.
    if (interrupt.tipo === 'DIAGNOSTICO_REVISION' && payload['se_diag']) {
      const seDiag = payload['se_diag'] as Record<string, unknown>;
      this.diagnostico.set({
        id: String(seDiag['id'] ?? this.diagnostico()?.id ?? ''),
        feature_id: this.featureId,
        tipo_artefacto: 'SE_DIAG',
        version: Number(seDiag['version'] ?? 1),
        contenido: seDiag,
        creado_en: String(seDiag['creado_en'] ?? new Date().toISOString()),
      } as any);
    }

    if (interrupt.tipo === 'COMPRENSION_REVISION' && payload['se_comp']) {
      const seComp = payload['se_comp'] as Record<string, unknown>;
      this.comprension.set({
        id: String(seComp['id'] ?? this.comprension()?.id ?? ''),
        feature_id: this.featureId,
        tipo_artefacto: 'SE_COMP',
        version: Number(seComp['version'] ?? 1),
        contenido: seComp,
        creado_en: String(seComp['creado_en'] ?? new Date().toISOString()),
      } as any);
    }

    this.mensajes.update((l) => [...l, {
      tipo: 'agente',
      subagente: 'Orquestador — Grafo 0',
      interruptCard: { fase, preguntas: preguntas.length ? preguntas : [
        interrupt.tipo === 'DIAGNOSTICO_REVISION'
          ? '¿El diagnóstico de vacíos es correcto? ¿Falta algún contexto relevante?'
          : '¿La comprensión de la feature es correcta? ¿Aprueba para iniciar elicitación?',
        interrupt.tipo === 'DIAGNOSTICO_REVISION'
          ? '¿Los supuestos detectados son válidos?'
          : '¿El objetivo de negocio descrito refleja la intención de la feature?',
      ]},
      timestamp: new Date(),
    }]);
  }

  // ── Acciones HITL — matching exacto con Bruno ──────────────────────────────

  /** Botón "Confirmar" — si hay texto en el textarea lo trata como corrección, si no confirma */
  confirmar(): void {
    const interrupt = this.interrupt();
    if (!interrupt) return;
    // Si el PO escribió algo en el campo, tratar como solicitud de ajuste
    if (this.correccionTexto().trim()) {
      this.solicitarAjuste();
      return;
    }
    this.respondiendo.set(true);
    const tipo = interrupt.tipo === 'COMPRENSION_REVISION' ? 'APROBACION' : 'CONFIRMACION';
    this.hitlSvc.responder(this.featureId, { interrupt_id: interrupt.id, tipo, payload: {} })
      .subscribe({
        next: () => {
          this.mensajes.update((l) => [...l, {
            tipo: 'po',
            texto: tipo === 'APROBACION' ? '✓ Comprensión aprobada.' : '✓ Diagnóstico confirmado.',
            timestamp: new Date(),
          }]);
          this.toast.info('Aprobación enviada', 'Esperando confirmación del agente.');
          this.interrupt.set(null);
          this.respondiendo.set(false);
          // Si es confirmación de diagnóstico (no aprobación de comprensión),
          // mostrar preloader mientras llega COMPRENSION_LISTA
          if (tipo === 'CONFIRMACION') this.esperandoComprension.set(true);
        },
        error: (e) => { this.toast.fromHttpError(e, 'Error al confirmar'); this.respondiendo.set(false); },
      });
  }

  /** Botón "Solicitar ajuste" — envía CORRECCION con texto del inputBox */
  solicitarAjuste(): void {
    const interrupt = this.interrupt();
    const texto = this.correccionTexto().trim();
    if (!interrupt || !texto) return;
    this.respondiendo.set(true);
    this.hitlSvc.responder(this.featureId, {
      interrupt_id: interrupt.id,
      tipo: 'CORRECCION',
      payload: { correcciones: texto },
    }).subscribe({
      next: () => {
        // Actualización optimista: reflejar la corrección en el artefacto del panel derecho
        // antes de que llegue DIAGNOSTICO_ACTUALIZADO por WebSocket
        const esComprension = interrupt.tipo === 'COMPRENSION_REVISION';
        if (esComprension) {
          const comp = this.comprension();
          if (comp) {
            this.comprension.set({
              ...comp,
              contenido: { ...(comp.contenido as Record<string, unknown>), correccionesPO: texto },
            });
          }
        } else {
          const diag = this.diagnostico();
          if (diag) {
            this.diagnostico.set({
              ...diag,
              contenido: { ...(diag.contenido as Record<string, unknown>), correccionesPO: texto },
            });
          }
        }

        this.mensajes.update((l) => [...l, {
          tipo: 'po', texto: `Corrección enviada: "${texto}"`, timestamp: new Date(),
        }]);
        this.toast.info('Ajuste solicitado', 'El agente procesará las correcciones.');
        this.interrupt.set(null);
        this.modoCorreccion.set(false);
        this.correccionTexto.set('');
        this.respondiendo.set(false);
      },
      error: (e) => { this.toast.fromHttpError(e, 'Error al enviar corrección'); this.respondiendo.set(false); },
    });
  }

  /** Vuelve a la pantalla del estado actual (sale del modo historial) */
  volverAlEstadoActual(): void {
    const f = this.feature();
    if (!f) { this.router.navigate(['/']); return; }    const estado = f.estado_flujo_feature;
    if (estado === 'DIAGNOSTICANDO') {
      // Mismo componente — quitar query param reactivamente
      this.router.navigate([], { relativeTo: this.route, queryParams: {} });
    } else if (['ELICITANDO', 'ELICITACION_COMPLETADA', 'GI_BORRADOR'].includes(estado)) {
      this.router.navigate(['/elicitando', this.featureId]);
    } else if (['DEFINIENDO_REQ_TECNICOS', 'GI_FINAL_PENDIENTE', 'REQ_TECNICOS_APROBADOS'].includes(estado)) {
      this.router.navigate(['/definiendo', this.featureId]);
    } else if (['GENERANDO_HU', 'HU_APROBADAS', 'LISTA_PARA_DESARROLLO'].includes(estado)) {
      this.router.navigate(['/generando-hu', this.featureId]);
    } else {
      this.router.navigate(['/'], { queryParams: { proyecto: f.proyecto_id } });
    }
  }

  abandonar(): void {
    if (!this.interrupt()) return;
    if (!confirm('¿Abandonar la sesión de diagnóstico?')) return;
    this.hitlSvc.responder(this.featureId, { interrupt_id: this.interrupt()!.id, tipo: 'ABANDONO', payload: {} })
      .subscribe({
        next: () => {
          const f = this.feature();
          this.router.navigate(['/'], { queryParams: { proyecto: f?.proyecto_id } });
        },
        error: (e) => this.toast.fromHttpError(e, 'Error al abandonar'),
      });
  }

  volver(): void {
    const f = this.feature();
    this.router.navigate(['/'], { queryParams: { proyecto: f?.proyecto_id } });
  }

  relanzarGrafo(): void {
    this.featureSvc.relanzarDiagnostico(this.featureId).subscribe({
      next: () => {
        // Limpiar mensajes y artefactos locales para mostrar estado "procesando"
        this.mensajes.set([]);
        this.diagnostico.set(null);
        this.comprension.set(null);
        this.interrupt.set(null);
        this.toast.info('Diagnóstico relanzado', 'El agente está procesando...');
      },
        error: (e) => {
          this.toast.fromHttpError(e, 'Error al relanzar diagnóstico');
        },
    });
  }

  // ── Descomposición automática de épicos ──────────────────────────────────

  /**
   * Delega al EpicoDecomposerService. Agrega el mensaje de sistema en el chat
   * local y navega al dashboard cuando la descomposición finaliza.
   */
  private descomponerAutomaticamente(seDiag: Record<string, unknown>): void {
    const f = this.feature();
    if (!f) return;
    if (this.epicoDecomposer.yaEnCurso(f.id)) return;

    const sugeridosRaw = Array.isArray(seDiag['subfeaturesSugeridas'])
      ? seDiag['subfeaturesSugeridas']
      : [];
    const sugeridos = (sugeridosRaw as Array<Record<string, string>>).filter(
      s => s['titulo'] && s['descripcion'],
    );
    const vaciosRaw = Array.isArray(seDiag['vaciosDetectados'])
      ? seDiag['vaciosDetectados']
      : [];
    const vacios = (vaciosRaw as Array<Record<string, string>>).filter(
      v => v['area'] && v['descripcion'],
    );
    const total = sugeridos.length || vacios.length || 1;
    const fuente = sugeridos.length
      ? 'descomposición atómica'
      : vacios.length
        ? 'vacíos detectados'
        : 'texto original';

    this.mensajes.update((l) => [...l, {
      tipo: 'sistema',
      texto: `⚡ Feature clasificada como ÉPICO. Descomponiendo automáticamente en ~${total} sub-features (${fuente}) y redirigiendo al dashboard...`,
      timestamp: new Date(),
    }]);

    this.epicoDecomposer.descomponer(f, seDiag, () => {
      setTimeout(() => this.router.navigate(['/'], {
        queryParams: { proyecto: f.proyecto_id },
      }), 2000);
    });
  }

  // ── Getters & computeds ────────────────────────────────────────────────────

  get tieneInterruptActivo(): boolean {
    return !!this.interrupt() && this.interrupt()?.estado === 'ESPERANDO_RESPUESTA';
  }

  get esInterruptComprension(): boolean {
    return this.interrupt()?.tipo === 'COMPRENSION_REVISION';
  }

  /**
   * True solo si el grafo está realmente en proceso (sin artefactos todavía).
   * False si ya hay diagnóstico/comprensión pero no hay interrupt activo
   * (p.ej. después de un reset manual o re-carga sin grafo corriendo).
   */
  get grafoEnProceso(): boolean {
    if (this.tieneInterruptActivo) return false;
    // Si ya hay artefactos, el grafo terminó o se reseteó — no está en proceso
    if (this.diagnostico() || this.comprension()) return false;
    return true;
  }

  diagnosticoParsed(): {
    version: number;
    evaluacionAlcance: { tipo: string; justificacion: string; recomendacion: string };
    vaciosDetectados: Array<{ area: string; descripcion: string }>;
    supuestosImplicitos: Array<{ supuesto: string; riesgo: string }>;
    contradiccionesDetectadas: string[];
    conflictosADR: string[];
    correccionesPO: string;
  } | null {
    const diag = this.diagnostico();
    if (!diag) return null;
    const c = diag.contenido as Record<string, unknown>;

    const alcanceRaw = (c['evaluacionAlcance'] ?? {}) as Record<string, unknown>;
    const vaciosRaw = Array.isArray(c['vaciosDetectados']) ? c['vaciosDetectados'] : [];
    const supuestosRaw = Array.isArray(c['supuestosImplicitos']) ? c['supuestosImplicitos'] : [];
    const contraRaw = Array.isArray(c['contradiccionesDetectadas']) ? c['contradiccionesDetectadas'] : [];
    const conflictosRaw = Array.isArray(c['conflictosADR']) ? c['conflictosADR'] : [];

    return {
      version: Number(c['version'] ?? diag.version ?? 1),
      evaluacionAlcance: {
        tipo: String(alcanceRaw['tipo'] ?? ''),
        justificacion: String(alcanceRaw['justificacion'] ?? ''),
        recomendacion: String(alcanceRaw['recomendacion'] ?? ''),
      },
      vaciosDetectados: (vaciosRaw as Array<Record<string, string>>).map((v) => ({
        area: v['area'] ?? '',
        descripcion: v['descripcion'] ?? '',
      })),
      supuestosImplicitos: (supuestosRaw as Array<Record<string, string>>).map((s) => ({
        supuesto: s['supuesto'] ?? '',
        riesgo: s['riesgo'] ?? '',
      })),
      contradiccionesDetectadas: contraRaw.map((c) =>
        typeof c === 'string' ? c : ((c as Record<string, string>)['descripcion'] ?? String(c))
      ),
      conflictosADR: conflictosRaw.map(String),
      correccionesPO: String(c['correccionesPO'] ?? ''),
    };
  }

  previewDiagnostico(d: ArtefactoMemoria): string {
    const c = d.contenido as Record<string, unknown>;
    const vaciosRaw = Array.isArray(c['vaciosDetectados']) ? c['vaciosDetectados'] : [];
    const vacios = (vaciosRaw as Array<Record<string, string>>).map(
      (v) => v['area'] && v['descripcion'] ? `${v['area']}: ${v['descripcion']}` : (v['descripcion'] ?? String(v))
    );
    const supuestosRaw = Array.isArray(c['supuestosImplicitos']) ? c['supuestosImplicitos'] : [];
    const supuestos = (supuestosRaw as Array<Record<string, string>>).map(
      (s) => s['supuesto'] ?? String(s)
    );
    const contraRaw = Array.isArray(c['contradiccionesDetectadas']) ? c['contradiccionesDetectadas'] : [];
    return JSON.stringify({ vacíos: vacios, supuestos, contradicciones: contraRaw }, null, 2);
  }

  comprensionParsed(): {
    resumen: string;
    objetivoNegocio: string;
    queSeVaAConstruir: string;
    valorEntregado: string;
    alcance: string;
    fueraDeAlcance: string;
    objetivos: string[];
    restricciones: string[];
    dependenciasConocidas: Array<{ tipo: string; nombre: string; descripcion: string }>;
  } | null {
    const comp = this.comprension();
    if (!comp) return null;
    const c = comp.contenido as Record<string, unknown>;

    const depRaw = Array.isArray(c['dependenciasConocidas']) ? c['dependenciasConocidas'] : [];
    const dependenciasConocidas = (depRaw as Array<Record<string, string>>).map((d) => ({
      tipo: d['tipo'] ?? '',
      nombre: d['nombre'] ?? '',
      descripcion: d['descripcion'] ?? '',
    }));

    return {
      resumen: String(c['resumen'] ?? c['descripcion'] ?? c['contenido'] ?? ''),
      objetivoNegocio: String(c['objetivoNegocio'] ?? ''),
      queSeVaAConstruir: String(c['queSeVaAConstruir'] ?? ''),
      valorEntregado: String(c['valorEntregado'] ?? ''),
      alcance: String(c['alcance'] ?? ''),
      fueraDeAlcance: String(c['fueraDeAlcance'] ?? ''),
      objetivos: toArr(c['objetivos']),
      restricciones: toArr(c['restricciones'] ?? c['restriccionesAlcance']),
      dependenciasConocidas,
    };
  }
}
