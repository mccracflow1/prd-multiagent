import { Component, OnInit, signal, computed, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { ProyectoService } from '../../core/services/proyecto.service';
import { FeatureService } from '../../core/services/feature.service';
import { HitlService } from '../../core/services/hitl.service';
import { UsuarioService } from '../../core/services/usuario.service';
import { AuthService } from '../../core/services/auth.service';
import { ToastService } from '../../core/services/toast.service';
import { ThemeService } from '../../core/services/theme.service';
import { Proyecto, Usuario, STEPS } from '../../core/models/domain';

@Component({
  selector: 'app-feature-create',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterModule],
  templateUrl: './feature-create.component.html',
  styleUrl: './feature-create.component.css',
})
export class FeatureCreateComponent implements OnInit {
  readonly themeSvc   = inject(ThemeService);
  private readonly auth        = inject(AuthService);
  private readonly proyectoSvc = inject(ProyectoService);
  private readonly featureSvc  = inject(FeatureService);
  private readonly hitlSvc     = inject(HitlService);
  private readonly usuarioSvc  = inject(UsuarioService);
  private readonly toast       = inject(ToastService);
  private readonly route       = inject(ActivatedRoute);
  private readonly router      = inject(Router);

  steps = STEPS;

  proyectos = signal<Proyecto[]>([]);
  usuarios  = signal<Usuario[]>([]);

  // ── Form fields ──────────────────────────────────────────────────────────────
  nombre      = signal('');
  descripcion = signal('');
  proyectoId  = signal('');
  ltId        = signal('');
  repoUrl     = signal('');

  guardando = signal(false);

  formValido = computed(() =>
    this.nombre().trim().length > 0 &&
    this.descripcion().trim().length > 0 &&
    this.proyectoId().length > 0 &&
    this.ltId().length > 0
  );

  ngOnInit(): void {
    const pid = this.route.snapshot.queryParamMap.get('proyectoId');
    if (pid) this.proyectoId.set(pid);

    // Proyectos: canViewAll (admin/viewer) → todos; demás → solo los propios
    const propietarioId = this.auth.canViewAll() ? undefined : (this.auth.userId() ?? undefined);
    this.proyectoSvc.listar(propietarioId).subscribe((p) => this.proyectos.set(p));

    // Usuarios LT disponibles para asignar como responsable
    this.usuarioSvc.listar().subscribe((u) => this.usuarios.set(u.filter((x) => x.rol === 'LT')));
  }

  get ltUsuarios(): Usuario[] {
    return this.usuarios().filter((u) => u.rol === 'LT');
  }

  cancelar(): void {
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
                    // Grafo en background — navegar igual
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

  private validar(): boolean {
    if (!this.nombre().trim())    { this.toast.error('Validación', 'El nombre es requerido');        return false; }
    if (!this.descripcion().trim()) { this.toast.error('Validación', 'La descripción es requerida'); return false; }
    if (!this.proyectoId())       { this.toast.error('Validación', 'Selecciona un proyecto');        return false; }
    if (!this.ltId())             { this.toast.error('Validación', 'Selecciona un LT Responsable'); return false; }
    return true;
  }
}
