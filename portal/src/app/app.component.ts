import { Component, inject } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { ToastComponent } from './app-toast.component';
import { ThemeService } from './core/services/theme.service';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, ToastComponent],
  template: '<router-outlet /><app-toast />',
  styles: [],
})
export class AppComponent {
  // Inyectar ThemeService aquí garantiza que se inicialice al arrancar la app
  readonly _theme = inject(ThemeService);
}
