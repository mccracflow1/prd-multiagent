import {
  Component,
  ChangeDetectionStrategy,
  computed,
  inject,
  input,
  signal,
  OnInit,
  OnDestroy,
  HostListener,
} from '@angular/core';
import { Router, ActivatedRoute } from '@angular/router';
import { Subscription } from 'rxjs';
import { map } from 'rxjs/operators';

import { AuthService } from '../../core/services/auth.service';
import { ThemeService } from '../../core/services/theme.service';
import { NavigationStateService } from '../../core/services/navigation-state.service';
import { ToastService } from '../../core/services/toast.service';
import { Feature, BSS_ROLE_LABELS, BssRole, STEPS } from '../../core/models/domain';
import { StepperComponent } from '../stepper/stepper.component';

/**
 * Shell unificado para todas las vistas de fase de un feature.
 *
 * Encapsula:
 * - Barra de navegación superior (logo, título, theme toggle, badge de usuario)
 * - Stepper de progreso (`<app-stepper>`)
 * - Banner de modo historial
 * - Slot de contenido (`<ng-content>`) para el cuerpo específico de cada fase
 *
 * Expone `modoHistorial` como signal pública de solo lectura para que los
 * componentes hijos puedan deshabilitar sus acciones HITL en modo lectura.
 *
 * Uso:
 * ```html
 * <app-feature-shell [featureId]="featureId" [feature]="feature()" pageTitle="Diagnóstico">
 *   <!-- contenido de la fase -->
 * </app-feature-shell>
 * ```
 */
@Component({
  selector: 'app-feature-shell',
  changeDetection: ChangeDetectionStrategy.OnPush,
  standalone: true,
  imports: [StepperComponent],
  template: `
    <!-- NAV -->
    <nav class="nav">
      <div class="logo">
        <img class="logo-img" src="assets/bs-logo.png" alt="BotSquad logo" />
        <span class="logo-text">Botsquad<span class="logo-accent">·</span>studio</span>
      </div>

      <!-- Slot: título de la fase (proyectado por cada feature) -->
      <div class="nav-title-slot">
        <ng-content select="[slot=nav-title]" />
        @if (feature()?.titulo_idea) {
          <span class="nav-feature-name">{{ feature()?.titulo_idea }}</span>
        }
      </div>

      <div class="nav-right">
        @if (!esDashboard()) {
          <button
            class="btn-home"
            (click)="irAlDashboard()"
            title="Ir al Dashboard"
            aria-label="Dashboard"
          >
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
              <path d="M2 6.5L8 2l6 4.5V14a1 1 0 01-1 1H3a1 1 0 01-1-1V6.5z" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/>
              <path d="M6 15v-5h4v5" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/>
            </svg>
          </button>
        }

        <!-- Campana de notificaciones -->
        <div class="notif-wrap">
          <button
            class="btn-notif"
            (click)="toggleNotifPanel()"
            title="Notificaciones"
            aria-label="Notificaciones"
          >
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
              <path d="M8 2a5 5 0 00-5 5v2.5L2 11h12l-1-1.5V7a5 5 0 00-5-5z" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/>
              <path d="M6.5 13a1.5 1.5 0 003 0" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
            </svg>
            @if (toastSvc.unreadCount() > 0) {
              <span class="notif-badge">{{ toastSvc.unreadCount() > 9 ? '9+' : toastSvc.unreadCount() }}</span>
            }
          </button>

          @if (notifPanelOpen()) {
            <div class="notif-panel" role="dialog" aria-label="Panel de notificaciones">
              <div class="notif-panel-header">
                <span class="notif-panel-title">Notificaciones</span>
                <div class="notif-panel-actions">
                  @if (toastSvc.history().length > 0) {
                    <button class="notif-action-btn" (click)="toastSvc.markAllRead()">Marcar todo leído</button>
                    <button class="notif-action-btn notif-action-clear" (click)="toastSvc.clearHistory()">Limpiar</button>
                  }
                </div>
              </div>
              <div class="notif-list">
                @if (toastSvc.history().length === 0) {
                  <div class="notif-empty">
                    <svg width="28" height="28" viewBox="0 0 16 16" fill="none" aria-hidden="true" style="opacity:0.3">
                      <path d="M8 2a5 5 0 00-5 5v2.5L2 11h12l-1-1.5V7a5 5 0 00-5-5z" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/>
                      <path d="M6.5 13a1.5 1.5 0 003 0" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
                    </svg>
                    <span>Sin notificaciones</span>
                  </div>
                } @else {
                  @for (n of toastSvc.history(); track n.id) {
                    <div class="notif-item notif-item-{{ n.tipo }}" [class.notif-unread]="!n.leida">
                      <span class="notif-dot notif-dot-{{ n.tipo }}"></span>
                      <div class="notif-item-body">
                        <p class="notif-item-msg">{{ n.mensaje }}</p>
                        @if (n.detail) {
                          <p class="notif-item-detail">{{ n.detail }}</p>
                        }
                        <span class="notif-item-time">{{ tiempoRelativo(n.timestamp) }}</span>
                      </div>
                    </div>
                  }
                }
              </div>
            </div>
          }
        </div>

        <button
          class="btn-theme"
          (click)="themeSvc.toggle()"
          [title]="themeSvc.isDark() ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro'"
          aria-label="Cambiar tema"
        >
          @if (themeSvc.isDark()) {
            <!-- Sol — modo oscuro activo, cambiar a claro -->
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
              <circle cx="8" cy="8" r="3" stroke="currentColor" stroke-width="1.2"/>
              <line x1="8" y1="1.5" x2="8" y2="3" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
              <line x1="8" y1="13" x2="8" y2="14.5" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
              <line x1="1.5" y1="8" x2="3" y2="8" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
              <line x1="13" y1="8" x2="14.5" y2="8" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
              <line x1="3.4" y1="3.4" x2="4.5" y2="4.5" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
              <line x1="11.5" y1="11.5" x2="12.6" y2="12.6" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
              <line x1="12.6" y1="3.4" x2="11.5" y2="4.5" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
              <line x1="4.5" y1="11.5" x2="3.4" y2="12.6" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
            </svg>
          } @else {
            <!-- Luna — modo claro activo, cambiar a oscuro -->
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
              <path d="M12 10.5a5.5 5.5 0 01-7-7 5.5 5.5 0 107 7z" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          }
        </button>

        <!-- Badge custom proyectado (ej. Dashboard con cambio de rol) -->
        <ng-content select="[slot=nav-badge]" />

        <!-- Badge por defecto — se usa cuando no se proyecta un badge custom -->
        @if (!customBadge()) {
          <span class="badge-user">
            <span class="badge-dot"></span>
            {{ activeRoleLabel() }} · {{ firstName() }}
          </span>
        }
      </div>
    </nav>

    <!-- BANNER MODO HISTORIAL (full-width, entre nav y body) -->
    @if (modoHistorial()) {
      <div class="historial-banner">
        <button class="historial-volver" (click)="volver()">
          ← Dashboard
        </button>
        <span class="historial-badge">MODO HISTORIAL</span>
        <span class="historial-label">
          Vista de lectura — estado actual:
          <strong>{{ feature()?.estado_flujo_feature }}</strong>
        </span>
        <button class="historial-volver" (click)="volverAlEstadoActual()">
          Estado actual →
        </button>
      </div>
    }

    <!-- BODY: stepper lateral + contenido de la fase -->
    <div class="shell-body">
      @if (showStepper()) {
        <app-stepper [featureId]="featureId()" [currentStateIndex]="currentStepIndex()" />
      }
      <div class="shell-content">
        <ng-content />
      </div>
    </div>
  `,
  styles: `
    :host {
      display: flex;
      flex-direction: column;
      height: 100vh;
      overflow: hidden;
      background: var(--bg-app);
      color: var(--tx-body);
      font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', sans-serif;
      transition: background 0.25s ease, color 0.25s ease;
    }

    /* ── NAV ──────────────────────────────────────────────────────────────── */

    .nav {
      display: flex;
      align-items: center;
      height: 64px;
      padding: 0 28px;
      background: var(--nav-blur-bg);
      backdrop-filter: blur(20px);
      -webkit-backdrop-filter: blur(20px);
      border-bottom: 1px solid var(--glass-border);
      flex-shrink: 0;
      position: sticky;
      top: 0;
      z-index: 50;
      transition: background 0.25s ease;
    }

    .logo {
      display: flex;
      align-items: center;
      gap: 8px;
      white-space: nowrap;
      flex-shrink: 0;
    }

    @keyframes levitate {
      0%   { transform: translateY(0px);  filter: drop-shadow(0px 5px 4px rgba(0, 0, 0, 0.30)); }
      50%  { transform: translateY(-6px); filter: drop-shadow(0px 10px 3px rgba(0, 0, 0, 0.10)); }
      100% { transform: translateY(0px);  filter: drop-shadow(0px 5px 4px rgba(0, 0, 0, 0.30)); }
    }

    .logo-img {
      height: 40px;
      width: auto;
      object-fit: contain;
      display: block;
      flex-shrink: 0;
      animation: levitate 3s ease-in-out infinite;
    }

    .logo-text {
      font-size: 15px;
      font-weight: 700;
      color: var(--tx-hi);
      letter-spacing: -0.02em;
    }

    .logo-accent {
      color: #a78bfa;
      margin: 0 1px;
    }

    .nav-title-slot {
      flex: 1;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 2px;
      min-width: 0;
      overflow: hidden;
    }

    .nav-feature-name {
      font-size: 11px;
      color: var(--tx-faint);
      font-weight: 400;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      max-width: 340px;
      padding-top: 0.2rem;
    }

    /* Título proyectado en nav-title */
    :host ::ng-deep [slot=nav-title] {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 10px;
      font-size: 14px;
      font-weight: 600;
      color: var(--tx-body);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .nav-right {
      display: flex;
      align-items: center;
      justify-content: flex-end;
      gap: 10px;
    }

    .btn-home {
      background: transparent;
      border: 1px solid var(--bdr-sub);
      border-radius: 8px;
      color: var(--tx-2nd);
      width: 34px;
      height: 34px;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      flex-shrink: 0;
      padding: 0;
      transition: background 0.15s, color 0.15s, border-color 0.15s;
    }

    .btn-home:hover {
      background: var(--btn-sec-bg);
      color: var(--tx-hi);
      border-color: var(--bdr);
    }

    .btn-theme {
      background: transparent;
      border: 1px solid var(--bdr-sub);
      border-radius: 8px;
      color: var(--tx-2nd);
      width: 34px;
      height: 34px;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      flex-shrink: 0;
      padding: 0;
      transition: background 0.15s, color 0.15s, border-color 0.15s;
    }

    .btn-theme:hover {
      background: var(--btn-sec-bg);
      color: var(--tx-hi);
      border-color: var(--bdr);
    }

    /* ── Campana de notificaciones ─────────────────────────────────────── */
    .notif-wrap {
      position: relative;
    }

    .btn-notif {
      background: transparent;
      border: 1px solid var(--bdr-sub);
      border-radius: 8px;
      color: var(--tx-2nd);
      width: 34px;
      height: 34px;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      flex-shrink: 0;
      padding: 0;
      position: relative;
      transition: background 0.15s, color 0.15s, border-color 0.15s;
    }
    .btn-notif:hover {
      background: var(--btn-sec-bg);
      color: var(--tx-hi);
      border-color: var(--bdr);
    }

    .notif-badge {
      position: absolute;
      top: -5px;
      right: -5px;
      background: #dc2626;
      color: #fff;
      font-size: 9px;
      font-weight: 700;
      line-height: 1;
      min-width: 16px;
      height: 16px;
      border-radius: 8px;
      padding: 0 4px;
      display: flex;
      align-items: center;
      justify-content: center;
      border: 2px solid var(--bg-app);
    }

    .notif-panel {
      position: absolute;
      top: calc(100% + 8px);
      right: 0;
      width: 320px;
      background: var(--bg-surface);
      border: 1px solid var(--bdr);
      border-radius: 12px;
      box-shadow: 0 8px 32px rgba(0,0,0,0.12), 0 2px 8px rgba(0,0,0,0.08);
      z-index: 9000;
      overflow: hidden;
      animation: notif-panel-in 0.15s cubic-bezier(.16,1,.3,1) both;
    }

    @keyframes notif-panel-in {
      from { opacity: 0; transform: translateY(-6px) scale(0.98); }
      to   { opacity: 1; transform: translateY(0) scale(1); }
    }

    .notif-panel-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 12px 14px 10px;
      border-bottom: 1px solid var(--bdr-sub);
    }
    .notif-panel-title {
      font-size: 13px;
      font-weight: 600;
      color: var(--tx-body);
    }
    .notif-panel-actions {
      display: flex;
      gap: 8px;
    }
    .notif-action-btn {
      background: none;
      border: none;
      font-size: 11px;
      font-family: inherit;
      color: var(--blue-base, #2563eb);
      cursor: pointer;
      padding: 2px 4px;
      border-radius: 4px;
      transition: background 0.12s;
    }
    .notif-action-btn:hover { background: var(--tag-blue-bg); }
    .notif-action-clear { color: var(--tx-muted) !important; }
    .notif-action-clear:hover { background: var(--btn-sec-hvr) !important; }

    .notif-list {
      max-height: 340px;
      overflow-y: auto;
      scrollbar-width: thin;
      scrollbar-color: var(--sb-thumb) transparent;
    }

    .notif-empty {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 8px;
      padding: 32px 16px;
      color: var(--tx-muted);
      font-size: 12px;
    }

    .notif-item {
      display: flex;
      gap: 10px;
      padding: 10px 14px;
      border-bottom: 1px solid var(--bdr-sub);
      transition: background 0.12s;
    }
    .notif-item:last-child { border-bottom: none; }
    .notif-item:hover { background: var(--btn-sec-bg); }
    .notif-unread { background: var(--tag-blue-bg, rgba(59,130,246,0.06)); }
    .notif-unread:hover { background: var(--btn-sec-hvr); }

    .notif-dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      flex-shrink: 0;
      margin-top: 4px;
      background: var(--bdr);
    }
    .notif-dot-success { background: var(--green-base, #16a34a); }
    .notif-dot-error   { background: #dc2626; }
    .notif-dot-warning { background: #d97706; }
    .notif-dot-info    { background: var(--blue-base, #2563eb); }

    .notif-item-body { flex: 1; min-width: 0; }
    .notif-item-msg {
      font-size: 12px;
      font-weight: 500;
      color: var(--tx-body);
      margin: 0 0 2px;
      line-height: 1.4;
      word-break: break-word;
    }
    .notif-item-detail {
      font-size: 11px;
      color: var(--tx-2nd);
      margin: 0 0 3px;
      line-height: 1.4;
      overflow: hidden;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
    }
    .notif-item-time {
      font-size: 10px;
      color: var(--tx-muted);
    }

    .badge-user {
      display: flex;
      align-items: center;
      gap: 7px;
      background: var(--nav-badge-bg);
      border-radius: 100px;
      padding: 5px 14px;
      font-size: 12px;
      font-weight: 600;
      color: var(--nav-badge-txt);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      max-width: 220px;
    }

    .badge-dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: var(--nav-badge-dot);
      flex-shrink: 0;
    }

    /* ── BODY: stepper lateral + contenido ───────────────────────────────── */

    .shell-body {
      display: flex;
      flex-direction: row;
      flex: 1;
      overflow: hidden;
      min-height: 0;
    }

    .shell-content {
      flex: 1;
      display: flex;
      flex-direction: column;
      overflow: hidden;
      min-width: 0;
    }

    /* ── HISTORIAL BANNER ─────────────────────────────────────────────────── */

    .historial-banner {
      display: grid;
      grid-template-columns: 1fr auto auto 1fr;
      align-items: center;
      gap: 8px;
      padding: 8px 20px;
      flex-shrink: 0;
      background: var(--hist-bg);
      border-bottom: 1px solid var(--hist-bdr);
      font-size: 12px;
    }

    /* col 1: btn ← Dashboard — alineado a la izquierda */
    .historial-volver:first-child {
      justify-self: start;
    }

    /* col 2 y 3: badge y label — centrados (auto-width) */
    /* col 4: btn Estado actual → — alineado a la derecha */
    .historial-volver:last-child {
      justify-self: end;
    }

    .historial-badge {
      background: var(--hist-badge-bg);
      color: var(--hist-badge-txt);
      padding: 2px 8px;
      border-radius: 4px;
      font-size: 10px;
      font-weight: 700;
      letter-spacing: 0.05em;
      white-space: nowrap;
    }

    .historial-label {
      color: var(--hist-label);
    }

    .historial-label strong {
      color: var(--hist-label-strong);
    }

    .historial-volver {
      display: inline-flex;
      align-items: center;
      background: transparent;
      border: 1px solid var(--hist-btn-bdr);
      color: var(--hist-btn-txt);
      padding: 4px 12px;
      border-radius: 6px;
      cursor: pointer;
      font-size: 12px;
      font-family: inherit;
      white-space: nowrap;
      transition: background 0.15s, color 0.15s, transform 0.1s;
    }

    .historial-volver:hover {
      background: var(--hist-btn-hvr-bg);
      color: var(--hist-btn-hvr-txt);
    }

    .btn-gray-sm {
      background: var(--btn-sec-bg); color: var(--btn-sec-txt);
      border: 1px solid var(--bdr-sub); border-radius: 8px;
      padding: 5px 12px; font-size: 12px;
      cursor: pointer; font-family: inherit; white-space: nowrap;
      transition: background 0.15s, border-color 0.15s, transform 0.1s;
    }
    .btn-gray-sm:hover { background: var(--btn-sec-hvr); border-color: var(--bdr); }
    .btn-gray-sm:active { transform: scale(0.97); }
  `,
})
export class FeatureShellComponent implements OnInit, OnDestroy {
  // ── Inputs ──────────────────────────────────────────────────────────────────

  /** ID del feature — vacío mientras no existe (ej. en la pantalla de creación). */
  featureId = input<string>('');

  /** Feature actual — null mientras no existe (ej. en la pantalla de creación). */
  feature = input<Feature | null>(null);

  /** Mostrar el stepper lateral de progreso. Default true; pasar false en pantallas sin feature activo. */
  showStepper = input<boolean>(true);

  /** True cuando el componente proyecta un badge custom via [slot=nav-badge]. Oculta el badge por defecto. */
  customBadge = input<boolean>(false);

  /**
   * Título opcional de la sección (ej. "Diagnóstico del Agente").
   * Si no se proporciona, se usa `feature.titulo_idea`.
   */
  pageTitle = input<string>();

  // ── Servicios ───────────────────────────────────────────────────────────────

  readonly themeSvc  = inject(ThemeService);
  readonly toastSvc  = inject(ToastService);
  private readonly authSvc = inject(AuthService);
  private readonly navSvc  = inject(NavigationStateService);
  private readonly router  = inject(Router);
  private readonly route   = inject(ActivatedRoute);

  // ── Estado de sesión ────────────────────────────────────────────────────────

  readonly activeRoleLabel = computed(() => {
    const role = this.authSvc.activeRole() as BssRole | null;
    return (role ? BSS_ROLE_LABELS[role] : null) ?? 'Usuario';
  });

  readonly firstName = computed(
    () => this.authSvc.session()?.firstName ?? 'Usuario'
  );

  // ── Estado de navegación ────────────────────────────────────────────────────

  /** Índice del paso activo en el stepper, derivado del estado del feature. */
  readonly currentStepIndex = computed(() =>
    this.navSvc.stepIndexFor(this.feature())
  );

  /**
   * True cuando la vista está en modo lectura (`?historial=true`).
   * Signal pública para que los componentes hijos puedan deshabilitar acciones HITL.
   */
  readonly modoHistorial = signal(false);

  private _sub?: Subscription;

  // ── Lifecycle ───────────────────────────────────────────────────────────────

  ngOnInit(): void {
    this._sub = this.route.queryParamMap.subscribe(params => {
      this.modoHistorial.set(params.get('historial') === 'true');
    });
  }

  ngOnDestroy(): void {
    this._sub?.unsubscribe();
  }

  // ── Navegación ──────────────────────────────────────────────────────────────

  /**
   * Navega hacia la ruta activa del feature actual, eliminando el query param
   * `historial`. La ruta se determina desde `STEPS` y `feature.estado_flujo_feature`.
   */
  volverAlEstadoActual(): void {
    const feature = this.feature();
    if (!feature) return;

    const estado = feature.estado_flujo_feature;
    const id = this.featureId();

    const ROUTE_MAP: Record<string, string> = {
      DIAGNOSTICANDO:           '/diagnostico',
      ELICITANDO:               '/elicitando',
      ELICITACION_COMPLETADA:   '/elicitando',
      GI_BORRADOR:              '/elicitando',
      DEFINIENDO_REQ_TECNICOS:  '/definiendo',
      GI_FINAL_PENDIENTE:       '/definiendo',
      REQ_TECNICOS_APROBADOS:   '/definiendo',
      GENERANDO_HU:             '/generando-hu',
      HU_APROBADAS:             '/hu-aprobadas',
      LISTA_PARA_DESARROLLO:    '/hu-aprobadas',
      GENERANDO_PRD:            '/generando-prd',
    };

    const route = ROUTE_MAP[estado];
    if (route) {
      this.router.navigate([route, id]);
    } else {
      this.router.navigate(['/dashboard']);
    }
  }

  readonly esDashboard = computed(() =>
    this.router.url.startsWith('/dashboard') || this.router.url === '/'
  );

  irAlDashboard(): void {
    this.router.navigate(['/dashboard']);
  }

  volver(): void {
    const f = this.feature();
    this.router.navigate(['/'], { queryParams: { proyecto: f?.proyecto_id } });
  }

  // ── Notificaciones ──────────────────────────────────────────────────────────

  readonly notifPanelOpen = signal(false);

  toggleNotifPanel(): void {
    this.notifPanelOpen.update((open) => !open);
  }

  @HostListener('document:click', ['$event'])
  onDocumentClick(e: MouseEvent): void {
    const target = e.target as HTMLElement;
    if (!target.closest('.notif-wrap')) {
      if (this.notifPanelOpen()) this.toastSvc.markAllRead();
      this.notifPanelOpen.set(false);
    }
  }

  tiempoRelativo(date: Date): string {
    const diff = Math.floor((Date.now() - date.getTime()) / 1000);
    if (diff < 60)   return 'Ahora';
    if (diff < 3600) return `Hace ${Math.floor(diff / 60)} min`;
    if (diff < 86400) return `Hace ${Math.floor(diff / 3600)} h`;
    return `Hace ${Math.floor(diff / 86400)} d`;
  }
}
