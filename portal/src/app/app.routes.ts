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
  {
    path: 'hu-aprobadas/:id',
    loadComponent: () =>
      import('./features/hu-aprobadas/hu-aprobadas.component').then((m) => m.HuAprobadasComponent),
  },
  {
    path: 'generando-prd/:id',
    loadComponent: () =>
      import('./features/generando-prd/generando-prd.component').then((m) => m.GenerandoPrdComponent),
  },
  { path: '**', redirectTo: '' },
];
