import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthService } from '../services/auth.service';

/**
 * Guard funcional que protege las rutas del portal.
 *
 * Permite la navegación si hay una sesión autenticada en memoria.
 * Si no hay sesión, redirige a la raíz (`/`) donde AppComponent
 * gestionará la validación del token o la redirección al login.
 */
export const authGuard: CanActivateFn = () => {
  const authService = inject(AuthService);
  const router = inject(Router);

  if (authService.isAuthenticated()) {
    return true;
  }

  // Sin sesión: volver a la raíz para que AppComponent re-evalúe
  return router.createUrlTree(['']);
};
