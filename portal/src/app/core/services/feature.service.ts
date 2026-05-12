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

export interface DSRChecklist {
  gi_final_con_nfrs_numericos: boolean;
  adrs_con_tradeoffs: boolean;
  componentes_con_responsabilidades: boolean;
  sin_tbds_sin_responsable: boolean;
  sesion_elicitacion_cerrada: boolean;
  sub_critico_grafo2_aprobo: boolean;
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

        // ── 1. Extraer el artefacto GI_BORRADOR ──────────────────────────────
        const giBorrador = artefactos.find(a => a.tipo_artefacto === 'GI_BORRADOR');
        const giRaw = giBorrador?.contenido as Record<string, unknown> | undefined;

        // El contenido metadatos del GI puede venir en distintos lugares según la versión:
        //   a) giRaw.feature.contenido  (versiones antiguas del Grafo 1)
        //   b) giRaw directamente       (versiones nuevas)
        const featureWrapped = giRaw?.['feature'] as Record<string, unknown> | undefined;
        const giMeta: Record<string, unknown> =
          (featureWrapped?.['contenido'] as Record<string, unknown>) ?? giRaw ?? {};

        // ── 2. Encontrar el CONTEXTO_SESION del Grafo 1 con aportes reales ───
        // Las sesiones más recientes pueden tener el campo "aportes" como string
        // vacío (PowerShell @{...}) si el Grafo 1 sobrescribió con resúmenes.
        // Buscamos, ordenadas de más reciente a más antigua, la primera que tenga
        // contenido.contenido.aportes como objeto real (no string).
        const sesionesGrafo1 = artefactos
          .filter(a => a.tipo_artefacto === 'CONTEXTO_SESION' && a.grafo_id === 'GRAFO_1')
          .sort((a, b) => new Date(b.creado_en).getTime() - new Date(a.creado_en).getTime());

        let contenidoRico: Record<string, unknown> | null = null;

        for (const sesion of sesionesGrafo1) {
          const top = sesion.contenido as Record<string, unknown>;

          // El contenido rico está en .contenido (objeto con aportes, casosDeUso, etc.)
          const inner = top['contenido'] as Record<string, unknown> | string | undefined;

          // Descartar si es string (PowerShell stringificado)
          if (!inner || typeof inner === 'string') continue;

          // Puede estar directamente en inner, o en inner.aportes
          const aportes = inner['aportes'] as Record<string, unknown> | string | undefined;
          if (aportes && typeof aportes === 'object') {
            // Los aportes son el objeto rico con casosDeUso, reglasNegocio, etc.
            contenidoRico = { ...inner, ...aportes };
            break;
          }

          // Fallback: inner contiene los campos directamente (casosDeUso, etc.)
          if (inner['casosDeUso'] || inner['reglasNegocio'] || inner['alcanceMVP'] ||
              inner['flujoExtremoAExtremo'] || inner['entidadesDatos']) {
            contenidoRico = inner;
            break;
          }
        }

        // ── 3. Fusionar y retornar ────────────────────────────────────────────
        if (!contenidoRico && Object.keys(giMeta).length === 0) return null;

        // Los arrays del contenido rico prevalecen sobre los metadatos del GI_BORRADOR
        return {
          ...giMeta,
          ...(contenidoRico ?? {}),
        } as unknown as GiBorrador;
      })
    );
  }

  eliminar(id: string): Observable<void> {
    return this.http.delete<void>(`${this.base}/${id}`);
  }

  listarSubFeatures(padreId: string): Observable<Feature[]> {
    // El backend aún no filtra por feature_padre_id, se filtra en cliente
    return this.http.get<Feature[]>(`${this.base}/`).pipe(
      map((features) => features.filter((f) => f.feature_padre_id === padreId))
    );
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

  iniciarGeneracionHU(id: string): Observable<Feature> {
    return this.http.post<Feature>(`${this.base}/${id}/iniciar-generacion-hu`, {});
  }

  aprobarGi(id: string, dsr: DSRChecklist): Observable<Feature> {
    return this.http.patch<Feature>(`${this.base}/${id}/aprobar-gi`, {
      estado_flujo_feature: 'REQ_TECNICOS_APROBADOS',
      dsr_checklist: dsr,
    });
  }
}
