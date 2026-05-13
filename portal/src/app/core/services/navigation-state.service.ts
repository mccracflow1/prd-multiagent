import { Injectable } from '@angular/core';
import { Feature, STEPS } from '../models/domain';

/**
 * Centraliza el cómputo del índice de paso actual a partir del estado de un feature.
 * Función pura sin estado propio — el estado del feature viene de FeatureService.
 */
@Injectable({ providedIn: 'root' })
export class NavigationStateService {
  /**
   * Devuelve el índice del paso actual en el stepper (0–10)
   * correspondiente al `estado_flujo_feature` del feature dado.
   * Retorna 0 si el feature es null o el estado no se encuentra en STEPS.
   */
  stepIndexFor(feature: Feature | null): number {
    if (!feature) return 0;
    return STEPS.find(s => s.estado === feature.estado_flujo_feature)?.index ?? 0;
  }
}
