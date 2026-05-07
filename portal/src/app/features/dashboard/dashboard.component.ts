import { Component, OnInit, signal, inject, computed } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router, RouterModule } from '@angular/router';
import { ProyectoService } from '../../core/services/proyecto.service';
import { FeatureService } from '../../core/services/feature.service';
import { AuthService } from '../../core/services/auth.service';
import { ToastService } from '../../core/services/toast.service';
import { ThemeService } from '../../core/services/theme.service';
import { Proyecto, Feature, EstadoFlujoFeature, BSS_ROLE_LABELS, BssRole } from '../../core/models/domain';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './dashboard.component.html',
  styleUrl: './dashboard.component.css',
})
export class DashboardComponent implements OnInit {
  readonly themeSvc = inject(ThemeService);
  private readonly auth = inject(AuthService);
  private readonly proyectoSvc = inject(ProyectoService);
  private readonly featureSvc = inject(FeatureService);
  private readonly router = inject(Router);
  private readonly toast = inject(ToastService);

  // ── Signals de permisos expuestos al template ──────────────────────────────
  readonly canCreate   = this.auth.canCreate;
  readonly canEdit     = this.auth.canEdit;
  readonly isAdmin     = this.auth.isAdmin;
  readonly activeRole  = this.auth.activeRole;
  readonly bssRoles    = this.auth.bssRoles;
  readonly nombreUsuario = this.auth.session;

  /** Etiqueta legible del rol activo (ej. "PO" en lugar de "bss_po"). */
  readonly activeRoleLabel = computed(() => {
    const role = this.auth.activeRole();
    if (!role) return '';
    return BSS_ROLE_LABELS[role as BssRole] ?? role;
  });

  /** True si el usuario tiene más de un rol BSS y puede cambiar. */
  readonly puedeRol = computed(() => this.auth.bssRoles().length > 1);

  // ── Estado de UI ───────────────────────────────────────────────────────────
  proyectos = signal<Proyecto[]>([]);
  features = signal<Feature[]>([]);
  proyectoSeleccionado = signal<Proyecto | null>(null);
  cargandoProyectos = signal(true);
  cargandoFeatures = signal(false);

  mostrarCrearProyecto = signal(false);
  nuevoProyectoNombre = signal('');
  nuevoProyectoDesc = signal('');

  vistaLista = signal(false);

  featureAEliminar = signal<Feature | null>(null);
  eliminando = signal(false);

  ngOnInit(): void {
    // canViewAll: admin y viewer ven todos los proyectos; el resto solo los propios
    const propietarioId = this.auth.canViewAll() ? undefined : (this.auth.userId() ?? undefined);

    this.proyectoSvc.listar(propietarioId).subscribe({
      next: (data) => {
        this.proyectos.set(data);
        if (data.length > 0) this.seleccionarProyecto(data[0]);
        this.cargandoProyectos.set(false);
      },
      error: (e) => {
        this.toast.fromHttpError(e, 'Error al cargar proyectos');
        this.cargandoProyectos.set(false);
      },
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
      error: (e) => {
        this.toast.fromHttpError(e, 'Error al cargar features');
        this.cargandoFeatures.set(false);
      },
    });
  }

  crearProyecto(): void {
    const nombre = this.nuevoProyectoNombre().trim();
    if (!nombre) {
      this.toast.error('Validación', 'El nombre del proyecto es requerido');
      return;
    }
    const userId = this.auth.userId();
    if (!userId) {
      this.toast.error('Sesión inválida', 'No se pudo identificar tu usuario. Recarga la página o vuelve a iniciar sesión.');
      return;
    }
    this.proyectoSvc
      .crear({
        nombre,
        descripcion: this.nuevoProyectoDesc().trim() || undefined,
        propietario_id: userId,
      })
      .subscribe({
        next: (p) => {
          this.proyectos.update((list) => [...list, p]);
          this.mostrarCrearProyecto.set(false);
          this.nuevoProyectoNombre.set('');
          this.nuevoProyectoDesc.set('');
          this.seleccionarProyecto(p);
          this.toast.success('Proyecto creado', p.nombre);
        },
        error: (e) => {
          this.toast.error('Error al crear proyecto', e?.error?.detail ?? e?.message);
        },
      });
  }

  irACrearFeature(): void {
    const p = this.proyectoSeleccionado();
    if (!p) return;
    this.router.navigate(['/feature/nueva'], { queryParams: { proyectoId: p.id } });
  }

  cambiarRol(): void {
    this.router.navigate(['/rol-selector']);
  }

  irAFeature(f: Feature): void {
    switch (f.estado_flujo_feature) {
      case 'BORRADOR':
        // Sin pantalla propia — mostrar aviso; el usuario debe usar "Iniciar Diagnóstico"
        this.toast.info('Feature en Borrador', 'Esta feature todavía no inició el diagnóstico.');
        break;
      case 'DIAGNOSTICANDO':
        this.router.navigate(['/diagnostico', f.id]);
        break;
      case 'ELICITANDO':
      case 'ELICITACION_COMPLETADA':
        this.router.navigate(['/elicitando', f.id]);
        break;
      case 'GI_BORRADOR':
      case 'DEFINIENDO_REQ_TECNICOS':
      case 'GI_FINAL_PENDIENTE':
      case 'REQ_TECNICOS_APROBADOS':
        this.router.navigate(['/definiendo', f.id]);
        break;
      case 'GENERANDO_HU':
      case 'HU_APROBADAS':
      case 'LISTA_PARA_DESARROLLO':
        this.router.navigate(['/generando-hu', f.id]);
        break;
      default:
        // Estados futuros aún sin pantalla implementada
        this.toast.info(
          'Pantalla no disponible',
          `La pantalla para "${this.estadoLabel(f.estado_flujo_feature)}" aún no está implementada.`
        );
        break;
    }
  }

  puedeEliminar(f: Feature): boolean {
    // Solo roles con canEdit() pueden eliminar, y solo en estados iniciales
    return (
      this.auth.canEdit() &&
      (f.estado_flujo_feature === 'BORRADOR' || f.estado_flujo_feature === 'DIAGNOSTICANDO')
    );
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
        this.toast.success('Feature eliminada', f.titulo_idea);
      },
      error: () => {
        this.toast.error('No se pudo eliminar la feature', 'Intenta de nuevo o recarga la página.');
        this.eliminando.set(false);
      },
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
