import { Routes } from '@angular/router';

export const routes: Routes = [
  {
    path: '',
    loadComponent: () =>
      import('./features/landing/landing').then((m) => m.LandingComponent),
  },
  {
    path: 'home',
    loadComponent: () =>
      import('./features/home/home').then(m => m.Home),
  },
  {
    path: 'welcome',
    loadComponent: () =>
      import('./features/welcome/welcome').then(m => m.Welcome),
  },
  {
    path: '**',
    redirectTo: '',
  },
];
