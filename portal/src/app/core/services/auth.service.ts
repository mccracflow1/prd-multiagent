import { computed, inject, Injectable, signal } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable, tap, catchError, throwError } from 'rxjs';
import { environment } from '../../../environments/environment';
import { AuthSession, BssRole, BSS_ROLES_VALIDOS } from '../models/domain';

/** Forma del response body de GET /auth/me */
interface AuthMeResponse {
  username: string;
  first_name: string;
  last_name: string;
  roles: string[];
  user_id?: string;
}

const SESSION_STORAGE_KEY = 'botsquad_session';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);

  // ── Estado de sesión ────────────────────────────────────────────────────────

  private readonly _session = signal<AuthSession | null>(this._loadFromStorage());

  /** Sesión activa (null si no autenticado). */
  readonly session = this._session.asReadonly();

  /** True si hay una sesión válida en memoria. */
  readonly isAuthenticated = computed(() => this._session() !== null);

  // ── Signals derivados de identidad ──────────────────────────────────────────

  /** ID del usuario en el microservicio de usuarios, o null si no disponible. */
  readonly userId = computed(() => this._session()?.userId ?? null);

  /** Rol BSS activo seleccionado por el usuario. */
  readonly activeRole = computed(() => this._session()?.activeRole ?? null);

  /**
   * Roles BSS válidos que posee el usuario (filtrado contra BSS_ROLES_VALIDOS).
   * Vacío si no hay sesión o el usuario no tiene ningún rol BSS.
   */
  readonly bssRoles = computed((): BssRole[] => {
    const roles = this._session()?.roles ?? [];
    return roles.filter((r): r is BssRole =>
      BSS_ROLES_VALIDOS.includes(r as BssRole)
    );
  });

  // ── Signals de permisos ─────────────────────────────────────────────────────

  /**
   * Puede ver TODOS los proyectos (sin filtro por propietario).
   * Solo bss_admin y bss_viewer tienen acceso global.
   */
  readonly canViewAll = computed(() => {
    const role = this.activeRole();
    return role === 'bss_admin' || role === 'bss_viewer';
  });

  /**
   * Puede crear proyectos y features.
   * Solo bss_admin y bss_po.
   */
  readonly canCreate = computed(() => {
    const role = this.activeRole();
    return role === 'bss_admin' || role === 'bss_po';
  });

  /**
   * Puede editar y eliminar features.
   * Solo bss_admin y bss_po.
   */
  readonly canEdit = computed(() => {
    const role = this.activeRole();
    return role === 'bss_admin' || role === 'bss_po';
  });

  /** True únicamente para bss_admin. */
  readonly isAdmin = computed(() => this.activeRole() === 'bss_admin');

  // ── API pública ─────────────────────────────────────────────────────────────

  /**
   * Valida el token contra GET /auth/me del security-apigateway.
   * - Éxito (HTTP 200): persiste la sesión en sessionStorage y en el signal.
   * - Error: limpia la sesión y relanza el error.
   */
  verifyToken(token: string): Observable<AuthMeResponse> {
    const headers = new HttpHeaders({ Authorization: `Bearer ${token}` });

    return this.http
      .get<AuthMeResponse>(`${environment.apiGatewayUrl}/auth/me`, { headers })
      .pipe(
        tap((response) => {
          const session: AuthSession = {
            token,
            username:  response.username,
            firstName: response.first_name,
            lastName:  response.last_name,
            roles:     response.roles ?? [],
            userId:    response.user_id || undefined,
            // activeRole se setea explícitamente vía setActiveRole()
          };
          this._persistSession(session);
        }),
        catchError((err) => {
          this.clearSession();
          return throwError(() => err);
        })
      );
  }

  /**
   * Establece el rol activo del usuario y lo persiste en sessionStorage.
   * Llamado desde RolSelectorComponent o desde AppComponent (cuando hay 1 solo rol).
   */
  setActiveRole(role: BssRole): void {
    const current = this._session();
    if (!current) return;
    this._persistSession({ ...current, activeRole: role });
  }

  /** Devuelve el token JWT almacenado en la sesión activa, o null si no hay sesión. */
  getToken(): string | null {
    return this._session()?.token ?? null;
  }

  /** Elimina la sesión del signal y del sessionStorage. */
  clearSession(): void {
    this._session.set(null);
    if (typeof window !== 'undefined') {
      sessionStorage.removeItem(SESSION_STORAGE_KEY);
    }
  }

  // ── Internos ────────────────────────────────────────────────────────────────

  private _persistSession(session: AuthSession): void {
    this._session.set(session);
    if (typeof window !== 'undefined') {
      sessionStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(session));
    }
  }

  private _loadFromStorage(): AuthSession | null {
    if (typeof window === 'undefined') return null;
    try {
      const raw = sessionStorage.getItem(SESSION_STORAGE_KEY);
      return raw ? (JSON.parse(raw) as AuthSession) : null;
    } catch {
      return null;
    }
  }
}
