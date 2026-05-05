import { Routes } from '@angular/router';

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
  },
  {
    path: 'diagnostico/:id',
    loadComponent: () =>
      import('./features/diagnostico/diagnostico.component').then((m) => m.DiagnosticoComponent),
  },
  {
    path: 'elicitando/:id',
    loadComponent: () =>
      import('./features/elicitando/elicitando.component').then((m) => m.ElicitandoComponent),
  },
  {
    path: 'definiendo/:id',
    loadComponent: () =>
      import('./features/definiendo/definiendo.component').then((m) => m.DefiniendoComponent),
  },
  {
    path: 'generando-hu/:id',
    loadComponent: () =>
      import('./features/generando-hu/generando-hu.component').then((m) => m.GenerandoHuComponent),
  },
  { path: '**', redirectTo: '' },
];
