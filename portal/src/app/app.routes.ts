import { Routes } from '@angular/router';
import { authGuard } from './core/guards/auth.guard';
import { roleGuard } from './core/guards/role.guard';

export const routes: Routes = [
  // ── Ruta raíz: redirige a /dashboard; los guards deciden el flujo real
  {
    path: '',
    redirectTo: 'dashboard',
    pathMatch: 'full',
  },

  // ── Selector de rol (requiere sesión, pero NO roleGuard — aún no hay activeRole)
  {
    path: 'rol-selector',
    loadComponent: () =>
      import('./features/rol-selector/rol-selector.component').then(
        (m) => m.RolSelectorComponent
      ),
    canActivate: [authGuard],
  },

  // ── Dashboard principal (requiere sesión Y rol activo)
  {
    path: 'dashboard',
    loadComponent: () =>
      import('./features/dashboard/dashboard.component').then((m) => m.DashboardComponent),
    canActivate: [authGuard, roleGuard],
  },

  // ── Rutas de flujo de features (requieren sesión Y rol activo)
  {
    path: 'feature/nueva',
    loadComponent: () =>
      import('./features/feature-create/feature-create.component').then(
        (m) => m.FeatureCreateComponent
      ),
    canActivate: [authGuard, roleGuard],
  },
  {
    path: 'diagnostico/:id',
    loadComponent: () =>
      import('./features/diagnostico/diagnostico.component').then((m) => m.DiagnosticoComponent),
    canActivate: [authGuard, roleGuard],
  },
  {
    path: 'elicitando/:id',
    loadComponent: () =>
      import('./features/elicitando/elicitando.component').then((m) => m.ElicitandoComponent),
    canActivate: [authGuard, roleGuard],
  },
  {
    path: 'definiendo/:id',
    loadComponent: () =>
      import('./features/definiendo/definiendo.component').then((m) => m.DefiniendoComponent),
    canActivate: [authGuard, roleGuard],
  },
  {
    path: 'generando-hu/:id',
    loadComponent: () =>
      import('./features/generando-hu/generando-hu.component').then((m) => m.GenerandoHuComponent),
    canActivate: [authGuard, roleGuard],
  },
  {
    path: 'hu-aprobadas/:id',
    loadComponent: () =>
      import('./features/hu-aprobadas/hu-aprobadas.component').then((m) => m.HuAprobadasComponent),
    canActivate: [authGuard, roleGuard],
  },
  {
    path: 'generando-prd/:id',
    loadComponent: () =>
      import('./features/generando-prd/generando-prd.component').then((m) => m.GenerandoPrdComponent),
    canActivate: [authGuard, roleGuard],
  },

  // ── Wildcard
  { path: '**', redirectTo: 'dashboard' },
];
