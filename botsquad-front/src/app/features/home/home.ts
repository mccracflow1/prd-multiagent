import { Component, OnDestroy, OnInit, NgZone, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, Router } from '@angular/router';
import { Subject, of } from 'rxjs';
import { takeUntil, catchError, switchMap, tap } from 'rxjs/operators';
import { OAuthService } from '../../core/services/oauth.service';
import { UserInfoService } from '../../core/services/user-info.service';


@Component({
  selector: 'app-home',
  imports: [CommonModule],
  templateUrl: './home.html',
  styleUrl: './home.css',
})
export class Home implements OnInit, OnDestroy {

  showPreload = false;
  isLoading = false;
  errorMessage: string | null = null;

  private destroy$ = new Subject<void>();
  private code: string | null = null;
  private codeVerifier: string | null = null;

  constructor(
    private activatedRoute: ActivatedRoute,
    private oauthService: OAuthService,
    private userInfoService: UserInfoService,
    private router: Router,
    private ngZone: NgZone,
    private cdr: ChangeDetectorRef
  ) {}

  ngOnInit(): void {
    // Si ya hay sesión activa, navegar directamente al componente de bienvenida
    const existingUserInfo = this.userInfoService.getUserInfo();
    if (existingUserInfo && existingUserInfo.groups && existingUserInfo.groups.length > 0) {
      console.log('[Home] Sesión existente detectada, redirigiendo a /welcome...');
      this.router.navigate(['/welcome']);
      return;
    }

    // No existing session, proceed with OAuth flow
    console.log('[Home] No existing session found, proceeding with OAuth flow...');

    // Read code parameter from URL
    this.activatedRoute.queryParams.subscribe(params => {
      this.code = params['code'] || null;

      if (!this.code) {
        console.warn('[Home] Code parameter is missing from URL');
        this.errorMessage = 'Código de autorización no encontrado';
        return;
      }

      // Retrieve code_verifier from sessionStorage
      try {
        if (typeof window !== 'undefined' && typeof sessionStorage !== 'undefined') {
          this.codeVerifier = sessionStorage.getItem('oauth_code_verifier');
        }

        if (!this.codeVerifier) {
          console.error('[Home] Code verifier not found in sessionStorage');
          this.errorMessage = 'Sesión expirada. Por favor, inicie sesión nuevamente.';
          return;
        }

        // Both code and code_verifier are available, proceed with token exchange
        this.exchangeToken();
      } catch (error) {
        console.error('[Home] Error retrieving code_verifier from sessionStorage:', error);
        this.errorMessage = 'Error al recuperar información de sesión';
        return;
      }
    });
  }

  private exchangeToken(): void {
    if (!this.code || !this.codeVerifier) {
      return;
    }

    this.showPreload = true;
    this.isLoading = true;
    this.errorMessage = null;

    this.oauthService.exchangeCodeForMfaToken(this.code, this.codeVerifier)
      .pipe(
        takeUntil(this.destroy$),
        // Step 1 -> Step 2: Extract access_token and call unified MFA endpoint
        switchMap(tokenResponse => {
          if (!tokenResponse?.access_token) {
            throw new Error('Missing access_token in OAuth response');
          }
          if (!tokenResponse?.id_token) {
            throw new Error('Missing id_token in OAuth response');
          }
          console.log('[Home] OAuth token received successfully, requesting MFA token and user info...');

          return this.oauthService.getAppToken(tokenResponse.access_token);
        }),
        // Step 2: Process unified MFA response with user info and groups
        tap(mfaResponse => {
          console.log('[Home] MFA Response received:', mfaResponse);

          // Validate response structure
          if (mfaResponse.error !== 0) {
            throw new Error(`MFA API error: ${mfaResponse.message}`);
          }

          if (!mfaResponse?.values) {
            throw new Error('Missing values in MFA response');
          }

          const { username, group, first_name, last_name } = mfaResponse.values;

          // Log the actual response for debugging
          console.log('[Home] MFA Response values:', {
            username: username || 'MISSING',
            group: group || 'MISSING',
            first_name: first_name || 'MISSING',
            last_name: last_name || 'MISSING',
            allValues: mfaResponse.values
          });

          if (!username || !group || !Array.isArray(group) || group.length === 0 || !first_name || !last_name ) {
            const missingFields = [];
            if (!username) missingFields.push('username');
            if (!group || !Array.isArray(group) || group.length === 0) missingFields.push('group (debe ser un array no vacío)');
            if (!first_name) missingFields.push('first_name');
            if (!last_name) missingFields.push('last_name');
            throw new Error(`Missing required fields in MFA response: ${missingFields.join(', ')}`);
          }

          // Store user information
          this.userInfoService.setUserInfo(username, first_name, last_name, group);
          console.log('[Home] User info stored successfully');

          // Guardar el token en localStorage para que /welcome lo use al construir la URL del Studio
          const appToken = mfaResponse.values.access_token;
          if (!appToken) {
            throw new Error('Token de aplicación no recibido del API Gateway');
          }
          if (typeof localStorage !== 'undefined') {
            localStorage.setItem('auth_token', appToken);
            console.log('[Home] Token guardado en localStorage');
          }
        }),
        catchError(error => {
          console.error('[Home] Authentication flow failed:', error);

          // Determine which step failed based on error message
          if (error.message?.includes('OAuth response')) {
            this.errorMessage = 'Error en la autenticación OAuth. Por favor, intente nuevamente.';
          } else if (error.message?.includes('MFA')) {
            this.errorMessage = 'Error al obtener información de usuario. Por favor, intente nuevamente.';
          } else {
            this.errorMessage = 'Error en el proceso de autenticación. Por favor, intente nuevamente.';
          }

          this.showPreload = false;
          this.isLoading = false;
          return of(null);
        })
      )
      .subscribe({
        next: (response) => {
          if (response === null) return; // catchError devuelve null en caso de error
          console.log('[Home] Flujo de autenticación completado, navegando a /welcome...');
          this.ngZone.run(() => {
            this.isLoading = false;
            this.showPreload = false;
            this.router.navigate(['/welcome']);
          });
        },
        error: (error) => {
          console.error('[Home] Subscription error:', error);
          this.ngZone.run(() => {
            this.isLoading = false;
            this.showPreload = false;
            this.cdr.markForCheck();
          });
        }
      });
  }

  retryAuthentication(): void {
    console.log('[Home] Retrying authentication, redirecting to login...');
    this.router.navigate(['/']);
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }
}
