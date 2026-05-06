import { computed, inject, Injectable, signal } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable, tap, catchError, throwError } from 'rxjs';
import { environment } from '../../../environments/environment';
import { AuthSession } from '../models/domain';

/** Forma del response body de GET /auth/me */
interface AuthMeResponse {
  username: string;
  first_name: string;
  last_name: string;
  roles: string[];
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

  // ── API pública ─────────────────────────────────────────────────────────────

  /**
   * Valida el token contra GET /auth/me del security-apigateway.
   * - Éxito (HTTP 200): persiste la sesión en sessionStorage y en el signal.
   * - Error: limpia la sesión y relanza el error para que el caller lo gestione
   *   (AppComponent muestra la pantalla con botón que requiere gesto de usuario).
   */
  verifyToken(token: string): Observable<AuthMeResponse> {
    const headers = new HttpHeaders({
      Authorization: `Bearer ${token}`,
    });

    return this.http
      .get<AuthMeResponse>(`${environment.apiGatewayUrl}/auth/me`, { headers })
      .pipe(
        tap((response) => {
          const session: AuthSession = {
            token,
            username: response.username,
            firstName: response.first_name,
            lastName: response.last_name,
            roles: response.roles ?? [],
          };
          this._persistSession(session);
        }),
        catchError((err) => {
          // Limpiar cualquier sesión residual
          this.clearSession();
          // Propagar el error al caller para que gestione la UI (sin redirect automático)
          return throwError(() => err);
        })
      );
  }

  /**
   * Devuelve el token JWT almacenado en la sesión activa, o null si no hay sesión.
   */
  getToken(): string | null {
    return this._session()?.token ?? null;
  }

  /**
   * Elimina la sesión del signal y del sessionStorage.
   */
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
