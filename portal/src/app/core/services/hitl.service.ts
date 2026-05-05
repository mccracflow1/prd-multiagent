import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { InterruptHITL, InterruptResponder } from '../models/domain';

@Injectable({ providedIn: 'root' })
export class HitlService {
  private readonly grafo0 = environment.grafo0Url;
  private readonly grafo1 = environment.grafo1Url;
  private readonly grafo2 = environment.grafo2Url;
  private readonly grafo3 = environment.grafo3Url;

  constructor(private http: HttpClient) {}

  // ── Grafo 0 ────────────────────────────────────────────────────────────────

  getInterruptActivo(featureId: string): Observable<InterruptHITL | null> {
    return this.http.get<InterruptHITL | null>(
      `${this.grafo0}/features/${featureId}/hitl/activo`
    );
  }

  responder(featureId: string, data: InterruptResponder): Observable<InterruptHITL> {
    return this.http.post<InterruptHITL>(
      `${this.grafo0}/features/${featureId}/hitl/responder`,
      data
    );
  }

  lanzarGrafo0(featureId: string, payload: {
    titulo_idea: string;
    descripcion_idea: string;
    proyecto_id: string;
    lt_responsable_id?: string;
  }): Observable<{ status: string; thread_id?: string }> {
    return this.http.post<{ status: string; thread_id?: string }>(
      `${this.grafo0}/features/${featureId}/lanzar`,
      payload
    );
  }

  // ── Grafo 1 ────────────────────────────────────────────────────────────────

  getInterruptActivoGrafo1(featureId: string): Observable<InterruptHITL | null> {
    return this.http.get<InterruptHITL | null>(
      `${this.grafo1}/features/${featureId}/hitl/activo`
    );
  }

  responderGrafo1(featureId: string, data: {
    interrupt_id: string;
    tipo: 'RESPUESTA_TANDA' | 'CONFIRMAR_CIERRE' | 'SOLICITAR_AJUSTES';
    payload: Record<string, unknown>;
  }): Observable<{ status: string }> {
    return this.http.post<{ status: string }>(
      `${this.grafo1}/features/${featureId}/hitl/responder`,
      data
    );
  }

  getSesionHistorial(featureId: string): Observable<{
    sesion: Record<string, unknown> | null;
    tandas: Array<{ tanda: Record<string, unknown>; respuesta: Record<string, unknown> | null }>;
  }> {
    return this.http.get<{
      sesion: Record<string, unknown> | null;
      tandas: Array<{ tanda: Record<string, unknown>; respuesta: Record<string, unknown> | null }>;
    }>(`${this.grafo1}/features/${featureId}/sesion-historial`);
  }

  // ── Grafo 2 ────────────────────────────────────────────────────────────────

  getInterruptActivoGrafo2(featureId: string): Observable<InterruptHITL | null> {
    return this.http.get<InterruptHITL | null>(
      `${this.grafo2}/features/${featureId}/hitl/activo`
    );
  }

  responderGrafo2(featureId: string, data: {
    interrupt_id: string;
    tipo: 'RESPUESTA_TANDA' | 'CONFIRMAR_CIERRE' | 'SOLICITAR_AJUSTES';
    payload: Record<string, unknown>;
  }): Observable<{ status: string }> {
    return this.http.post<{ status: string }>(
      `${this.grafo2}/features/${featureId}/hitl/responder`,
      data
    );
  }

  getSesionHistorialGrafo2(featureId: string): Observable<{
    sesion: Record<string, unknown> | null;
    tandas: Array<{ tanda: Record<string, unknown>; respuesta: Record<string, unknown> | null }>;
  }> {
    return this.http.get<{
      sesion: Record<string, unknown> | null;
      tandas: Array<{ tanda: Record<string, unknown>; respuesta: Record<string, unknown> | null }>;
    }>(`${this.grafo2}/features/${featureId}/sesion-historial`);
  }

  // ── Grafo 3 ────────────────────────────────────────────────────────────────

  getInterruptActivoGrafo3(featureId: string): Observable<InterruptHITL | null> {
    return this.http.get<InterruptHITL | null>(
      `${this.grafo3}/features/${featureId}/hitl/activo`
    );
  }

  responderGrafo3(featureId: string, data: {
    interrupt_id: string;
    tipo: 'APROBAR_PLAN' | 'RECHAZAR_PLAN' | 'SOLICITAR_ITERACION' | 'APROBAR_HUS';
    payload: Record<string, unknown>;
  }): Observable<{ status: string }> {
    return this.http.post<{ status: string }>(
      `${this.grafo3}/features/${featureId}/hitl/responder`,
      data
    );
  }
}

