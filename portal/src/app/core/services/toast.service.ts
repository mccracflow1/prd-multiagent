import { Injectable, signal, computed } from '@angular/core';

export type ToastTipo = 'success' | 'error' | 'info' | 'warning';

export interface Toast {
  id: number;
  tipo: ToastTipo;
  mensaje: string;
  detail?: string;
  timestamp: Date;
}

export interface NotifHistorial extends Toast {
  leida: boolean;
}

const HISTORY_KEY = 'bss-notif-history';
const MAX_HISTORY = 20;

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
  if (!detail && typeof err.error === 'string' && err.error.trim()) detail = err.error.trim();
  if (!detail && err.message) detail = err.message;
  if (status && statusText) mensaje = `${status} ${statusText}`;
  else if (status) mensaje = `HTTP ${status}`;
  else mensaje = 'Error de conexión';

  return { mensaje, detail };
}

function loadHistory(): NotifHistorial[] {
  try {
    const raw = localStorage.getItem(HISTORY_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as NotifHistorial[];
    // Restaurar Date objects
    return parsed.map((n) => ({ ...n, timestamp: new Date(n.timestamp) }));
  } catch {
    return [];
  }
}

function saveHistory(history: NotifHistorial[]): void {
  try {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(history.slice(0, MAX_HISTORY)));
  } catch { /* quota exceeded — ignorar */ }
}

@Injectable({ providedIn: 'root' })
export class ToastService {
  private _contador = 0;

  private readonly _toasts = signal<Toast[]>([]);
  readonly toasts = this._toasts.asReadonly();
  readonly count = computed(() => this._toasts().length);

  private readonly _history = signal<NotifHistorial[]>(loadHistory());
  readonly history = this._history.asReadonly();
  readonly unreadCount = computed(() => this._history().filter((n) => !n.leida).length);

  private mostrar(tipo: ToastTipo, mensaje: string, detail?: string, duracion = 5000): void {
    const id = ++this._contador;
    const timestamp = new Date();

    // Toast activo (auto-dismiss)
    this._toasts.update((t) => [...t, { id, tipo, mensaje, detail, timestamp }]);
    setTimeout(() => this.dismiss(id), duracion);

    // Historial persistente
    const notif: NotifHistorial = { id, tipo, mensaje, detail, timestamp, leida: false };
    this._history.update((h) => {
      const updated = [notif, ...h].slice(0, MAX_HISTORY);
      saveHistory(updated);
      return updated;
    });
  }

  success(mensaje: string, detail?: string): void  { this.mostrar('success', mensaje, detail); }
  error(mensaje: string, detail?: string): void    { this.mostrar('error', mensaje, detail, 7000); }
  info(mensaje: string, detail?: string): void     { this.mostrar('info', mensaje, detail); }
  warning(mensaje: string, detail?: string): void  { this.mostrar('warning', mensaje, detail, 6000); }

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

  markAllRead(): void {
    this._history.update((h) => {
      const updated = h.map((n) => ({ ...n, leida: true }));
      saveHistory(updated);
      return updated;
    });
  }

  clearHistory(): void {
    this._history.set([]);
    localStorage.removeItem(HISTORY_KEY);
  }
}
