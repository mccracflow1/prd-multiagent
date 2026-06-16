import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-loading-screen',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="ls-wrap">
      <div class="ls-inner">
        <div class="ls-logo-wrap">
          <img class="ls-logo" src="assets/bs-logo.png" alt="BotSquad" />
        </div>
        <div class="ls-bar-wrap">
          <div class="ls-bar"></div>
        </div>
        <p class="ls-text">{{ texto }}</p>
      </div>
    </div>
  `,
  styles: [`
    :host {
      display: block;
      position: absolute;
      inset: 0;
      z-index: 10;
    }

    .ls-wrap {
      width: 100%;
      height: 100%;
      display: flex;
      align-items: center;
      justify-content: center;
      background: var(--bg-base);
    }

    .ls-inner {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 18px;
    }

    .ls-logo-wrap {
      display: flex;
      align-items: center;
      justify-content: center;
    }

    .ls-logo {
      width: 64px;
      height: 64px;
      object-fit: contain;
      animation: ls-levitate 3s ease-in-out infinite;
      filter: drop-shadow(0 4px 18px var(--blue-glow));
    }

    .ls-bar-wrap {
      width: 120px;
      height: 3px;
      border-radius: 2px;
      background: var(--bdr-sub);
      overflow: hidden;
      position: relative;
    }

    .ls-bar {
      position: absolute;
      inset: 0;
      border-radius: 2px;
      background: linear-gradient(
        90deg,
        transparent 0%,
        var(--blue-base) 40%,
        var(--blue-glow) 50%,
        var(--blue-base) 60%,
        transparent 100%
      );
      animation: ls-sweep 1.8s ease-in-out infinite;
      transform: translateX(-100%);
    }

    .ls-text {
      font-size: 13px;
      color: var(--tx-faint);
      margin: 0;
      letter-spacing: 0.02em;
    }

    @keyframes ls-levitate {
      0%, 100% { transform: translateY(0px); }
      50%       { transform: translateY(-8px); }
    }

    @keyframes ls-sweep {
      0%   { transform: translateX(-100%); }
      100% { transform: translateX(200%); }
    }
  `]
})
export class LoadingScreenComponent {
  @Input() texto = 'Cargando...';
}
