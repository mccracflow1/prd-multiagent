import { Component, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ToastService } from './core/services/toast.service';

@Component({
  selector: 'app-toast',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="toast-container" role="region" aria-label="Notificaciones">
      @for (toast of toastSvc.toasts(); track toast.id) {
        <div class="toast toast-{{ toast.tipo }}" role="alert">

          <span class="toast-icon">
            @if (toast.tipo === 'success') {
              <svg width="15" height="15" viewBox="0 0 15 15" fill="none" aria-hidden="true">
                <circle cx="7.5" cy="7.5" r="6.5" stroke="currentColor" stroke-width="1.2"/>
                <path d="M4.5 7.5l2 2 4-4" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/>
              </svg>
            } @else if (toast.tipo === 'error') {
              <svg width="15" height="15" viewBox="0 0 15 15" fill="none" aria-hidden="true">
                <circle cx="7.5" cy="7.5" r="6.5" stroke="currentColor" stroke-width="1.2"/>
                <path d="M5.5 5.5l4 4M9.5 5.5l-4 4" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
              </svg>
            } @else if (toast.tipo === 'warning') {
              <svg width="15" height="15" viewBox="0 0 15 15" fill="none" aria-hidden="true">
                <path d="M7.5 2L13.5 13H1.5L7.5 2z" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/>
                <line x1="7.5" y1="6" x2="7.5" y2="9.5" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
                <circle cx="7.5" cy="11.5" r="0.6" fill="currentColor"/>
              </svg>
            } @else {
              <svg width="15" height="15" viewBox="0 0 15 15" fill="none" aria-hidden="true">
                <circle cx="7.5" cy="7.5" r="6.5" stroke="currentColor" stroke-width="1.2"/>
                <line x1="7.5" y1="6.5" x2="7.5" y2="10.5" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
                <circle cx="7.5" cy="4.5" r="0.6" fill="currentColor"/>
              </svg>
            }
          </span>

          <div class="toast-body">
            <p class="toast-msg">{{ toast.mensaje }}</p>
            @if (toast.detail) {
              <p class="toast-detail">{{ toast.detail }}</p>
            }
          </div>

          <button class="toast-close" (click)="toastSvc.dismiss(toast.id)" aria-label="Cerrar">
            <svg width="11" height="11" viewBox="0 0 11 11" fill="none" aria-hidden="true">
              <path d="M1.5 1.5l8 8M9.5 1.5l-8 8" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>
            </svg>
          </button>

        </div>
      }
    </div>
  `,
  styles: [`
    .toast-container {
      position: fixed;
      bottom: 20px;
      right: 20px;
      z-index: 9999;
      display: flex;
      flex-direction: column;
      gap: 8px;
      width: 360px;
      pointer-events: none;
    }
    .toast {
      pointer-events: all;
      display: flex;
      align-items: flex-start;
      gap: 10px;
      padding: 12px 14px;
      border-radius: 10px;
      background: var(--bg-surface);
      color: var(--tx-body);
      border: 1px solid var(--bdr);
      border-left: 3px solid var(--bdr);
      box-shadow: 0 4px 16px rgba(0,0,0,0.10), 0 1px 3px rgba(0,0,0,0.06);
      font-size: 13px;
      font-family: var(--font-ui, inherit);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      animation: toast-in 0.18s cubic-bezier(.16,1,.3,1) both;
      max-width: 360px;
    }
    .toast-success { border-left-color: var(--green-base, #16a34a); }
    .toast-success .toast-icon { color: var(--green-base, #16a34a); }
    .toast-error   { border-left-color: #dc2626; }
    .toast-error   .toast-icon { color: #dc2626; }
    .toast-warning { border-left-color: #d97706; }
    .toast-warning .toast-icon { color: #d97706; }
    .toast-info    { border-left-color: var(--blue-base, #2563eb); }
    .toast-info    .toast-icon { color: var(--blue-base, #2563eb); }

    .toast-icon {
      flex-shrink: 0;
      margin-top: 1px;
      display: flex;
      align-items: center;
    }
    .toast-body { flex: 1; min-width: 0; }
    .toast-msg {
      font-weight: 600;
      margin: 0 0 2px;
      color: var(--tx-body);
      word-break: break-word;
      line-height: 1.4;
    }
    .toast-detail {
      margin: 0;
      color: var(--tx-2nd);
      font-size: 11.5px;
      line-height: 1.4;
      word-break: break-word;
      overflow: hidden;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
    }
    .toast-close {
      background: none;
      border: none;
      color: var(--tx-muted);
      cursor: pointer;
      padding: 1px;
      flex-shrink: 0;
      align-self: flex-start;
      display: flex;
      align-items: center;
      border-radius: 4px;
      transition: color 0.12s, background 0.12s;
    }
    .toast-close:hover {
      color: var(--tx-body);
      background: var(--btn-sec-hvr, rgba(0,0,0,0.06));
    }
    @keyframes toast-in {
      from { opacity: 0; transform: translateY(8px) scale(0.97); }
      to   { opacity: 1; transform: translateY(0) scale(1); }
    }
  `],
})
export class ToastComponent {
  toastSvc = inject(ToastService);
}
