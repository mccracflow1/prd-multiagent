import { Component, inject } from '@angular/core';
import { Router } from '@angular/router';
import { AuthService } from '../../core/services/auth.service';
import { BssRole, BSS_ROLE_LABELS } from '../../core/models/domain';
import { ThemeService } from '../../core/services/theme.service';

@Component({
  selector: 'app-rol-selector',
  standalone: true,
  templateUrl: './rol-selector.component.html',
  styleUrl: './rol-selector.component.css',
})
export class RolSelectorComponent {
  readonly themeSvc = inject(ThemeService);
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);

  /** Roles BSS válidos del usuario — expuesto como signal para el template. */
  readonly rolesDisponibles = this.auth.bssRoles;

  /** Nombre del usuario para personalizar el saludo. */
  readonly nombreUsuario = this.auth.session()?.firstName ?? 'Usuario';

  /** Etiquetas de rol para mostrar en las tarjetas. */
  readonly roleLabels = BSS_ROLE_LABELS;

  /** El usuario seleccionó un rol: persiste y navega al dashboard. */
  seleccionarRol(role: BssRole): void {
    this.auth.setActiveRole(role);
    this.router.navigate(['/dashboard']);
  }
}
