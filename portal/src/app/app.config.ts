import { APP_INITIALIZER, ApplicationConfig } from '@angular/core';
import { provideRouter, withEnabledBlockingInitialNavigation } from '@angular/router';
import { provideHttpClient, withFetch } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';

import { routes } from './app.routes';
import { AuthService } from './core/services/auth.service';

/**
 * Inicializador de autenticación.
 * Se ejecuta ANTES de la primera navegación del router.
 * Lee el ?token= de la URL y lo valida contra /auth/me.
 * Si la validación es exitosa, la sesión queda establecida para el guard.
 */
function initAuth(authService: AuthService): () => Promise<void> {
  return async () => {
    // Si ya hay sesión en sessionStorage, no hace falta revalidar
    if (authService.isAuthenticated()) {
      return;
    }

    const token = new URLSearchParams(window.location.search).get('token');
    if (!token) {
      return; // Sin token — AppComponent mostrará la pantalla de acceso denegado
    }

    try {
      await firstValueFrom(authService.verifyToken(token));
      // Limpiar el token de la URL sin recargar
      window.history.replaceState({}, '', window.location.pathname);
    } catch {
      // Token inválido — AuthService ya limpió la sesión.
      // AppComponent mostrará la pantalla de acceso denegado.
    }
  };
}

export const appConfig: ApplicationConfig = {
  providers: [
    provideRouter(routes, withEnabledBlockingInitialNavigation()),
    provideHttpClient(withFetch()),
    {
      provide: APP_INITIALIZER,
      useFactory: initAuth,
      deps: [AuthService],
      multi: true,
    },
  ],
};
