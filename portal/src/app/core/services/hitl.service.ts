import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import {
  InterruptHITL,
  InterruptResponder,
  HITLPRDRequest,
  HITLPRDResponse,
  LanzarPRDRequest,
  LanzarPRDResponse,
  PRD,
} from '../models/domain';

@Injectable({ providedIn: 'root' })
export class HitlService {
  private readonly apiUrl = environment.apiUrl;
  private readonly grafo0 = environment.grafo0Url;
  private readonly grafo1 = environment.grafo1Url;
  private readonly grafo2 = environment.grafo2Url;
  private readonly grafo3 = environment.grafo3Url;
  private readonly grafo4 = environment.grafo4Url;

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

  getSesionHistorialGrafo3(featureId: string): Observable<{
    interrupts: InterruptHITL[];
  }> {
    return this.http.get<{
      interrupts: InterruptHITL[];
    }>(`${this.grafo3}/features/${featureId}/sesion-historial`);
  }

  // ── Grafo 4 ────────────────────────────────────────────────────────────────

  /** Lanza el Grafo 4 a través del backend central.
   *  El backend central transiciona la feature a GENERANDO_PRD y delega
   *  el arranque al Grafo 4; devuelve el prd_id generado por el grafo.
   */
  lanzarPRD(body: LanzarPRDRequest): Observable<LanzarPRDResponse> {
    return this.http.post<LanzarPRDResponse>(
      `${this.apiUrl}/features/${body.feature_id}/iniciar-generacion-prd`,
      { hu_ids: body.hu_ids },
    );
  }

  /** Retorna el interrupt activo (PRD_REVISION) para un PRD. */
  getInterruptActivoGrafo4(prdId: string): Observable<InterruptHITL | null> {
    return this.http.get<InterruptHITL | null>(
      `${this.grafo4}/prds/${prdId}/hitl/activo`
    );
  }

  getSesionHistorialGrafo4(prdId: string): Observable<{
    interrupts: InterruptHITL[];
  }> {
    return this.http.get<{
      interrupts: InterruptHITL[];
    }>(`${this.grafo4}/prds/${prdId}/sesion-historial`);
  }

  /** LT responde al interrupt PRD_REVISION. */
  responderGrafo4(prdId: string, data: HITLPRDRequest): Observable<HITLPRDResponse> {
    return this.http.post<HITLPRDResponse>(
      `${this.grafo4}/prds/${prdId}/hitl/responder`,
      data
    );
  }

  /** Retoma el Grafo 4 desde el último checkpoint (sin resetear estado). */
  continuarGrafo4(prdId: string): Observable<{ status: string; prd_id: string; mensaje: string }> {
    return this.http.post<{ status: string; prd_id: string; mensaje: string }>(
      `${this.grafo4}/prds/${prdId}/continuar`,
      {}
    );
  }

  /** Retorna los PRDs asociados a una feature, ordenados del más reciente al más antiguo. */
  getPrdsPorFeature(featureId: string): Observable<PRD[]> {
    return this.http.get<PRD[]>(`${this.apiUrl}/prds/?feature_id=${featureId}`);
  }

  /** Retorna un PRD por su ID. */
  getPRD(prdId: string): Observable<PRD> {
    return this.http.get<PRD>(`${this.apiUrl}/prds/${prdId}`);
  }
}

