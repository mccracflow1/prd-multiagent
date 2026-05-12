import { Injectable, OnDestroy } from '@angular/core';
import { Observable, Subject } from 'rxjs';

export interface WsMessage {
  tipo: string;
  [key: string]: unknown;
}

/** Mensaje sintético emitido por el servicio cuando el WS reabre tras una caída. */
export const WS_RECONECTADO = '__reconectado__';

/**
 * Conecta a un WebSocket paramétrico (URL base pasada en connect()).
 * Reintenta automáticamente con backoff lineal en caso de caída.
 * Reutilizable para Grafo 0 (puerto 8002) y Grafo 1 (puerto 8003).
 */
@Injectable({ providedIn: 'root' })
export class WebSocketService implements OnDestroy {
  private socket: WebSocket | null = null;
  private messages$ = new Subject<WsMessage>();
  private retrySub?: ReturnType<typeof setTimeout>;
  private retryDelay = 2000;
  private maxRetryDelay = 30000;
  private activeFeatureId: string | null = null;
  private activeBaseUrl: string | null = null;
  private activeWsPath: string | null = null;
  private destroyed = false;

  /**
   * Abre la conexión WS para una feature.
   * @param featureId  ID de la feature
   * @param baseUrl    Base HTTP del servicio (ej. 'http://localhost:8002').
   *                   Se convierte a ws:// automáticamente.
   */
  private connectionCount = 0; // cuántas veces se ha abierto el socket

  connect(featureId: string, baseUrl: string, wsPathPrefix = '/ws/features/'): Observable<WsMessage> {
    this.disconnect();
    this.activeFeatureId = featureId;
    this.activeBaseUrl = baseUrl;
    this.activeWsPath = wsPathPrefix;
    this.destroyed = false;
    this.connectionCount = 0;
    this.openSocket(featureId, baseUrl, wsPathPrefix);
    return this.messages$.asObservable();
  }

  /** Cierra la conexión activa y cancela reintentos. */
  disconnect(): void {
    if (this.retrySub) {
      clearTimeout(this.retrySub);
      this.retrySub = undefined;
    }
    if (this.socket) {
      this.socket.onclose = null; // evitar reintento al cerrar manualmente
      this.socket.close();
      this.socket = null;
    }
    this.retryDelay = 2000;
  }

  ngOnDestroy(): void {
    this.destroyed = true;
    this.disconnect();
    this.messages$.complete();
  }

  private openSocket(featureId: string, baseUrl: string, wsPathPrefix = '/ws/features/'): void {
    const wsBase = baseUrl.replace(/^http/, 'ws');
    const url = `${wsBase}${wsPathPrefix}${featureId}`;

    try {
      this.socket = new WebSocket(url);
    } catch {
      this.scheduleRetry(featureId, baseUrl, wsPathPrefix);
      return;
    }

    this.socket.onopen = () => {
      this.connectionCount++;
      this.retryDelay = 2000; // reset backoff en éxito
      // Si es una reconexión (no la primera apertura), avisar al componente
      if (this.connectionCount > 1) {
        this.messages$.next({ tipo: WS_RECONECTADO });
      }
    };

    this.socket.onmessage = (event: MessageEvent) => {
      try {
        const data: WsMessage = JSON.parse(event.data as string);
        this.messages$.next(data);
      } catch {
        // mensaje no JSON — ignorar
      }
    };

    this.socket.onerror = () => {
      // onclose se disparará a continuación; el retry va allí
    };

    this.socket.onclose = () => {
      this.socket = null;
      if (!this.destroyed && this.activeFeatureId === featureId && this.activeBaseUrl === baseUrl) {
        this.scheduleRetry(featureId, baseUrl, wsPathPrefix);
      }
    };
  }

  private scheduleRetry(featureId: string, baseUrl: string, wsPathPrefix = '/ws/features/'): void {
    this.retrySub = setTimeout(() => {
      if (!this.destroyed && this.activeFeatureId === featureId && this.activeBaseUrl === baseUrl) {
        this.openSocket(featureId, baseUrl, wsPathPrefix);
        this.retryDelay = Math.min(this.retryDelay * 1.5, this.maxRetryDelay);
      }
    }, this.retryDelay);
  }
}
