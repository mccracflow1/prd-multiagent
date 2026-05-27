import {
  Component,
  ChangeDetectionStrategy,
  computed,
  inject,
  input,
  signal,
  OnInit,
  OnDestroy,
} from '@angular/core';
import { Router, ActivatedRoute } from '@angular/router';
import { Subscription } from 'rxjs';
import { map } from 'rxjs/operators';

import { AuthService } from '../../core/services/auth.service';
import { ThemeService } from '../../core/services/theme.service';
import { NavigationStateService } from '../../core/services/navigation-state.service';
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

  readonly themeSvc = inject(ThemeService);
  private readonly authSvc = inject(AuthService);
  private readonly navSvc = inject(NavigationStateService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);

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
}
