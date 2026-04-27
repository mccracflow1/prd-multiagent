import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router, RouterModule } from '@angular/router';
import { ProyectoService } from '../../core/services/proyecto.service';
import { FeatureService } from '../../core/services/feature.service';
import { AuthService } from '../../core/services/auth.service';
import { Proyecto, Feature, EstadoFlujoFeature } from '../../core/models/domain';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './dashboard.component.html',
  styleUrl: './dashboard.component.css',
})
export class DashboardComponent implements OnInit {
  proyectos = signal<Proyecto[]>([]);
  features = signal<Feature[]>([]);
  proyectoSeleccionado = signal<Proyecto | null>(null);
  cargandoProyectos = signal(true);
  cargandoFeatures = signal(false);

  mostrarCrearProyecto = signal(false);
  nuevoProyectoNombre = signal('');
  nuevoProyectoDesc = signal('');

  featureAEliminar = signal<Feature | null>(null);
  eliminando = signal(false);

  constructor(
    private proyectoSvc: ProyectoService,
    private featureSvc: FeatureService,
    private router: Router,
    private auth: AuthService
  ) {}

  ngOnInit(): void {
    this.proyectoSvc.listar(this.auth.usuarioActual().id).subscribe({
      next: (data) => {
        this.proyectos.set(data);
        if (data.length > 0) this.seleccionarProyecto(data[0]);
        this.cargandoProyectos.set(false);
      },
      error: () => this.cargandoProyectos.set(false),
    });
  }

  seleccionarProyecto(p: Proyecto): void {
    this.proyectoSeleccionado.set(p);
    this.cargandoFeatures.set(true);
    this.featureSvc.listar(p.id).subscribe({
      next: (data) => {
        this.features.set(data);
        this.cargandoFeatures.set(false);
      },
      error: () => this.cargandoFeatures.set(false),
    });
  }

  crearProyecto(): void {
    const nombre = this.nuevoProyectoNombre().trim();
    if (!nombre) return;
    this.proyectoSvc
      .crear({
        nombre,
        descripcion: this.nuevoProyectoDesc().trim() || undefined,
        propietario_id: this.auth.usuarioActual().id,
      })
      .subscribe({
        next: (p) => {
          this.proyectos.update((list) => [...list, p]);
          this.mostrarCrearProyecto.set(false);
          this.nuevoProyectoNombre.set('');
          this.nuevoProyectoDesc.set('');
          this.seleccionarProyecto(p);
        },
      });
  }

  irACrearFeature(): void {
    const p = this.proyectoSeleccionado();
    if (!p) return;
    this.router.navigate(['/feature/nueva'], { queryParams: { proyectoId: p.id } });
  }

  irAFeature(f: Feature): void {
    if (f.estado_flujo_feature === 'DIAGNOSTICANDO') {
      this.router.navigate(['/diagnostico', f.id]);
    } else if (
      f.estado_flujo_feature === 'ELICITANDO' ||
      f.estado_flujo_feature === 'ELICITACION_COMPLETADA' ||
      f.estado_flujo_feature === 'GI_BORRADOR'
    ) {
      this.router.navigate(['/elicitando', f.id]);
    } else {
      this.router.navigate(['/feature', f.id]);
    }
  }

  puedeEliminar(f: Feature): boolean {
    return f.estado_flujo_feature === 'BORRADOR' || f.estado_flujo_feature === 'DIAGNOSTICANDO';
  }

  confirmarEliminar(f: Feature, event: MouseEvent): void {
    event.stopPropagation();
    this.featureAEliminar.set(f);
  }

  cancelarEliminar(): void {
    this.featureAEliminar.set(null);
  }

  ejecutarEliminar(): void {
    const f = this.featureAEliminar();
    if (!f || this.eliminando()) return;
    this.eliminando.set(true);
    this.featureSvc.eliminar(f.id).subscribe({
      next: () => {
        this.features.update((list) => list.filter((x) => x.id !== f.id));
        this.featureAEliminar.set(null);
        this.eliminando.set(false);
      },
      error: () => this.eliminando.set(false),
    });
  }

  estadoLabel(estado: EstadoFlujoFeature): string {
    const map: Record<EstadoFlujoFeature, string> = {
      BORRADOR: 'Borrador',
      DIAGNOSTICANDO: 'Diagnosticando',
      ELICITANDO: 'Elicitando',
      ELICITACION_COMPLETADA: 'Elic. Completa',
      GI_BORRADOR: 'GI Borrador',
      DEFINIENDO_REQ_TECNICOS: 'Def. Técnica',
      GI_FINAL_PENDIENTE: 'GI Final Pend.',
      REQ_TECNICOS_APROBADOS: 'Req. Aprobados',
      GENERANDO_HU: 'Gen. HU',
      HU_APROBADAS: 'HU Aprobadas',
      LISTA_PARA_DESARROLLO: 'Lista Dev',
    };
    return map[estado] ?? estado;
  }

  estadoColor(estado: EstadoFlujoFeature): string {
    const map: Record<string, string> = {
      BORRADOR: 'badge-borrador',
      DIAGNOSTICANDO: 'badge-diagnosticando',
      ELICITANDO: 'badge-elicitando',
      ELICITACION_COMPLETADA: 'badge-elicitando',
      GI_BORRADOR: 'badge-gi',
      DEFINIENDO_REQ_TECNICOS: 'badge-tecnica',
      GI_FINAL_PENDIENTE: 'badge-tecnica',
      REQ_TECNICOS_APROBADOS: 'badge-aprobado',
      GENERANDO_HU: 'badge-hu',
      HU_APROBADAS: 'badge-hu',
      LISTA_PARA_DESARROLLO: 'badge-lista',
    };
    return map[estado] ?? 'badge-borrador';
  }
}
