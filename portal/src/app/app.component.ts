import { Component, inject, OnInit, signal } from '@angular/core';
import { Router, RouterOutlet } from '@angular/router';
import { ToastComponent } from './app-toast.component';
import { ThemeService } from './core/services/theme.service';
import { AuthService } from './core/services/auth.service';
import { environment } from '../environments/environment';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, ToastComponent],
  template: `
    @if (sinAcceso()) {
      <div style="
        display:flex;flex-direction:column;align-items:center;justify-content:center;
        height:100vh;gap:16px;font-family:sans-serif;background:#0f172a;color:#e2e8f0;
      ">
        <svg width="48" height="48" viewBox="0 0 24 24" fill="none"
             stroke="#ef4444" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="12" cy="12" r="10"/>
          <line x1="12" y1="8" x2="12" y2="12"/>
          <line x1="12" y1="16" x2="12.01" y2="16"/>
        </svg>
        <h2 style="margin:0;font-size:1.25rem">{{ mensajeAcceso() }}</h2>
        <p style="margin:0;color:#94a3b8;font-size:0.9rem">{{ subtituloAcceso() }}</p>
        <button
          (click)="irAlLogin()"
          style="
            margin-top:8px;padding:10px 24px;border:none;border-radius:8px;
            background:#3b82f6;color:#fff;font-size:0.95rem;cursor:pointer;
          ">
          Ir al Login
        </button>
      </div>
    } @else {
      <router-outlet />
      <app-toast />
    }
  `,
  styles: [],
})
export class AppComponent implements OnInit {
  readonly _theme = inject(ThemeService);
  private readonly authService = inject(AuthService);
  private readonly router = inject(Router);

  readonly sinAcceso       = signal(false);
  readonly mensajeAcceso   = signal('Sesión no válida');
  readonly subtituloAcceso = signal('No se encontró una sesión activa.');

  ngOnInit(): void {
    // En este punto APP_INITIALIZER ya completó — la sesión está establecida
    // (o confirmada como ausente). Ahora evaluamos y lanzamos la navegación.

    if (!this.authService.isAuthenticated()) {
      this.sinAcceso.set(true);
      return;
    }

    if (this.authService.bssRoles().length === 0) {
      this.mensajeAcceso.set('Sin permisos suficientes');
      this.subtituloAcceso.set(
        'Tu cuenta no tiene un perfil asignado en esta aplicación. Contacta al administrador.'
      );
      this.sinAcceso.set(true);
      return;
    }

    // Hay sesión con roles BSS válidos.
    // Lanzamos la navegación inicial ahora que la sesión está lista.
    // roleGuard decidirá si ir a /rol-selector (múltiples roles) o dejar pasar.
    this.router.initialNavigation();
  }

  irAlLogin(): void {
    const target = window.top ?? window;
    target.location.href = environment.botsquadFrontUrl;
  }
}

