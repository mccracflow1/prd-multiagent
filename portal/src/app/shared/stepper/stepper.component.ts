import {
  Component,
  computed,
  effect,
  inject,
  input,
  OnInit,
  signal,
} from '@angular/core';
import { Router } from '@angular/router';
import { STEPPER_NODES, StepperNode } from '../../core/models/domain';

type NodeState = 'done' | 'active' | 'pending';

interface NodeViewModel extends StepperNode {
  state: NodeState;
}

const STORAGE_KEY = 'bss-stepper-collapsed';

@Component({
  selector: 'app-stepper',
  standalone: true,
  template: `
    <div class="stepper" [class.stepper-collapsed]="collapsed()">

      <!-- Header: label PROGRESO + botón colapsar en la misma fila -->
      <div class="stepper-header">
        @if (!collapsed()) {
          <span class="stepper-header-label">PROGRESO</span>
        }
        <button
          class="btn-collapse"
          (click)="toggleCollapsed()"
          [title]="collapsed() ? 'Expandir panel de progreso' : 'Colapsar panel de progreso'"
          aria-label="Alternar panel de progreso"
        >
          @if (collapsed()) {
            <svg width="14" height="14" viewBox="0 0 16 16" fill="none">
              <path d="M6 3l5 5-5 5" stroke="currentColor" stroke-width="1.7"
                    stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          } @else {
            <svg width="14" height="14" viewBox="0 0 16 16" fill="none">
              <path d="M10 3L5 8l5 5" stroke="currentColor" stroke-width="1.7"
                    stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          }
        </button>
      </div>

      <!-- Track con línea continua de fondo -->
      <div
        class="stepper-track"
        [style.--progress-pct]="progressPct()"
      >
        @for (node of nodeStates(); track node.index; let i = $index) {

          <!-- Espacio extra antes de cada fase big (excepto la primera) -->
          @if (node.big && i > 0) {
            <div class="group-gap"></div>
          }

          <!-- Fila: barra activo + nodo + etiqueta -->
          <div
            class="phase-row"
            [class.phase-row-big]="node.big"
            [class.phase-row-small]="!node.big"
            [class.phase-row-active]="node.state === 'active'"
          >
            @if (node.state === 'active' && node.big) {
              <div class="active-bar"></div>
            }

            <button
              class="node"
              [class.node-big]="node.big"
              [class.node-small]="!node.big"
              [class.node-done]="node.state === 'done'"
              [class.node-active]="node.state === 'active'"
              [class.node-pending]="node.state === 'pending'"
              [class.node-pulse]="node.state === 'active' && node.big"
              [disabled]="node.state === 'pending'"
              [title]="collapsed() || !node.big
                ? node.label + (node.state === 'done' ? ' — completado' : node.state === 'active' ? ' — activo' : ' — pendiente')
                : ''"
              [attr.aria-label]="node.label + ' (' + node.state + ')'"
              (click)="onNodeClick(node)"
            >
              @if (node.big) {
                @if (node.state === 'done') {
                  <svg width="11" height="11" viewBox="0 0 12 12" fill="none">
                    <path d="M2 6l3 3 5-5" stroke="currentColor" stroke-width="2"
                          stroke-linecap="round" stroke-linejoin="round"/>
                  </svg>
                } @else if (node.state === 'active') {
                  <span class="icon-dot"></span>
                }
              } @else {
                @if (node.state === 'done') {
                  <svg width="6" height="6" viewBox="0 0 8 8" fill="none">
                    <path d="M1.5 4l2 2 3-3" stroke="currentColor" stroke-width="1.8"
                          stroke-linecap="round" stroke-linejoin="round"/>
                  </svg>
                }
              }
            </button>

            @if (!collapsed()) {
              <span
                class="phase-label"
                [class.lbl-big]="node.big"
                [class.lbl-done]="node.state === 'done'"
                [class.lbl-active]="node.state === 'active'"
                [class.lbl-pending]="node.state === 'pending'"
              >{{ node.label }}</span>
            }
          </div>
        }
      </div>

    </div>
  `,
  styles: [`

    /* ── Contenedor principal ─────────────────────────────────────────────── */
    :host { display: contents; }

    .stepper {
      display: flex;
      flex-direction: column;
      align-items: stretch;
      width: 200px;
      min-width: 200px;
      height: 100%;
      background: var(--bg-surface);
      border-right: 1px solid var(--glass-border);
      padding: 0;
      flex-shrink: 0;
      overflow: hidden;
      transition: width 0.28s cubic-bezier(0.4, 0, 0.2, 1),
                  min-width 0.28s cubic-bezier(0.4, 0, 0.2, 1);
    }

    /* Light: fondo blanco puro */
    :host-context(body.light) .stepper {
      background: #ffffff;
      border-right-color: #e2e8f0;
    }

    .stepper-collapsed {
      width: 52px;
      min-width: 52px;
    }

    /* ── Header: alineado con el chat-topbar (48px) ─────────────────────── */
    .stepper-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      height: 48px;
      padding: 0 8px 0 16px;
      flex-shrink: 0;
      background: var(--nav-blur-bg);
      backdrop-filter: blur(20px);
      -webkit-backdrop-filter: blur(20px);
      border-bottom: 1px solid var(--glass-border);
    }

    .stepper-collapsed .stepper-header {
      justify-content: center;
      padding: 0;
    }

    :host-context(body.light) .stepper-header {
      background: rgba(255, 255, 255, 0.88);
      border-bottom-color: #e2e8f0;
    }

    .stepper-header-label {
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.13em;
      color: var(--tx-faint);
      text-transform: uppercase;
      user-select: none;
    }

    :host-context(body.light) .stepper-header-label { color: #a8bccc; }

    /* Botón colapsar — ícono solo, sin borde ni fondo en reposo */
    .btn-collapse {
      display: flex;
      align-items: center;
      justify-content: center;
      width: 24px;
      height: 24px;
      padding: 0;
      background: transparent;
      border: none;
      border-radius: 6px;
      cursor: pointer;
      color: var(--tx-faint);
      flex-shrink: 0;
      transition: color 0.15s, background 0.15s;
    }

    .btn-collapse:hover {
      color: var(--tx-2nd);
      background: var(--btn-sec-bg);
    }

    :host-context(body.light) .btn-collapse       { color: #a8bccc; }
    :host-context(body.light) .btn-collapse:hover  { color: #4b637a; background: #edf1f9; }

    /* ── Track con línea continua ─────────────────────────────────────────── */
    .stepper-track {
      position: relative;
      flex: 1;
      display: flex;
      flex-direction: column;
      overflow-y: auto;
      overflow-x: hidden;
      padding-top: 16px;
      padding-bottom: 8px;
      scrollbar-width: thin;
      scrollbar-color: var(--bdr-sub) transparent;
    }

    /*
      Línea continua — pseudoelemento absoluto que recorre todo el track.
      Centro horizontal = padding-left (16px) + node-big/2 (14px) = 30px.
      Usamos left: 29px para que quede 1px a la izquierda del centro (visual más natural).
      El gradiente divide la línea en azul (done) y gris (pending) en --progress-pct.
    */
    .stepper-track::before {
      content: '';
      position: absolute;
      left: 29px;
      top: 19px;    /* desde el centro del primer nodo big */
      bottom: 19px; /* hasta el centro del último nodo */
      width: 1.5px;
      border-radius: 1px;
      pointer-events: none;
      z-index: 0;
      background: linear-gradient(
        to bottom,
        rgba(147, 197, 253, 0.55) 0%,
        rgba(147, 197, 253, 0.55) var(--progress-pct, 0%),
        rgba(71, 85, 105, 0.22)   var(--progress-pct, 0%),
        rgba(71, 85, 105, 0.22)   100%
      );
    }

    :host-context(body.light) .stepper-track::before {
      background: linear-gradient(
        to bottom,
        rgba(59, 130, 246, 0.45) 0%,
        rgba(59, 130, 246, 0.45) var(--progress-pct, 0%),
        #e2e8f0                  var(--progress-pct, 0%),
        #e2e8f0                  100%
      );
    }

    /* Línea centrada en modo colapsado */
    .stepper-collapsed .stepper-track::before {
      left: calc(26px - 1px); /* 52px/2 - 1px */
    }

    /* ── Separador de grupo ───────────────────────────────────────────────── */
    .group-gap {
      height: 12px;
      flex-shrink: 0;
    }

    /* ── Fila fase ────────────────────────────────────────────────────────── */
    .phase-row {
      display: flex;
      flex-direction: row;
      align-items: center;
      gap: 10px;
      flex-shrink: 0;
      box-sizing: border-box;
      position: relative;
      z-index: 1;
    }

    .phase-row-big   { padding: 5px 16px;          min-height: 38px; }
    .phase-row-small { padding: 3px 16px 3px 48px; min-height: 26px; }

    /* Línea horizontal que conecta la línea vertical con el nodo small */
    .phase-row-small::before {
      content: '';
      position: absolute;
      left: 29px;
      top: 50%;
      width: 19px;
      height: 1.5px;
      background: rgba(71, 85, 105, 0.22);
      transform: translateY(-50%);
      pointer-events: none;
      z-index: 0;
      border-radius: 1px;
    }

    /* Más intensa cuando el sub-paso está completado */
    .phase-row-small:has(.node-done)::before {
      background: rgba(147, 197, 253, 0.55);
    }

    :host-context(body.light) .phase-row-small::before {
      background: #e2e8f0;
    }
    :host-context(body.light) .phase-row-small:has(.node-done)::before {
      background: rgba(59, 130, 246, 0.45);
    }

    /* Ocultar en colapsado — sin espacio ni etiqueta */
    .stepper-collapsed .phase-row-small::before {
      display: none;
    }

    .phase-row-active {
      background: rgba(147, 197, 253, 0.06);
    }
    :host-context(body.light) .phase-row-active {
      background: rgba(59, 130, 246, 0.05);
    }

    .stepper-collapsed .phase-row-big,
    .stepper-collapsed .phase-row-small {
      padding: 5px 0;
      justify-content: center;
    }

    /* ── Barra lateral activo ─────────────────────────────────────────────── */
    .active-bar {
      position: absolute;
      left: 0; top: 6px; bottom: 6px;
      width: 3px;
      border-radius: 0 2px 2px 0;
      background: var(--tag-blue-txt);
      opacity: 0.85;
    }
    :host-context(body.light) .active-bar {
      background: #3b82f6;
      opacity: 1;
    }

    /* ── Nodo base ────────────────────────────────────────────────────────── */
    .node {
      border-radius: 50%;
      border: 1.5px solid transparent;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 0;
      flex-shrink: 0;
      position: relative;
      z-index: 1;
      cursor: pointer;
      background: transparent;
      transition: background 0.2s, border-color 0.2s, box-shadow 0.2s, transform 0.15s;
    }

    .node-big   { width: 28px; height: 28px; }
    .node-small { width: 10px; height: 10px; }

    /* ═══ DARK ════════════════════════════════════════════════════════════ */

    /* done big */
    .node-big.node-done {
      background: var(--tag-blue-bg);
      border-color: rgba(147, 197, 253, 0.35);
      color: var(--tag-blue-txt);
    }
    .node-big.node-done:hover:not(:disabled) {
      border-color: var(--tag-blue-txt);
      transform: scale(1.07);
      box-shadow: 0 0 0 3px rgba(147, 197, 253, 0.12);
    }

    /* done small */
    .node-small.node-done {
      background: rgba(147, 197, 253, 0.45);
      border-color: transparent;
    }

    /* active big */
    .node-big.node-active {
      background: var(--bg-surface);
      border-color: var(--tag-blue-txt);
      color: var(--tag-blue-txt);
      box-shadow: 0 0 0 3px rgba(147, 197, 253, 0.12);
    }
    .node-big.node-active:hover:not(:disabled) {
      box-shadow: 0 0 0 5px rgba(147, 197, 253, 0.18);
    }

    /* active small */
    .node-small.node-active {
      background: var(--tag-blue-txt);
      border-color: transparent;
    }

    /* pending big */
    .node-big.node-pending {
      background: var(--bg-surface);
      border-color: var(--tx-muted);
      border-style: dashed;
      color: var(--tx-faint);
      opacity: 0.55;
      cursor: not-allowed;
    }

    /* pending small */
    .node-small.node-pending {
      background: transparent;
      border-width: 1.5px;
      border-style: dashed;
      border-color: var(--tx-muted);
      opacity: 0.5;
      cursor: not-allowed;
    }

    /* ═══ LIGHT ═══════════════════════════════════════════════════════════ */

    :host-context(body.light) .node-big.node-done {
      background: #dbeafe;
      border-color: #93c5fd;
      color: #1d4ed8;
    }
    :host-context(body.light) .node-big.node-done:hover:not(:disabled) {
      background: #bfdbfe;
      border-color: #3b82f6;
      transform: scale(1.07);
      box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.15);
    }

    :host-context(body.light) .node-small.node-done {
      background: #93c5fd;
      border-color: transparent;
      opacity: 1;
    }

    :host-context(body.light) .node-big.node-active {
      background: #ffffff;
      border-color: #3b82f6;
      color: #1d4ed8;
      box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.15);
    }

    :host-context(body.light) .node-small.node-active {
      background: #3b82f6;
      border-color: transparent;
    }

    :host-context(body.light) .node-big.node-pending {
      background: #ffffff;
      border-color: #cbd5e1;
      border-style: dashed;
      color: #94a3b8;
      opacity: 0.75;
    }

    :host-context(body.light) .node-small.node-pending {
      background: transparent;
      border-color: #cbd5e1;
      border-style: dashed;
      opacity: 0.75;
    }

    /* ── Pulse ────────────────────────────────────────────────────────────── */
    .node-pulse { animation: pulse-dark 2.5s ease-out infinite; }

    @keyframes pulse-dark {
      0%   { box-shadow: 0 0 0 3px rgba(147, 197, 253, 0.15); }
      60%  { box-shadow: 0 0 0 9px rgba(147, 197, 253, 0);    }
      100% { box-shadow: 0 0 0 3px rgba(147, 197, 253, 0.15); }
    }

    :host-context(body.light) .node-pulse { animation: pulse-light 2.5s ease-out infinite; }

    @keyframes pulse-light {
      0%   { box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.18); }
      60%  { box-shadow: 0 0 0 9px rgba(59, 130, 246, 0);    }
      100% { box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.18); }
    }

    /* ── Punto interior nodo active ───────────────────────────────────────── */
    .icon-dot {
      width: 7px; height: 7px;
      border-radius: 50%;
      background: var(--tag-blue-txt);
      flex-shrink: 0;
    }
    :host-context(body.light) .icon-dot { background: #3b82f6; }

    /* ── Etiquetas ────────────────────────────────────────────────────────── */
    .phase-label {
      font-size: 11.5px;
      font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', sans-serif;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      line-height: 1.3;
      flex: 1;
      min-width: 0;
      transition: color 0.2s, opacity 0.2s;
    }

    .phase-label.lbl-big { font-size: 12px; letter-spacing: -0.01em; }

    /* Dark */
    .lbl-done    { color: var(--tx-muted);  font-weight: 400; }
    .lbl-active  { color: var(--tx-hi);     font-weight: 600; }
    .lbl-pending { color: var(--tx-faint);  font-weight: 400; opacity: 0.65; }

    /* Light */
    :host-context(body.light) .lbl-done    { color: #7a95ad; }
    :host-context(body.light) .lbl-active  { color: #1e3a5f; }
    :host-context(body.light) .lbl-pending { color: #94a3b8; opacity: 1; }

    /* ── Botón colapsar — estilos adicionales colapsado ──────────────────── */
    .stepper-collapsed .btn-collapse {
      margin: 0;
    }

  `],
})
export class StepperComponent implements OnInit {
  featureId         = input.required<string>();
  currentStateIndex = input.required<number>();

  private router = inject(Router);

  collapsed = signal(
    typeof localStorage !== 'undefined'
      ? localStorage.getItem(STORAGE_KEY) === 'true'
      : false
  );

  constructor() {
    effect(() => {
      const val = this.collapsed();
      if (typeof localStorage !== 'undefined') {
        localStorage.setItem(STORAGE_KEY, String(val));
      }
    });
  }

  ngOnInit(): void {
    if (typeof window !== 'undefined' && window.innerWidth < 1400) {
      this.collapsed.set(true);
    }
  }

  nodeStates = computed<NodeViewModel[]>(() => {
    const idx = this.currentStateIndex();
    return STEPPER_NODES.map(n => ({
      ...n,
      state: idx > n.index ? 'done'
           : idx === n.index ? 'active'
           : 'pending',
    }));
  });

  /**
   * Porcentaje de progreso para el gradiente de la línea continua.
   * 0% = todo gris, 100% = todo azul.
   */
  progressPct = computed(() => {
    const nodes = this.nodeStates();
    const activeIdx = nodes.findIndex(n => n.state === 'active');
    if (activeIdx <= 0) return '0%';
    if (activeIdx >= nodes.length - 1) return '100%';
    return `${Math.round((activeIdx / (nodes.length - 1)) * 100)}%`;
  });

  toggleCollapsed(): void {
    this.collapsed.set(!this.collapsed());
  }

  onNodeClick(node: NodeViewModel): void {
    if (node.state === 'pending') return;
    if (node.state === 'done') {
      this.router.navigate([node.route, this.featureId()], { queryParams: { historial: 'true' } });
    } else {
      this.router.navigate([node.route, this.featureId()]);
    }
  }
}
