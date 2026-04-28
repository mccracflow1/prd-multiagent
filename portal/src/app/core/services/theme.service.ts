import { Injectable, signal, effect, inject } from '@angular/core';
import { DOCUMENT } from '@angular/common';

const STORAGE_KEY = 'bs-theme';

@Injectable({ providedIn: 'root' })
export class ThemeService {
  private readonly doc = inject(DOCUMENT);

  /** true = modo oscuro (default), false = modo claro */
  readonly isDark = signal<boolean>(
    typeof localStorage !== 'undefined'
      ? localStorage.getItem(STORAGE_KEY) !== 'light'
      : true
  );

  constructor() {
    // Aplicar clase inmediatamente para evitar FOUC
    if (localStorage.getItem(STORAGE_KEY) === 'light') {
      this.doc.body.classList.add('light');
    }

    effect(() => {
      const dark = this.isDark();
      this.doc.body.classList.toggle('light', !dark);
      localStorage.setItem(STORAGE_KEY, dark ? 'dark' : 'light');
    });
  }

  toggle(): void {
    this.isDark.update(v => !v);
  }
}
