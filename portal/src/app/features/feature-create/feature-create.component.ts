import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { ProyectoService } from '../../core/services/proyecto.service';
import { FeatureService } from '../../core/services/feature.service';
import { HitlService } from '../../core/services/hitl.service';
import { UsuarioService } from '../../core/services/usuario.service';
import { Proyecto, Usuario } from '../../core/models/domain';
import { STEPS } from '../../core/models/domain';

@Component({
  selector: 'app-feature-create',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterModule],
  templateUrl: './feature-create.component.html',
  styleUrl: './feature-create.component.css',
})
export class FeatureCreateComponent implements OnInit {
  steps = STEPS;
  proyectos = signal<Proyecto[]>([]);
  usuarios = signal<Usuario[]>([]);

  // Form fields
  nombre = signal('');
  descripcion = signal('');
  proyectoId = signal('');
  ltId = signal('');

  guardando = signal(false);
  error = signal('');

  constructor(
    private proyectoSvc: ProyectoService,
    private featureSvc: FeatureService,
    private hitlSvc: HitlService,
    private usuarioSvc: UsuarioService,
    private route: ActivatedRoute,
    private router: Router
  ) {}

  ngOnInit(): void {
    const qp = this.route.snapshot.queryParamMap;
    const pid = qp.get('proyectoId');
    if (pid) this.proyectoId.set(pid);

    this.proyectoSvc.listar().subscribe((p) => this.proyectos.set(p));
    this.usuarioSvc.listar().subscribe((u) => {
      this.usuarios.set(u.filter((x) => x.rol === 'LT'));
    });
  }

  get ltUsuarios(): Usuario[] {
    return this.usuarios().filter((u) => u.rol === 'LT');
  }

  cancelar(): void {
    this.router.navigate(['/']);
  }

  guardarBorrador(): void {
    if (!this.validar()) return;
    this.guardando.set(true);
    this.featureSvc
      .crear({
        titulo_idea: this.nombre(),
        descripcion_idea: this.descripcion(),
        proyecto_id: this.proyectoId(),
        lt_responsable_id: this.ltId(),
      })
      .subscribe({
        next: () => this.router.navigate(['/']),
        error: (e) => {
          this.error.set(e?.error?.detail ?? 'Error al guardar');
          this.guardando.set(false);
        },
      });
  }

  crearEIniciarDiagnostico(): void {
    if (!this.validar()) return;
    this.guardando.set(true);

    this.featureSvc
      .crear({
        titulo_idea: this.nombre(),
        descripcion_idea: this.descripcion(),
        proyecto_id: this.proyectoId(),
        lt_responsable_id: this.ltId(),
      })
      .subscribe({
        next: (feature) => {
          // Transicionar a DIAGNOSTICANDO
          this.featureSvc.transicionarEstado(feature.id, { estado_flujo_feature: 'DIAGNOSTICANDO' }).subscribe({
            next: (f) => {
              // Lanzar Grafo 0
              this.hitlSvc
                .lanzarGrafo0(f.id, {
                  titulo_idea: f.titulo_idea,
                  descripcion_idea: f.descripcion_idea,
                  proyecto_id: f.proyecto_id,
                  lt_responsable_id: f.lt_responsable_id,
                })
                .subscribe({
                  next: () => this.router.navigate(['/diagnostico', f.id]),
                  error: () => {
                    // Grafo lanzado en background — navegar de igual forma
                    this.router.navigate(['/diagnostico', f.id]);
                  },
                });
            },
            error: (e) => {
              this.error.set(e?.error?.detail ?? 'Error al transicionar estado');
              this.guardando.set(false);
            },
          });
        },
        error: (e) => {
          this.error.set(e?.error?.detail ?? 'Error al crear feature');
          this.guardando.set(false);
        },
      });
  }

  private validar(): boolean {
    if (!this.nombre().trim()) { this.error.set('El nombre es requerido'); return false; }
    if (!this.descripcion().trim()) { this.error.set('La descripción es requerida'); return false; }
    if (!this.proyectoId()) { this.error.set('Selecciona un proyecto'); return false; }
    if (!this.ltId()) { this.error.set('Selecciona un LT Responsable'); return false; }
    this.error.set('');
    return true;
  }
}
