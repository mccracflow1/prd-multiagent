import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthService } from '../services/auth.service';

/**
 * Guard que verifica que el usuario tenga un rol BSS activo seleccionado.
 *
 * - Si el usuario tiene solo 1 rol BSS, lo selecciona automáticamente y permite el acceso.
 * - Si tiene múltiples roles y ninguno activo, redirige a /rol-selector.
 * - Si no tiene ningún rol BSS válido, redirige a '' (AppComponent mostrará error).
 */
export const roleGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  const router = inject(Router);

  // Ya hay un rol activo → acceso permitido
  if (auth.activeRole() !== null) {
    return true;
  }

  const roles = auth.bssRoles();

  if (roles.length === 0) {
    // Sin roles BSS — AppComponent mostrará pantalla de acceso denegado
    return router.createUrlTree(['']);
  }

  if (roles.length === 1) {
    // Un único rol: auto-seleccionar y continuar
    auth.setActiveRole(roles[0]);
    return true;
  }

  // Múltiples roles sin seleccionar: llevar al selector
  return router.createUrlTree(['rol-selector']);
};
