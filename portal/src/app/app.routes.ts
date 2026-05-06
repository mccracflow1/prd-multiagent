import { Routes } from '@angular/router';
import { authGuard } from './core/guards/auth.guard';

export const routes: Routes = [
  {
    path: '',
    loadComponent: () =>
      import('./features/dashboard/dashboard.component').then((m) => m.DashboardComponent),
  },
  {
    path: 'feature/nueva',
    loadComponent: () =>
      import('./features/feature-create/feature-create.component').then(
        (m) => m.FeatureCreateComponent
      ),
    canActivate: [authGuard],
  },
  {
    path: 'diagnostico/:id',
    loadComponent: () =>
      import('./features/diagnostico/diagnostico.component').then((m) => m.DiagnosticoComponent),
    canActivate: [authGuard],
  },
  {
    path: 'elicitando/:id',
    loadComponent: () =>
      import('./features/elicitando/elicitando.component').then((m) => m.ElicitandoComponent),
    canActivate: [authGuard],
  },
  {
    path: 'definiendo/:id',
    loadComponent: () =>
      import('./features/definiendo/definiendo.component').then((m) => m.DefiniendoComponent),
    canActivate: [authGuard],
  },
  {
    path: 'generando-hu/:id',
    loadComponent: () =>
      import('./features/generando-hu/generando-hu.component').then((m) => m.GenerandoHuComponent),
    canActivate: [authGuard],
  },
  { path: '**', redirectTo: '' },
];
