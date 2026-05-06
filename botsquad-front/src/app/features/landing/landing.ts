import { Component, ElementRef, viewChild, OnInit } from '@angular/core';
import { RouterLink } from '@angular/router';
import { environment } from '../../../environments/environment';

interface Particle {
  id: number;
  x: number;
  y: number;
  size: number;
  hue: number;
}

@Component({
  selector: 'app-landing',
  imports: [RouterLink],
  templateUrl: './landing.html',
  styleUrl: './landing.css',
})
export class LandingComponent implements OnInit {
  private readonly spotlight =
    viewChild<ElementRef<HTMLDivElement>>('spotlight');

  particles: Particle[] = [];
  private nextId = 0;
  private lastSpawn = 0;
  private bgParticleInterval: any;

  private readonly oauthConfig = environment.oauth;

  constructor() {}

  ngOnInit(): void {
    // Solo ejecutar en el navegador
    if (typeof window !== 'undefined') {
      // Lote inicial de partículas para llenar el fondo
      for (let i = 0; i < 80; i++) {
        this.spawnBackgroundParticle(false);
      }
      this.startBackgroundParticles();
    }
  }

  private startBackgroundParticles(): void {
    // Mantener siempre al menos 80 partículas de fondo vivas
    this.bgParticleInterval = setInterval(() => {
      if (this.particles.length < 80) {
        this.spawnBackgroundParticle();
      }
    }, 60);
  }

  private spawnBackgroundParticle(autoRemove: boolean = true): void {
    const width = window.innerWidth;
    const height = window.innerHeight;
    const particle: Particle = {
      id: this.nextId++,
      x: Math.random() * width,
      y: Math.random() * height,
      size: 2 + Math.random() * 4,
      hue: Math.random() > 0.5 ? 239 : 187,
    };
    this.particles.push(particle);
    if (autoRemove) {
      setTimeout(() => {
        this.particles = this.particles.filter((p) => p.id !== particle.id);
      }, 3200);
    }
  }

  onMouseMove(e: MouseEvent): void {
    const el = this.spotlight()?.nativeElement;
    if (el) {
      el.style.transform = `translate(${e.clientX}px, ${e.clientY}px)`;
      el.style.opacity = '1';
    }

    const now = performance.now();
    if (now - this.lastSpawn < 50) return;
    this.lastSpawn = now;

    this.spawnMouseParticle(e.clientX, e.clientY);
  }

  private spawnMouseParticle(x: number, y: number): void {
    const particle: Particle = {
      id: this.nextId++,
      x,
      y,
      size: 2 + Math.random() * 4,
      hue: Math.random() > 0.5 ? 239 : 187,
    };
    this.particles.push(particle);
    setTimeout(() => {
      this.particles = this.particles.filter((p) => p.id !== particle.id);
    }, 3200);
  }

  onMouseLeave(): void {
    const el = this.spotlight()?.nativeElement;
    if (el) {
      el.style.opacity = '0';
    }
  }

  ngOnDestroy(): void {
    if (this.bgParticleInterval) {
      clearInterval(this.bgParticleInterval);
    }
  }

  private generateCodeVerifier(): string {
    const array = new Uint8Array(128);
    window.crypto.getRandomValues(array);

    const charset = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~';
    let codeVerifier = '';
    array.forEach((value) => {
      codeVerifier += charset[value % charset.length];
    });

    return codeVerifier;
  }

  private async generateCodeChallenge(codeVerifier: string): Promise<string> {
    const encoder = new TextEncoder();
    const data = encoder.encode(codeVerifier);
    const digest = await window.crypto.subtle.digest('SHA-256', data);
    return this.base64UrlEncode(new Uint8Array(digest));
  }

  private base64UrlEncode(buffer: Uint8Array): string {
    const base64 = btoa(String.fromCharCode(...buffer));
    return base64
      .replace(/\+/g, '-')
      .replace(/\//g, '_')
      .split('=')[0]; // elimina padding sin regex vulnerable
  }

  async onLoginClick(): Promise<void> {
    try {
      // Generate PKCE parameters
      const codeVerifier = this.generateCodeVerifier();
      const codeChallenge = await this.generateCodeChallenge(codeVerifier);

      // Store code_verifier in sessionStorage for later use in token exchange
      try {
        sessionStorage.setItem('oauth_code_verifier', codeVerifier);
      } catch (storageError) {
        console.error('[Welcome] Failed to store code_verifier in sessionStorage:', storageError);
        // Continue with navigation flow even if storage fails
      }

      // Construct OAuth authorization URL
      const authUrl = `${this.oauthConfig.authorizeEndpoint}` +
        `?client_id=${this.oauthConfig.clientId}` +
        `&redirect_uri=${encodeURIComponent(this.oauthConfig.redirectUri)}` +
        `&response_type=code` +
        `&response_mode=query` +
        `&code_challenge=${codeChallenge}` +
        `&code_challenge_method=S256`.replace(/\s+/g, '');

      window.location.href = authUrl;

      console.log('OAuth Authorization URL:', authUrl);
      console.log('Code Verifier:', codeVerifier);
    } catch (error) {
      console.error('Error generating PKCE parameters:', error);
    }
  }
}
