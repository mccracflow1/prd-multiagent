import { APP_INITIALIZER, ApplicationConfig } from '@angular/core';
import { provideRouter, withDisabledInitialNavigation } from '@angular/router';
import { provideHttpClient, withFetch } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';

import { routes } from './app.routes';
import { AuthService } from './core/services/auth.service';

/**
 * Inicializador de autenticación.
 * Se ejecuta ANTES de que el router inicie su primera navegación.
 * Lee el ?token= de la URL y lo valida contra /auth/me.
 *
 * Usamos withDisabledInitialNavigation() para que el router NO navegue
 * hasta que este inicializador termine — evita la condición de carrera
 * donde authGuard evaluaba isAuthenticated() antes de que verifyToken()
 * hubiera completado su llamada HTTP.
 *
 * La navegación inicial se lanza manualmente desde AppComponent.ngOnInit()
 * una vez que la sesión ya está establecida (o confirmada como ausente).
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
      // Limpiar el token de la URL sin recargar la página
      window.history.replaceState({}, '', window.location.pathname);
    } catch {
      // Token inválido — AuthService ya limpió la sesión.
      // AppComponent mostrará la pantalla de acceso denegado.
    }
  };
}

export const appConfig: ApplicationConfig = {
  providers: [
    // withDisabledInitialNavigation: el router espera a que AppComponent
    // llame router.initialNavigation() tras completar el APP_INITIALIZER.
    provideRouter(routes, withDisabledInitialNavigation()),
    provideHttpClient(withFetch()),
    {
      provide: APP_INITIALIZER,
      useFactory: initAuth,
      deps: [AuthService],
      multi: true,
    },
  ],
};
