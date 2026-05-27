import {
  Component, OnInit, signal, computed, inject,
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { HitlService } from '../../core/services/hitl.service';
import { FeatureService } from '../../core/services/feature.service';
import { ToastService } from '../../core/services/toast.service';
import { environment } from '../../../environments/environment';
import { Feature, PRD, LanzarPRDResponse } from '../../core/models/domain';
import { FeatureShellComponent } from '../../shared/feature-shell/feature-shell.component';
import { LoadingScreenComponent } from '../../shared/loading-screen/loading-screen.component';

// ── Interfaces ────────────────────────────────────────────────────────────────

interface CriterioGherkin {
  id: string;
  escenario: string;
  dado: string;
  cuando: string;
  entonces: string;
}

interface HuDetalle {
  id: string;
  plan_desarrollo_id: string;
  titulo: string;
  descripcion: string;
  worker_responsable: string;
  componente_desarrollo: string;
  estado: string;
  comentario_po?: string;
  story_points?: number;
  orden?: number;
  pasos_flujo?: string[];
  notas_tecnicas?: string[];
  dependencias?: string[];
  modulos_impactados?: string[];
  criterios?: CriterioGherkin[];
}

interface ComponentePlan {
  nombre: string;
  worker: string;
}

interface HuGroup {
  componente: string;
  worker: string;
  hus: HuDetalle[];
}

type FiltroHU = 'todas' | 'sin_prd' | 'con_prd';

// ── Helper ────────────────────────────────────────────────────────────────────

function nombreSubagentePor(raw: string): string {
  const n = raw.toLowerCase();
  if (n.includes('critico') || n.includes('crítico'))           return 'Revisor Crítico';
  if (n.includes('backend'))                                    return 'Ingeniero Backend';
  if (n.includes('frontend'))                                   return 'Desarrollador Frontend';
  if (n.includes('datos') || n.includes('data'))                return 'Especialista de Datos';
  if (n.includes('integraci'))                                  return 'Integrador de Sistemas';
  if (n.includes('devops') || n.includes('infraestructura'))    return 'Ingeniero DevOps';
  if (n.includes('seguridad') || n.includes('privacidad'))      return 'Especialista en Seguridad';
  if (n.includes('arquitecto'))                                 return 'Arquitecto de Sistemas';
  if (n.includes('funcional'))                                  return 'Analista Funcional';
  if (n.includes('performance'))                                return 'Analista de Rendimiento';
  if (n.includes('riesgo'))                                     return 'Analista de Riesgos';
  if (n.includes('deuda'))                                      return 'Auditor de Deuda Técnica';
  if (n.includes('ux') || n.includes('experiencia'))            return 'Diseñador UX';
  if (n.includes('tecnico') || n.includes('técnico'))           return 'Arquitecto Técnico';
  if (n.includes('orch'))                                       return 'Coordinador IA';
  if (n.includes('po'))                                         return 'Product Owner';
  if (n.includes('lt'))                                         return 'Lead Técnico';
  return 'Agente IA';
}

function chipClase(subagente: string): string {
  const n = subagente.toLowerCase();
  if (n.includes('critico') || n.includes('crítico'))           return 'chip-critico';
  if (n.includes('backend'))                                    return 'chip-backend';
  if (n.includes('frontend'))                                   return 'chip-frontend';
  if (n.includes('datos'))                                      return 'chip-datos';
  if (n.includes('integracion') || n.includes('integraci'))     return 'chip-integraciones';
  if (n.includes('devops'))                                     return 'chip-devops';
  if (n.includes('seguridad'))                                  return 'chip-seguridad';
  return 'chip-orch';
}

function chipFamilia(subagente: string): string {
  const n = subagente.toLowerCase();
  if (n.includes('critico') || n.includes('crítico') || n.includes('riesgo') || n.includes('deuda')) return 'chip-familia-control';
  if (n.includes('datos') || n.includes('data'))                return 'chip-familia-datos';
  if (n.includes('backend') || n.includes('frontend') || n.includes('arquitecto') || n.includes('integraci') || n.includes('devops') || n.includes('infraestructura') || n.includes('seguridad') || n.includes('privacidad') || n.includes('performance') || n.includes('tecnico') || n.includes('técnico')) return 'chip-familia-tecnica';
  if (n.includes('funcional') || n.includes('ux') || n.includes('experiencia') || n.includes('impacto') || n.includes('legal') || n.includes('contexto') || n.includes('objetivo') || n.includes('vision') || n.includes('requisito')) return 'chip-familia-negocio';
  return 'chip-familia-orch';
}

// ── Componente ────────────────────────────────────────────────────────────────

@Component({
  selector: 'app-hu-aprobadas',
  standalone: true,
  imports: [CommonModule, RouterModule, FeatureShellComponent, LoadingScreenComponent],
  templateUrl: './hu-aprobadas.component.html',
  styleUrl: './hu-aprobadas.component.css',
})
export class HuAprobadasComponent implements OnInit {
  private http = inject(HttpClient);

  featureId = '';

  feature    = signal<Feature | null>(null);
  cargando   = signal(true);

  // HUs
  husDetalles   = signal<HuDetalle[]>([]);
  componentOrder = signal<Map<string, number>>(new Map());
  cargandoHUs   = signal(false);

  // PRDs
  prdsLista    = signal<PRD[]>([]);
  cargandoPRDs = signal(false);

  // Selection
  huSeleccionadas  = signal<Set<string>>(new Set());
  generandoPRD     = signal(false);

  // Expand/collapse
  huExpandidas = signal<Set<string>>(new Set());

  // Filter (Todas / Sin PRD / Con PRD)
  filtroHU = signal<FiltroHU>('todas');

  // ── Computed ──────────────────────────────────────────────────────────────

  /** Set of HU IDs already covered by at least one PRD (derived from HU estado field) */
  huIdsCubiertos = computed<Set<string>>(() => {
    return new Set(
      this.husDetalles()
        .filter((h) => h.estado === 'CON_PRD')
        .map((h) => h.id)
    );
  });

  husConPrdCount = computed(() => this.huIdsCubiertos().size);
  husSinPrdCount = computed(() =>
    Math.max(0, this.husDetalles().length - this.husConPrdCount())
  );

  /** HUs filtered by current filtroHU tab */
  husFiltradas = computed<HuDetalle[]>(() => {
    const hus = this.husOrdenadas();
    const filtro = this.filtroHU();
    const cubiertos = this.huIdsCubiertos();
    if (filtro === 'con_prd') return hus.filter((h) => cubiertos.has(h.id));
    if (filtro === 'sin_prd') return hus.filter((h) => !cubiertos.has(h.id));
    return hus;
  });

  husOrdenadas = computed<HuDetalle[]>(() => {
    const order = this.componentOrder();
    return [...this.husDetalles()].sort((a, b) => {
      const ai = (order.get(a.componente_desarrollo) ?? 999) * 1000 + (a.orden ?? 999);
      const bi = (order.get(b.componente_desarrollo) ?? 999) * 1000 + (b.orden ?? 999);
      return ai - bi;
    });
  });

  husAgrupadas = computed<HuGroup[]>(() => {
    const order = this.componentOrder();
    const cubiertos = this.huIdsCubiertos();
    const grupos = new Map<string, HuGroup>();
    for (const hu of this.husFiltradas()) {
      const key = hu.componente_desarrollo || 'General';
      if (!grupos.has(key)) {
        grupos.set(key, { componente: key, worker: hu.worker_responsable || '', hus: [] });
      }
      grupos.get(key)!.hus.push(hu);
    }
    // Within each group: HUs without PRD first, then HUs with PRD
    for (const grupo of grupos.values()) {
      grupo.hus.sort((a, b) => {
        const aCubierta = cubiertos.has(a.id) ? 1 : 0;
        const bCubierta = cubiertos.has(b.id) ? 1 : 0;
        if (aCubierta !== bCubierta) return aCubierta - bCubierta;
        return (a.orden ?? 999) - (b.orden ?? 999);
      });
    }
    return Array.from(grupos.values()).sort((a, b) =>
      (order.get(a.componente) ?? 999) - (order.get(b.componente) ?? 999)
    );
  });

  globalIndexMap = computed<Map<string, number>>(() => {
    const map = new Map<string, number>();
    this.husOrdenadas().forEach((hu, i) => map.set(hu.id, i + 1));
    return map;
  });

  algunaSeleccionada = computed(() => this.huSeleccionadas().size > 0);

  /** True cuando TODAS las HUs tienen PRD — habilita el paso a Lista para Desarrollo. */
  todasCubiertas = computed(() =>
    this.husDetalles().length > 0 && this.husSinPrdCount() === 0
  );

  /** True cuando la feature ya está en LISTA_PARA_DESARROLLO (oculta el botón de transición). */
  yaEnListaDev = computed(() =>
    this.feature()?.estado_flujo_feature === 'LISTA_PARA_DESARROLLO'
  );

  transitandoListaDev = signal(false);

  get todasSeleccionadas(): boolean {
    const visible = this.husFiltradas();
    return visible.length > 0 && visible.every((h) => this.huSeleccionadas().has(h.id));
  }

  // ── Init ──────────────────────────────────────────────────────────────────

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private featureSvc: FeatureService,
    private hitlSvc: HitlService,
    private toast: ToastService,
  ) {}

  ngOnInit(): void {
    this.featureId = this.route.snapshot.paramMap.get('id') ?? '';
    this.cargarFeature();
  }

  private cargarFeature(): void {
    this.featureSvc.obtener(this.featureId).subscribe({
      next: (f) => {
        this.feature.set(f);
        const estado = f.estado_flujo_feature;
        const validos = ['HU_APROBADAS', 'LISTA_PARA_DESARROLLO', 'GENERANDO_PRD'];
        if (!validos.includes(estado)) {
          this.cargando.set(false);
          this.toast.info('Estado no coincide', `Feature en "${estado}".`);
          this.router.navigate(['/'], { queryParams: { proyecto: f.proyecto_id } });
          return;
        }
        this.cargando.set(false);
        this.cargarPlanYHUs();
        this.cargarPRDs();
      },
      error: (e) => {
        this.toast.fromHttpError(e, 'Error al cargar feature');
        this.cargando.set(false);
      },
    });
  }

  private cargarPlanYHUs(): void {
    this.cargandoHUs.set(true);
    this.http.get<{ id: string; componentes_desarrollo: Record<string, unknown>; total_hus_estimadas: number }[]>(
      `${environment.apiUrl}/planes-desarrollo/?feature_id=${this.featureId}`
    ).subscribe({
      next: (plans) => {
        if (plans.length > 0) {
          const plan = plans[0];
          const planData = plan.componentes_desarrollo;
          if (planData) {
            const comps = ((planData['componentes'] as Record<string, unknown>[] | undefined) ?? []).map((c) => ({
              nombre: String(c['nombre'] ?? ''),
              worker: String(c['worker'] ?? ''),
            }));
            const order = new Map<string, number>();
            comps.forEach((c, i) => order.set(c.nombre, i));
            this.componentOrder.set(order);
          }
          this.fetchHUs(plan.id);
        } else {
          this.cargandoHUs.set(false);
        }
      },
      error: () => this.cargandoHUs.set(false),
    });
  }

  private fetchHUs(planId: string): void {
    this.http.get<HuDetalle[]>(
      `${environment.apiUrl}/historias-usuario/?plan_desarrollo_id=${planId}`
    ).subscribe({
      next: (hus) => {
        this.husDetalles.set(hus);
        this.cargandoHUs.set(false);
      },
      error: () => this.cargandoHUs.set(false),
    });
  }

  cargarPRDs(): void {
    this.cargandoPRDs.set(true);
    this.hitlSvc.getPrdsPorFeature(this.featureId).subscribe({
      next: (prds) => {
        this.prdsLista.set(
          prds.sort((a, b) => (b.creado_en ?? '').localeCompare(a.creado_en ?? ''))
        );
        this.cargandoPRDs.set(false);
      },
      error: () => this.cargandoPRDs.set(false),
    });
  }

  // ── Selección ─────────────────────────────────────────────────────────────

  toggleHU(id: string): void {
    this.huSeleccionadas.update((s) => {
      const next = new Set(s);
      if (next.has(id)) next.delete(id); else next.add(id);
      return next;
    });
  }

  estaSeleccionada(id: string): boolean {
    return this.huSeleccionadas().has(id);
  }

  seleccionarTodas(seleccionar: boolean): void {
    if (seleccionar) {
      this.huSeleccionadas.update((s) => {
        const next = new Set(s);
        this.husFiltradas().forEach((h) => next.add(h.id));
        return next;
      });
    } else {
      this.huSeleccionadas.update((s) => {
        const next = new Set(s);
        this.husFiltradas().forEach((h) => next.delete(h.id));
        return next;
      });
    }
  }

  seleccionarSinPRD(): void {
    const cubiertos = this.huIdsCubiertos();
    this.huSeleccionadas.set(
      new Set(this.husDetalles().filter((h) => !cubiertos.has(h.id)).map((h) => h.id))
    );
  }

  // ── Acciones ──────────────────────────────────────────────────────────────

  generarPRD(): void {
    const huIds = Array.from(this.huSeleccionadas());
    if (!huIds.length) return;
    this.generandoPRD.set(true);
    this.hitlSvc.lanzarPRD({
      feature_id: this.featureId,
      proyecto_id: this.feature()?.proyecto_id ?? '',
      hu_ids: huIds,
    }).subscribe({
      next: (resp: LanzarPRDResponse) => {
        this.generandoPRD.set(false);
        this.router.navigate(['/generando-prd', resp.prd_id], {
          state: { feature: this.feature() }
        });
      },
      error: (e) => {
        this.toast.error('Error al lanzar PRD', e?.error?.detail ?? e?.message);
        this.generandoPRD.set(false);
      },
    });
  }

  verPRD(prdId: string): void {
    this.router.navigate(['/generando-prd', prdId], {
      state: { feature: this.feature() }
    });
  }

  pasarAListaDesarrollo(): void {
    if (!this.todasCubiertas() || this.transitandoListaDev()) return;
    this.transitandoListaDev.set(true);
    this.featureSvc.transicionarEstado(this.featureId, { estado_flujo_feature: 'LISTA_PARA_DESARROLLO' }).subscribe({
      next: (f) => {
        this.feature.set(f);
        this.toast.success('Lista para Desarrollo', 'Todas las HUs tienen PRD. La feature pasa a desarrollo.');
        this.transitandoListaDev.set(false);
        this.router.navigate(['/'], { queryParams: { proyecto: f.proyecto_id } });
      },
      error: (e) => {
        this.toast.error('Error al transicionar', e?.error?.detail ?? e?.message);
        this.transitandoListaDev.set(false);
      },
    });
  }

  volver(): void {
    const f = this.feature();
    this.router.navigate(['/'], { queryParams: { proyecto: f?.proyecto_id } });
  }

  // ── Helpers ───────────────────────────────────────────────────────────────

  chipClase(subagente: string): string    { return chipClase(subagente); }
  chipFamilia(subagente: string): string  { return chipFamilia(subagente); }
  nombreSubagente(raw: string): string    { return nombreSubagentePor(raw); }

  esCubierta(huId: string): boolean {
    return this.huIdsCubiertos().has(huId);
  }

  toggleExpand(huId: string): void {
    this.huExpandidas.update((s) => {
      const next = new Set(s);
      if (next.has(huId)) next.delete(huId); else next.add(huId);
      return next;
    });
  }

  estaExpandida(huId: string): boolean {
    return this.huExpandidas().has(huId);
  }

  escenarioLabel(escenario: string): string {
    const map: Record<string, string> = {
      EXITOSO: 'Exitoso', ERROR: 'Error', REGLA_NEGOCIO: 'Regla de negocio',
      PERFORMANCE: 'Performance', SEGURIDAD: 'Seguridad', CONCURRENCIA: 'Concurrencia',
    };
    return map[escenario] ?? escenario;
  }

  escenarioClase(escenario: string): string {
    const map: Record<string, string> = {
      EXITOSO: 'gherkin-exitoso', ERROR: 'gherkin-error',
      REGLA_NEGOCIO: 'gherkin-regla', PERFORMANCE: 'gherkin-perf',
      SEGURIDAD: 'gherkin-seg', CONCURRENCIA: 'gherkin-conc',
    };
    return map[escenario] ?? 'gherkin-default';
  }

  estadoPRDLabel(estado: string): string {
    const map: Record<string, string> = {
      INICIANDO: 'Iniciando',
      GENERANDO: 'Generando',
      EN_CONSTRUCCION: 'En construcción',
      EN_REVISION_LT: 'Revisión LT',
      APROBADO: 'Aprobado',
      ERROR: 'Error',
    };
    return map[estado] ?? estado;
  }
}
