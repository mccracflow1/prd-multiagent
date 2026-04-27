import { Injectable, signal } from '@angular/core';
import { Usuario } from '../models/domain';

/** Usuarios fijos del sistema (sin autenticación real por ahora). */
const USUARIOS_FIJOS: Usuario[] = [
  {
    id: 'd0e1f4db-3d1c-4d48-a15d-511095073b92',
    nombre: 'Maria Garcia',
    email: 'maria.garcia@botsquad.io',
    rol: 'PO',
  },
  {
    id: '28101c20-6916-4e89-ada2-4504cf1c2564',
    nombre: 'Carlos Mendiola',
    email: 'carlos.mendiola@botsquad.io',
    rol: 'LT',
  },
];

@Injectable({ providedIn: 'root' })
export class AuthService {
  /** Usuario actualmente activo en sesión. Por defecto: PO. */
  readonly usuarioActual = signal<Usuario>(USUARIOS_FIJOS[0]);

  readonly usuarios = USUARIOS_FIJOS;

  get po(): Usuario {
    return USUARIOS_FIJOS.find((u) => u.rol === 'PO')!;
  }

  get lt(): Usuario {
    return USUARIOS_FIJOS.find((u) => u.rol === 'LT')!;
  }

  cambiarUsuario(id: string): void {
    const u = USUARIOS_FIJOS.find((u) => u.id === id);
    if (u) this.usuarioActual.set(u);
  }
}
