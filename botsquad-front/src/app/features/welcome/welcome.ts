import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { UserInfoService } from '../../core/services/user-info.service';
import { environment } from '../../../environments/environment';

@Component({
  selector: 'app-welcome',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './welcome.html',
  styleUrl: './welcome.css',
})
export class Welcome implements OnInit {

  userName: string = '';
  errorMessage: string | null = null;

  constructor(
    private userInfoService: UserInfoService,
    private router: Router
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
      console.error('[Welcome] Token vacío o no encontrado en localStorage. Valor actual:', JSON.stringify(token));
      this.errorMessage = 'No se pudo obtener el token de sesión. Por favor, inicia sesión nuevamente.';
      return;
    }

    const url = `${environment.portalUrl}/?token=${encodeURIComponent(token)}`;
    console.log('[Welcome] Redirigiendo a BotSquad Studio con token en URL');
    window.location.href = url;
  }

  logout(): void {
    this.userInfoService.clearUserInfo();
    if (typeof localStorage !== 'undefined') {
      localStorage.removeItem('auth_token');
    }
    this.router.navigate(['/']);
  }
}
