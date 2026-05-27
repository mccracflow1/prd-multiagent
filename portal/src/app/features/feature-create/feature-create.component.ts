import { Component, OnInit, DestroyRef, signal, computed, inject } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { interval } from 'rxjs';
import { ProyectoService } from '../../core/services/proyecto.service';
import { FeatureService } from '../../core/services/feature.service';
import { HitlService } from '../../core/services/hitl.service';
import { UsuarioService } from '../../core/services/usuario.service';
import { AuthService } from '../../core/services/auth.service';
import { ToastService } from '../../core/services/toast.service';
import { ThemeService } from '../../core/services/theme.service';
import { Proyecto, Usuario, STEPS, BSS_ROLE_LABELS, BssRole } from '../../core/models/domain';
import { FeatureShellComponent } from '../../shared/feature-shell/feature-shell.component';

interface FeatureDraft {
  nombre:      string;
  descripcion: string;
  proyectoId:  string;
  ltId:        string;
  repoUrl:     string;
}

@Component({
  selector: 'app-feature-create',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterModule, FeatureShellComponent],
  templateUrl: './feature-create.component.html',
  styleUrl: './feature-create.component.css',
})
export class FeatureCreateComponent implements OnInit {
  // ── Servicios ────────────────────────────────────────────────────────────────
  readonly themeSvc            = inject(ThemeService);
  private readonly auth        = inject(AuthService);
  private readonly proyectoSvc = inject(ProyectoService);
  private readonly featureSvc  = inject(FeatureService);
  private readonly hitlSvc     = inject(HitlService);
  private readonly usuarioSvc  = inject(UsuarioService);
  private readonly toast       = inject(ToastService);
  private readonly route       = inject(ActivatedRoute);
  private readonly router      = inject(Router);
  private readonly destroyRef  = inject(DestroyRef);

  // ── Constantes ───────────────────────────────────────────────────────────────
  readonly NOMBRE_MAX      = 120;
  readonly DESCRIPCION_MAX = 10000;
  readonly steps           = STEPS;
  private readonly DRAFT_KEY = 'bss_feature_create_draft';

  // ── Datos de dominio ─────────────────────────────────────────────────────────
  proyectos = signal<Proyecto[]>([]);
  usuarios  = signal<Usuario[]>([]);

  // ── Badge usuario dinámico ───────────────────────────────────────────────────
  readonly nombreUsuario   = this.auth.session;
  readonly activeRoleLabel = computed(() =>
    BSS_ROLE_LABELS[this.auth.activeRole() as BssRole] ?? (this.auth.activeRole() ?? '')
  );

  // ── Campos del formulario ────────────────────────────────────────────────────
  nombre      = signal('');
  descripcion = signal('');
  proyectoId  = signal('');
  ltId        = signal('');
  repoUrl     = signal('');

  // ── Estado de UI general ─────────────────────────────────────────────────────
  guardando        = signal(false);
  mostrarAvanzado  = signal(false);
  tieneBorrador    = signal(false);
  estadoGuardado   = signal<'idle' | 'guardando' | 'guardado'>('idle');

  // ── Touched (validación on-blur) ─────────────────────────────────────────────
  nombreTouched      = signal(false);
  descripcionTouched = signal(false);
  proyectoTouched    = signal(false);
  ltTouched          = signal(false);

  // ── Errores inline ───────────────────────────────────────────────────────────
  readonly nombreError      = computed(() =>
    this.nombreTouched() && !this.nombre().trim() ? 'El nombre es requerido' : '');
  readonly descripcionError = computed(() =>
    this.descripcionTouched() && !this.descripcion().trim() ? 'La descripción es requerida' : '');
  readonly proyectoError    = computed(() =>
    this.proyectoTouched() && !this.proyectoId() ? 'Selecciona un proyecto' : '');
  readonly ltError          = computed(() =>
    this.ltTouched() && !this.ltId() ? 'Selecciona un LT Responsable' : '');

  // ── Contadores de caracteres ─────────────────────────────────────────────────
  readonly nombreLen      = computed(() => this.nombre().length);
  readonly descripcionLen = computed(() => this.descripcion().length);

  // ── Validez global del formulario ────────────────────────────────────────────
  readonly formValido = computed(() =>
    this.nombre().trim().length > 0 &&
    this.descripcion().trim().length > 0 &&
    this.proyectoId().length > 0 &&
    this.ltId().length > 0
  );

  // ── LT usuarios (getter) ─────────────────────────────────────────────────────
  get ltUsuarios(): Usuario[] {
    return this.usuarios().filter((u) =>
      u.rol === 'LT' ||
      u.bss_roles?.includes('bss_lt') ||
      u.bss_roles?.includes('bss_dev')
    );
  }

  // ── Lifecycle ────────────────────────────────────────────────────────────────
  ngOnInit(): void {
    const pid = this.route.snapshot.queryParamMap.get('proyectoId');
    if (pid) this.proyectoId.set(pid);

    const propietarioId = this.auth.canViewAll() ? undefined : (this.auth.userId() ?? undefined);
    this.proyectoSvc.listar(propietarioId).subscribe((p) => this.proyectos.set(p));
    this.usuarioSvc.listar().subscribe((u) => this.usuarios.set(u));

    this.cargarBorrador();
    this.iniciarAutoguardado();
  }

  // ── Autoguardado local ───────────────────────────────────────────────────────
  private guardarDraftLocal(): void {
    const draft: FeatureDraft = {
      nombre:      this.nombre(),
      descripcion: this.descripcion(),
      proyectoId:  this.proyectoId(),
      ltId:        this.ltId(),
      repoUrl:     this.repoUrl(),
    };
    // Solo guardar si hay contenido real
    const hayContenido = draft.nombre.trim() || draft.descripcion.trim();
    if (!hayContenido) return;

    localStorage.setItem(this.DRAFT_KEY, JSON.stringify(draft));
    this.estadoGuardado.set('guardado');
    // Resetear a idle tras 3 segundos
    setTimeout(() => this.estadoGuardado.set('idle'), 3000);
  }

  private cargarBorrador(): void {
    try {
      const raw = localStorage.getItem(this.DRAFT_KEY);
      if (!raw) return;
      const draft: FeatureDraft = JSON.parse(raw);
      if (!draft.nombre?.trim() && !draft.descripcion?.trim()) return;

      this.nombre.set(draft.nombre      ?? '');
      this.descripcion.set(draft.descripcion ?? '');
      // proyectoId: solo aplicar si no vino por queryParam
      if (!this.proyectoId() && draft.proyectoId) this.proyectoId.set(draft.proyectoId);
      this.ltId.set(draft.ltId          ?? '');
      this.repoUrl.set(draft.repoUrl    ?? '');
      this.tieneBorrador.set(true);
    } catch {
      localStorage.removeItem(this.DRAFT_KEY);
    }
  }

  private iniciarAutoguardado(): void {
    interval(30_000)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(() => this.guardarDraftLocal());
  }

  // ── Acciones públicas ────────────────────────────────────────────────────────
  descartarBorrador(): void {
    localStorage.removeItem(this.DRAFT_KEY);
    this.tieneBorrador.set(false);
    this.nombre.set('');
    this.descripcion.set('');
    this.ltId.set('');
    this.repoUrl.set('');
    // proyectoId se mantiene si vino por queryParam
    const pid = this.route.snapshot.queryParamMap.get('proyectoId');
    if (!pid) this.proyectoId.set('');
  }

  onKeydown(event: KeyboardEvent): void {
    if ((event.ctrlKey || event.metaKey) && event.key === 'Enter' && this.formValido()) {
      event.preventDefault();
      this.crearEIniciarDiagnostico();
    }
  }

  cancelar(): void {
    localStorage.removeItem(this.DRAFT_KEY);
    this.router.navigate(['/dashboard']);
  }

  guardarBorrador(): void {
    if (!this.validar()) return;
    this.guardando.set(true);
    this.featureSvc
      .crear({
        titulo_idea:       this.nombre(),
        descripcion_idea:  this.descripcion(),
        proyecto_id:       this.proyectoId(),
        lt_responsable_id: this.ltId(),
        repo_url:          this.repoUrl().trim() || null,
      })
      .subscribe({
        next: () => {
          localStorage.removeItem(this.DRAFT_KEY);
          this.toast.success('Feature guardada como borrador');
          this.router.navigate(['/dashboard']);
        },
        error: (e) => {
          this.toast.fromHttpError(e, 'Error al guardar');
          this.guardando.set(false);
        },
      });
  }

  crearEIniciarDiagnostico(): void {
    if (!this.validar()) return;
    this.guardando.set(true);

    this.featureSvc
      .crear({
        titulo_idea:       this.nombre(),
        descripcion_idea:  this.descripcion(),
        proyecto_id:       this.proyectoId(),
        lt_responsable_id: this.ltId(),
        repo_url:          this.repoUrl().trim() || null,
      })
      .subscribe({
        next: (feature) => {
          localStorage.removeItem(this.DRAFT_KEY);
          this.featureSvc
            .transicionarEstado(feature.id, { estado_flujo_feature: 'DIAGNOSTICANDO' })
            .subscribe({
              next: (f) => {
                this.hitlSvc
                  .lanzarGrafo0(f.id, {
                    titulo_idea:       f.titulo_idea,
                    descripcion_idea:  f.descripcion_idea,
                    proyecto_id:       f.proyecto_id,
                    lt_responsable_id: f.lt_responsable_id,
                  })
                  .subscribe({
                    next:  () => this.router.navigate(['/diagnostico', f.id]),
                    error: () => this.router.navigate(['/diagnostico', f.id]),
                  });
              },
              error: (e) => {
                this.toast.fromHttpError(e, 'Error al transicionar estado');
                this.guardando.set(false);
              },
            });
        },
        error: (e) => {
          this.toast.fromHttpError(e, 'Error al crear feature');
          this.guardando.set(false);
        },
      });
  }

  // ── Validación imperativa (al submit) ────────────────────────────────────────
  private validar(): boolean {
    // Activar todos los touched para mostrar errores inline
    this.nombreTouched.set(true);
    this.descripcionTouched.set(true);
    this.proyectoTouched.set(true);
    this.ltTouched.set(true);

    if (!this.nombre().trim())      { this.toast.error('Validación', 'El nombre es requerido');        return false; }
    if (!this.descripcion().trim()) { this.toast.error('Validación', 'La descripción es requerida');   return false; }
    if (!this.proyectoId())         { this.toast.error('Validación', 'Selecciona un proyecto');        return false; }
    if (!this.ltId())               { this.toast.error('Validación', 'Selecciona un LT Responsable'); return false; }
    return true;
  }
}
