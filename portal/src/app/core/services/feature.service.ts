import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';
import { environment } from '../../../environments/environment';
import { Feature, FeatureCreate, ArtefactoMemoria, GiBorrador } from '../models/domain';

export interface EstadoUpdate {
  estado_flujo_feature: string;
  gi_artefacto_id?: string;
}

@Injectable({ providedIn: 'root' })
export class FeatureService {
  private readonly base = `${environment.apiUrl}/features`;

  constructor(private http: HttpClient) {}

  listar(proyectoId?: string): Observable<Feature[]> {
    let params = new HttpParams();
    if (proyectoId) params = params.set('proyecto_id', proyectoId);
    return this.http.get<Feature[]>(`${this.base}/`, { params });
  }

  obtener(id: string): Observable<Feature> {
    return this.http.get<Feature>(`${this.base}/${id}`);
  }

  crear(data: FeatureCreate): Observable<Feature> {
    return this.http.post<Feature>(`${this.base}/`, data);
  }

  transicionarEstado(id: string, data: EstadoUpdate): Observable<Feature> {
    return this.http.patch<Feature>(`${this.base}/${id}/estado`, data);
  }

  getDiagnostico(id: string): Observable<{ diagnostico: ArtefactoMemoria | null; comprension: ArtefactoMemoria | null }> {
    return this.http.get<{ diagnostico: ArtefactoMemoria | null; comprension: ArtefactoMemoria | null }>(
      `${this.base}/${id}/diagnostico`
    );
  }

  getDiagnosticoHistorial(id: string): Observable<{ diagnosticos: ArtefactoMemoria[]; comprensiones: ArtefactoMemoria[] }> {
    return this.http.get<{ diagnosticos: ArtefactoMemoria[]; comprensiones: ArtefactoMemoria[] }>(
      `${this.base}/${id}/diagnostico/historial`
    );
  }

  getGiBorrador(id: string): Observable<GiBorrador | null> {
    const params = new HttpParams().set('feature_id', id);
    return this.http.get<ArtefactoMemoria[]>(`${environment.apiUrl}/artefactos-memoria/`, { params }).pipe(
      map((artefactos) => {
        // Primero buscamos el artefacto GI_BORRADOR consolidado
        const giBorrador = artefactos.find(a => a.tipo_artefacto === 'GI_BORRADOR');
        const giRaw = giBorrador?.contenido as Record<string, unknown> | undefined;
        // El contenido real del GI puede estar en dos lugares según la versión del grafo:
        // - giRaw.feature.contenido  (Grafo 1 actual)
        // - giRaw directamente       (futuras versiones)
        const featureWrapped = giRaw?.['feature'] as Record<string, unknown> | undefined;
        const giContenido: Record<string, unknown> = (featureWrapped?.['contenido'] as Record<string, unknown>) ?? giRaw ?? {};

        // El contenido real rico del GI está en CONTEXTO_SESION -> contenido.contenido
        const sesiones = artefactos
          .filter(a => a.tipo_artefacto === 'CONTEXTO_SESION')
          .sort((a, b) => new Date(b.creado_en).getTime() - new Date(a.creado_en).getTime());

        let contenidoRico: Record<string, unknown> | null = null;
        if (sesiones.length) {
          const topLevel = sesiones[0].contenido as Record<string, unknown>;
          // El CONTEXTO_SESION tiene su contenido rico en .contenido
          contenidoRico = (topLevel['contenido'] as Record<string, unknown>) ?? topLevel;
        }

        if (!contenidoRico && Object.keys(giContenido).length === 0) return null;

        // Fusionamos: metadatos del GI_BORRADOR + contenido rico del CONTEXTO_SESION
        return {
          ...contenidoRico,
          ...(giContenido ?? {}),
          // Aseguramos que los arrays del contexto rico prevalezcan
          ...(contenidoRico ?? {}),
        } as unknown as GiBorrador;
      })
    );
  }

  eliminar(id: string): Observable<void> {
    return this.http.delete<void>(`${this.base}/${id}`);
  }

  relanzarDiagnostico(id: string): Observable<Feature> {
    return this.http.post<Feature>(`${this.base}/${id}/relanzar-diagnostico`, {});
  }

  iniciarDefinicionTecnica(id: string): Observable<Feature> {
    return this.http.post<Feature>(`${this.base}/${id}/iniciar-definicion-tecnica`, {});
  }

  obtenerGiFinal(id: string): Observable<Record<string, unknown> | null> {
    return this.http.get<Record<string, unknown>>(
      `${environment.grafo2Url}/features/${id}/gi-final`
    );
  }
}
