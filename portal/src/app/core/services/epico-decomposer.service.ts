import { Injectable } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { FeatureService } from './feature.service';
import { HitlService } from './hitl.service';
import { ToastService } from './toast.service';
import { Feature } from '../models/domain';

@Injectable({ providedIn: 'root' })
export class EpicoDecomposerService {

  /** sessionStorage key por featureId — sobrevive reconexiones WS */
  static readonly DECOMP_KEY = (id: string) => `epico_decomp_${id}`;

  /** Set en memoria para evitar doble invocación en la misma sesión de app */
  private enCurso = new Set<string>();

  constructor(
    private featureSvc: FeatureService,
    private hitlSvc: HitlService,
    private toast: ToastService,
  ) {}

  /**
   * Retorna true si la feature ya fue (o está siendo) descompuesta en esta sesión.
   */
  yaEnCurso(featureId: string): boolean {
    return (
      this.enCurso.has(featureId) ||
      sessionStorage.getItem(EpicoDecomposerService.DECOMP_KEY(featureId)) === 'true'
    );
  }

  /**
   * Descompone una feature ÉPICO en sub-features atómicas, lanza Grafo 0 en cada
   * una y elimina la feature padre. Es seguro llamarlo desde el dashboard (background)
   * o desde DiagnosticoComponent.
   *
   * @param feature Feature completa (necesitamos proyecto_id, lt_responsable_id, etc.)
   * @param seDiag  Contenido del artefacto SE_DIAG
   * @param onFinalizado Callback opcional una vez que la feature padre fue eliminada
   */
  descomponer(
    feature: Feature,
    seDiag: Record<string, unknown>,
    onFinalizado?: (totalCreadas: number) => void,
  ): void {
    if (this.yaEnCurso(feature.id)) return;

    // Marcar como en curso
    this.enCurso.add(feature.id);
    sessionStorage.setItem(EpicoDecomposerService.DECOMP_KEY(feature.id), 'true');

    // ── Construir lista de propuestas ────────────────────────────────────────
    const sugeridosRaw = Array.isArray(seDiag['subfeaturesSugeridas'])
      ? seDiag['subfeaturesSugeridas']
      : [];
    const sugeridos = (sugeridosRaw as Array<Record<string, string>>).filter(
      s => s['titulo'] && s['descripcion'],
    );

    const vaciosRaw = Array.isArray(seDiag['vaciosDetectados'])
      ? seDiag['vaciosDetectados']
      : [];
    const vacios = (vaciosRaw as Array<Record<string, string>>).filter(
      v => v['area'] && v['descripcion'],
    );

    const recomendacion =
      (seDiag['evaluacionAlcance'] as Record<string, string> | undefined)?.['recomendacion'] ?? '';

    const propuestas: Array<{ titulo: string; descripcion: string }> =
      sugeridos.length
        ? sugeridos.map(s => ({ titulo: s['titulo'], descripcion: s['descripcion'] }))
        : vacios.length
          ? vacios.map(v => ({
              titulo: `Implementar ${v['area'].toLowerCase()}`,
              descripcion: `${v['descripcion']}${recomendacion ? ' Contexto original: ' + feature.descripcion_idea : ''}`.trim(),
            }))
          : [{ titulo: feature.titulo_idea, descripcion: recomendacion || feature.descripcion_idea }];

    const fuente = sugeridos.length
      ? 'descomposición atómica'
      : vacios.length
        ? 'vacíos detectados'
        : 'texto original';

    this.toast.info(
      'Feature demasiado grande',
      `Descomponiendo "${feature.titulo_idea}" en ${propuestas.length} sub-features (${fuente})...`,
    );

    // ── Resolver prefijo numérico y crear sub-features ───────────────────────
    this.resolverPrefijoNumerico(feature).then(base => {
      this.crearSubFeatures(feature, propuestas, base, onFinalizado);
    });
  }

  /**
   * Determina el prefijo numérico base para las sub-features.
   *
   * - Si el padre ya tiene número (p.ej. "3. Algo" → base="3",
   *   "3.1 Algo" → base="3.1"), se hereda.
   * - Si el padre no tiene número (feature raíz creada manualmente),
   *   se cuentan las features raíz del proyecto y se asigna el siguiente entero.
   */
  private async resolverPrefijoNumerico(feature: Feature): Promise<string> {
    // Extraer número existente del título del padre
    const match = feature.titulo_idea.match(/^(\d+(?:\.\d+)*)\.?\s/);
    if (match) {
      return match[1]; // e.g. "3" or "3.1"
    }

    // Sin número → es raíz, contar features raíz del proyecto para auto-incremento
    try {
      const todas = await firstValueFrom(this.featureSvc.listar(feature.proyecto_id));
      // Excluir la feature padre en sí misma — todavía existe en BD al momento de contar
      const raices = todas.filter(f => !f.feature_padre_id && f.id !== feature.id);
      return String(raices.length + 1);
    } catch {
      return '1';
    }
  }

  private crearSubFeatures(
    feature: Feature,
    propuestas: Array<{ titulo: string; descripcion: string }>,
    baseNumerica: string,
    onFinalizado?: (totalCreadas: number) => void,
  ): void {
    let pendientes = propuestas.length;
    let creadas = 0;

    propuestas.forEach((propuesta, idx) => {
      const numero = `${baseNumerica}.${idx + 1}`;
      const tituloConNumero = `${numero} ${propuesta.titulo}`;

      this.featureSvc.crear({
        titulo_idea: tituloConNumero,
        descripcion_idea: propuesta.descripcion,
        proyecto_id: feature.proyecto_id,
        lt_responsable_id: feature.lt_responsable_id,
        feature_padre_id: feature.id,
      }).subscribe({
        next: (sub) => {
          creadas++;
          this.featureSvc.transicionarEstado(sub.id, {
            estado_flujo_feature: 'DIAGNOSTICANDO',
          }).subscribe({
            next: (subActualizada) => {
              this.hitlSvc.lanzarGrafo0(subActualizada.id, {
                titulo_idea: subActualizada.titulo_idea,
                descripcion_idea: subActualizada.descripcion_idea,
                proyecto_id: subActualizada.proyecto_id,
                lt_responsable_id: subActualizada.lt_responsable_id,
              }).subscribe();
            },
          });

          pendientes--;
          if (pendientes === 0) this.finalizarDescomposicion(feature, creadas, onFinalizado);
        },
        error: () => {
          pendientes--;
          if (pendientes === 0) this.finalizarDescomposicion(feature, creadas, onFinalizado);
        },
      });
    });
  }

  private finalizarDescomposicion(
    featurePadre: Feature,
    totalCreadas: number,
    onFinalizado?: (totalCreadas: number) => void,
  ): void {
    this.featureSvc.eliminar(featurePadre.id).subscribe({
      next: () => {
        // Limpiar flag — la feature ya no existe en BD
        sessionStorage.removeItem(EpicoDecomposerService.DECOMP_KEY(featurePadre.id));
        this.enCurso.delete(featurePadre.id);
        this.toast.success(
          'Sub-features creadas',
          `"${featurePadre.titulo_idea}" fue descompuesta en ${totalCreadas} features. Cada una tiene su diagnóstico en curso.`,
        );
        onFinalizado?.(totalCreadas);
      },
      error: () => {
        // El flag en sessionStorage sigue activo — evita doble ejecución en recarga
        this.enCurso.delete(featurePadre.id);
        this.toast.success(
          'Sub-features creadas',
          `${totalCreadas} sub-features lanzadas con diagnóstico en curso.`,
        );
        onFinalizado?.(totalCreadas);
      },
    });
  }
}
