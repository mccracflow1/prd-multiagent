import { Component, OnInit, ViewChild, ElementRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { DomSanitizer, SafeResourceUrl } from '@angular/platform-browser';
import { UserInfoService } from '../../core/services/user-info.service';

@Component({
  selector: 'app-welcome',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './welcome.html',
  styleUrl: './welcome.css',
})
export class Welcome implements OnInit {

  @ViewChild('iframeRef') iframeRef!: ElementRef<HTMLIFrameElement>;

  userName: string = '';
  showWelcomeCard = true;
  showIframe = false;
  studioUrl: SafeResourceUrl = '';
  errorMessage: string | null = null;

  constructor(
    private userInfoService: UserInfoService,
    private router: Router,
    private sanitizer: DomSanitizer
  ) {}

  ngOnInit(): void {
    const userInfo = this.userInfoService.getUserInfo();

    if (!userInfo) {
      console.warn('[Welcome] No hay información de usuario, redirigiendo al inicio...');
      this.router.navigate(['/']);
      return;
    }

    this.userName = `${userInfo.firstName} ${userInfo.lastName}`;
    console.log('[Welcome] Bienvenida para:', this.userName);
  }

  enterStudio(): void {
    const token = typeof localStorage !== 'undefined' ? localStorage.getItem('auth_token') : null;

    if (!token) {
      console.error('[Welcome] Token no encontrado en localStorage');
      this.errorMessage = 'No se pudo obtener el token de sesión. Por favor, inicia sesión nuevamente.';
      return;
    }

    const studioBaseUrl = 'http://localhost:4201';
    const url = `${studioBaseUrl}/?token=${encodeURIComponent(token)}`;
    this.studioUrl = this.sanitizer.bypassSecurityTrustResourceUrl(url);

    this.showWelcomeCard = false;
    this.showIframe = true;
    console.log('[Welcome] Navegando a BotSquad Studio con token en URL');
  }

  logout(): void {
    this.userInfoService.clearUserInfo();
    if (typeof localStorage !== 'undefined') {
      localStorage.removeItem('auth_token');
    }
    this.router.navigate(['/']);
  }
}
