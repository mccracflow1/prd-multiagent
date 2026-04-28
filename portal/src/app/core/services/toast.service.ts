import { Injectable, signal, computed } from '@angular/core';

export type ToastTipo = 'success' | 'error' | 'info';

export interface Toast {
  id: number;
  tipo: ToastTipo;
  mensaje: string;
  detail?: string;
  timestamp: Date;
}

function extraerError(e: unknown): { mensaje: string; detail: string } {
  const err = e as { status?: number; statusText?: string; error?: unknown; message?: string };

  const status = err.status;
  const statusText = err.statusText;

  let detail = '';
  let mensaje = '';

  if (err.error && typeof err.error === 'object') {
    const body = err.error as Record<string, unknown>;
    detail = String(body['detail'] ?? body['message'] ?? body['error'] ?? '');
  }

  if (!detail && typeof err.error === 'string' && err.error.trim()) {
    detail = err.error.trim();
  }

  if (!detail && err.message) {
    detail = err.message;
  }

  if (status && statusText) {
    mensaje = `${status} ${statusText}`;
  } else if (status) {
    mensaje = `HTTP ${status}`;
  } else {
    mensaje = 'Error de conexión';
  }

  return { mensaje, detail };
}

@Injectable({ providedIn: 'root' })
export class ToastService {
  private _contador = 0;

  private readonly _toasts = signal<Toast[]>([]);
  readonly toasts = this._toasts.asReadonly();

  readonly count = computed(() => this._toasts().length);

  private mostrar(tipo: ToastTipo, mensaje: string, detail?: string, duracion = 5000): void {
    const id = ++this._contador;
    this._toasts.update((t) => [...t, { id, tipo, mensaje, detail, timestamp: new Date() }]);
    setTimeout(() => this.dismiss(id), duracion);
  }

  success(mensaje: string, detail?: string): void {
    this.mostrar('success', mensaje, detail);
  }

  error(mensaje: string, detail?: string): void {
    this.mostrar('error', mensaje, detail, 7000);
  }

  info(mensaje: string, detail?: string): void {
    this.mostrar('info', mensaje, detail);
  }

  fromHttpError(e: unknown, mensajeFallback: string): void {
    const { mensaje, detail } = extraerError(e);
    this.error(mensajeFallback, detail || mensaje);
  }

  dismiss(id: number): void {
    this._toasts.update((t) => t.filter((x) => x.id !== id));
  }

  dismissAll(): void {
    this._toasts.set([]);
  }
}
