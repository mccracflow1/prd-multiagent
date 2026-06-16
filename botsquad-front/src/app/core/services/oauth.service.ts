import { Injectable } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable } from 'rxjs';
import { MfaTokenResponse, AppTokenResponse } from './models/oauth.model';
import { environment } from '../../../environments/environment';

/**
 * OAuth Service
 * Handles OAuth 2.0 token exchange operations with PKCE flow
 */
@Injectable({
  providedIn: 'root'
})
export class OAuthService {
  private readonly oauthConfig = environment.oauth;

  constructor(private readonly http: HttpClient) {}

  exchangeCodeForMfaToken(code: string, codeVerifier: string): Observable<MfaTokenResponse> {
    const body = new URLSearchParams({
      grant_type: this.oauthConfig.grantType,
      client_id: this.oauthConfig.clientId,
      code: code,
      redirect_uri: this.oauthConfig.redirectUri,
      code_verifier: codeVerifier
    });

    const headers = new HttpHeaders({
      'Content-Type': 'application/x-www-form-urlencoded'
    });

    return this.http.post<MfaTokenResponse>(
      this.oauthConfig.tokenEndpoint,
      body.toString(),
      { headers }
    );
  }

  getAppToken(accessToken: string): Observable<AppTokenResponse> {
    const headers = new HttpHeaders({
      'Authorization-Fortitoken': accessToken,
      'ClientId': this.oauthConfig.clientId
    });

    return this.http.get<AppTokenResponse>(
      this.oauthConfig.mfaTokenEndpoint,
      { headers }
    );
  }

  clearOAuthData(): void {
    try {
      sessionStorage.removeItem('oauth_code_verifier');
      console.log('[OAuthService] OAuth data cleared from storage');
    } catch (error) {
      console.error('[OAuthService] Error clearing OAuth data:', error);
    }
  }
}
