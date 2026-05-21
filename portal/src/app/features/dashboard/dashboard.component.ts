import { Component, OnInit, OnDestroy, signal, inject, computed } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router, RouterModule, ActivatedRoute } from '@angular/router';
import { interval, Subscription, of } from 'rxjs';
import { switchMap, takeWhile, catchError } from 'rxjs/operators';
import { ProyectoService } from '../../core/services/proyecto.service';
import { FeatureService } from '../../core/services/feature.service';
import { HitlService } from '../../core/services/hitl.service';
import { AuthService } from '../../core/services/auth.service';
import { ToastService } from '../../core/services/toast.service';
import { ThemeService } from '../../core/services/theme.service';
import { EpicoDecomposerService } from '../../core/services/epico-decomposer.service';
import { Proyecto, Feature, EstadoFlujoFeature, BSS_ROLE_LABELS, BssRole } from '../../core/models/domain';
import { FeatureShellComponent } from '../../shared/feature-shell/feature-shell.component';

/** Estados que indican que el agente sigue trabajando — el dashboard debe refrescar. */
const ESTADOS_EN_PROCESO: EstadoFlujoFeature[] = [
  'DIAGNOSTICANDO',
  'ELICITANDO',
  'GENERANDO_HU',
  'GENERANDO_PRD',
];

const POLL_INTERVAL_MS = 4000;

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, RouterModule, FeatureShellComponent],
  templateUrl: './dashboard.component.html',
  styleUrl: './dashboard.component.css',
})
export class DashboardComponent implements OnInit, OnDestroy {
  readonly themeSvc = inject(ThemeService);
  private readonly auth = inject(AuthService);
  private readonly proyectoSvc = inject(ProyectoService);
  private readonly featureSvc = inject(FeatureService);
  private readonly hitlSvc = inject(HitlService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  private readonly toast = inject(ToastService);
  private readonly epicoDecomposer = inject(EpicoDecomposerService);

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

  private pollSub: Subscription | null = null;
  /** IDs de features ya inspeccionadas y confirmadas como no-épicas — evita N requests por tick */
  private noEpicas = new Set<string>();
  /** IDs de features que ya recibieron su SE_DIAG (diagnóstico emitido por el agente) */
  private conDiagnostico = new Set<string>();

  /** Features ordenadas por título (orden jerárquico natural: 1., 1.1, 1.2, 2., ...) */
  readonly featuresOrdenadas = computed(() =>
    [...this.features()].sort((a, b) => a.titulo_idea.localeCompare(b.titulo_idea, undefined, { numeric: true, sensitivity: 'base' }))
  );

  /** Cantidad de features en DIAGNOSTICANDO */
  readonly diagnosticandoCount = computed(() =>
    this.features().filter(f => f.estado_flujo_feature === 'DIAGNOSTICANDO').length
  );

  /**
   * True mientras haya al menos una feature en DIAGNOSTICANDO que todavía
   * no tiene SE_DIAG emitido. En cuanto todas las features DIAGNOSTICANDO
   * tienen su diagnóstico (sean FEATURE o ÉPICO), el grid puede mostrarse.
   */
  readonly hayPendientesDeSeDiag = computed(() => {
    const fs = this.features();
    const enDiag = fs.filter(f => f.estado_flujo_feature === 'DIAGNOSTICANDO');
    return enDiag.length > 0 && enDiag.some(f => !this.conDiagnostico.has(f.id));
  });

  ngOnInit(): void {
    const proyectoIdParam = this.route.snapshot.queryParamMap.get('proyecto');
    // canViewAll: admin y viewer ven todos los proyectos; el resto solo los propios
    const propietarioId = this.auth.canViewAll() ? undefined : (this.auth.userId() ?? undefined);

    this.proyectoSvc.listar(propietarioId).subscribe({
      next: (data) => {
        this.proyectos.set(data);
        if (data.length > 0) {
          // Si viene con ?proyecto=<id>, seleccionar ese proyecto; si no, el primero
          const target = proyectoIdParam
            ? (data.find(p => p.id === proyectoIdParam) ?? data[0])
            : data[0];
          this.seleccionarProyecto(target);
        }
        this.cargandoProyectos.set(false);
      },
      error: (e) => {
        this.toast.fromHttpError(e, 'Error al cargar proyectos');
        this.cargandoProyectos.set(false);
      },
    });
  }

  ngOnDestroy(): void {
    this.pollSub?.unsubscribe();
  }

  private hayFeaturesEnProceso(): boolean {
    return this.features().some(f => ESTADOS_EN_PROCESO.includes(f.estado_flujo_feature));
  }

  private iniciarPolling(proyectoId: string): void {
    this.pollSub?.unsubscribe();
    this.pollSub = interval(POLL_INTERVAL_MS).pipe(
      takeWhile(() => this.hayFeaturesEnProceso()),
      switchMap(() => this.featureSvc.listar(proyectoId)),
    ).subscribe({
      next: (data) => {
        this.features.set(data);
        // Detectar features DIAGNOSTICANDO que el LLM clasificó como ÉPICO en background
        this.detectarYDescomponerEpicos(data);
      },
      error: () => { /* Silencioso — no interrumpir UX por fallo de polling */ },
    });
  }

  /**
   * Para cada feature en DIAGNOSTICANDO, consulta su SE_DIAG.
   * Si el último diagnóstico es ÉPICO (sin comprensión todavía) y aún no fue
   * descompuesto, delega al EpicoDecomposerService y refresca el listado.
   */
  private detectarYDescomponerEpicos(features: Feature[]): void {
    const candidatas = features.filter(
      f => f.estado_flujo_feature === 'DIAGNOSTICANDO'
        && !this.epicoDecomposer.yaEnCurso(f.id)
        && !this.noEpicas.has(f.id),
    );
    if (!candidatas.length) return;

    candidatas.forEach(f => {
      this.featureSvc.getDiagnosticoHistorial(f.id).pipe(
        catchError(() => of({ diagnosticos: [], comprensiones: [] })),
      ).subscribe(({ diagnosticos, comprensiones }) => {
        if (!diagnosticos.length) return;

        this.conDiagnostico.add(f.id);

        if (comprensiones.length) return;

        const ultimo = diagnosticos[diagnosticos.length - 1];
        const contenido = ultimo.contenido as Record<string, unknown>;
        const alcance = contenido['evaluacionAlcance'] as Record<string, string> | undefined;
        if (alcance?.['tipo'] !== 'EPICO') {
          this.noEpicas.add(f.id);
          return;
        }

        this.epicoDecomposer.descomponer(f, contenido, () => {
          const proyectoId = this.proyectoSeleccionado()?.id;
          if (proyectoId) {
            this.featureSvc.listar(proyectoId).subscribe(updated => this.features.set(updated));
          }
        });
      });
    });
  }

  seleccionarProyecto(p: Proyecto): void {
    this.pollSub?.unsubscribe();
    this.noEpicas.clear();
    this.conDiagnostico.clear();
    this.proyectoSeleccionado.set(p);
    this.cargandoFeatures.set(true);
    this.featureSvc.listar(p.id).subscribe({
      next: (data) => {
        this.features.set(data);
        this.cargandoFeatures.set(false);
        if (this.hayFeaturesEnProceso()) this.iniciarPolling(p.id);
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
        this.router.navigate(['/generando-hu', f.id]);
        break;
      case 'HU_APROBADAS':
      case 'LISTA_PARA_DESARROLLO':
        this.router.navigate(['/hu-aprobadas', f.id]);
        break;
      case 'GENERANDO_PRD':
        this.hitlSvc.getPrdsPorFeature(f.id).subscribe({
          next: (prds) => {
            const prd = prds.sort((a, b) =>
              (b.creado_en ?? '').localeCompare(a.creado_en ?? '')
            )[0];
            if (prd) {
              this.router.navigate(['/generando-prd', prd.id]);
            } else {
              this.toast.error('PRD no encontrado', 'No se encontró un PRD activo para esta feature.');
            }
          },
          error: () => {
            this.toast.error('Error', 'No se pudo obtener el PRD activo.');
          },
        });
        break;
      default:
        this.toast.info(
          'Pantalla no disponible',
          `La pantalla para "${this.estadoLabel(f.estado_flujo_feature)}" aún no está implementada.`
        );
        break;
    }
  }

  puedeEliminar(f: Feature): boolean {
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
      GENERANDO_PRD: 'Generando PRD',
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
      GENERANDO_PRD: 'badge-hu',
      LISTA_PARA_DESARROLLO: 'badge-lista',
    };
    return map[estado] ?? 'badge-borrador';
  }
}
