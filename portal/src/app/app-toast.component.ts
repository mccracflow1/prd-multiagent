import { Component, inject, signal } from '@angular/core';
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
          <span class="toast-icon">{{ toast.tipo === 'error' ? '✕' : toast.tipo === 'success' ? '✓' : '◌' }}</span>
          <div class="toast-body">
            <p class="toast-msg">{{ toast.mensaje }}</p>
            @if (toast.detail) {
              @if (expandedId() === toast.id) {
                <p class="toast-detail">{{ toast.detail }}</p>
                <button class="toast-expand" (click)="collapse()">▲ Contraer</button>
              } @else {
                <p class="toast-detail toast-detail-ellipsis">{{ toast.detail }}</p>
                <button class="toast-expand" (click)="expand(toast.id)">▼ Ver más</button>
              }
            }
          </div>
          <button class="toast-close" (click)="toastSvc.dismiss(toast.id)" aria-label="Cerrar">✕</button>
        </div>
      }
    </div>
  `,
  styles: [`
    .toast-container {
      position: fixed;
      bottom: 24px;
      right: 24px;
      z-index: 9999;
      display: flex;
      flex-direction: column;
      gap: 10px;
      max-width: 420px;
    }
    .toast {
      display: flex;
      align-items: flex-start;
      gap: 10px;
      padding: 14px 16px;
      border-radius: 8px;
      background: #1e1e2e;
      color: #cdd6f4;
      box-shadow: 0 4px 16px rgba(0,0,0,0.5);
      font-size: 13px;
      animation: toast-in 0.2s ease;
      border-left: 4px solid;
      max-width: 420px;
    }
    .toast-error { border-left-color: #f38ba8; }
    .toast-success { border-left-color: #a6e3a1; }
    .toast-info { border-left-color: #89b4fa; }
    .toast-icon { font-size: 16px; flex-shrink: 0; margin-top: 2px; }
    .toast-body { flex: 1; min-width: 0; }
    .toast-msg { font-weight: 600; margin: 0 0 4px; word-break: break-word; }
    .toast-detail {
      margin: 0;
      opacity: 0.75;
      font-size: 12px;
      white-space: pre-wrap;
      word-break: break-all;
    }
    .toast-detail-ellipsis {
      overflow: hidden;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
    }
    .toast-expand {
      background: none;
      border: none;
      color: #89b4fa;
      cursor: pointer;
      padding: 2px 0 0;
      font-size: 11px;
      margin-top: 2px;
    }
    .toast-close {
      background: none;
      border: none;
      color: inherit;
      cursor: pointer;
      padding: 0;
      font-size: 12px;
      opacity: 0.5;
      flex-shrink: 0;
      align-self: flex-start;
    }
    @keyframes toast-in {
      from { opacity: 0; transform: translateY(12px); }
      to { opacity: 1; transform: translateY(0); }
    }
  `],
})
export class ToastComponent {
  toastSvc = inject(ToastService);
  private _expandedId = signal<number | null>(null);

  expand(id: number): void {
    this._expandedId.set(id);
  }

  collapse(): void {
    this._expandedId.set(null);
  }

  expandedId() {
    return this._expandedId();
  }
}
