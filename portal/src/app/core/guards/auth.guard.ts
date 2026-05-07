import { inject } from '@angular/core';
import { CanActivateFn } from '@angular/router';
import { AuthService } from '../services/auth.service';

/**
 * Guard funcional que protege las rutas del portal.
 *
 * - Permite la navegación si hay una sesión autenticada en memoria.
 * - Si no hay sesión, devuelve `false` (cancela la navegación).
 *   AppComponent detecta la ausencia de sesión en ngOnInit y muestra
 *   la pantalla de error — no se produce bucle de redirección.
 */
export const authGuard: CanActivateFn = () => {
  const authService = inject(AuthService);
  return authService.isAuthenticated();
};
