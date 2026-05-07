// ── Enums ─────────────────────────────────────────────────────────────────────

export type EstadoFlujoFeature =
  | 'BORRADOR'
  | 'DIAGNOSTICANDO'
  | 'ELICITANDO'
  | 'ELICITACION_COMPLETADA'
  | 'GI_BORRADOR'
  | 'DEFINIENDO_REQ_TECNICOS'
  | 'GI_FINAL_PENDIENTE'
  | 'REQ_TECNICOS_APROBADOS'
  | 'GENERANDO_HU'
  | 'HU_APROBADAS'
  | 'LISTA_PARA_DESARROLLO';

export type RolUsuario = 'PO' | 'LT' | 'ADMIN';

// ── Roles BSS (grupos del IdP MFA) ───────────────────────────────────────────

/** Roles provistos por el IdP MFA — viajan raw en el JWT claim 'roles'. */
export type BssRole = 'bss_admin' | 'bss_lt' | 'bss_po' | 'bss_viewer' | 'bss_dev';

/** Lista de roles BSS válidos para validación centralizada. */
export const BSS_ROLES_VALIDOS: BssRole[] = [
  'bss_admin',
  'bss_lt',
  'bss_po',
  'bss_viewer',
  'bss_dev',
];

/** Etiquetas legibles por rol para mostrar en la UI. */
export const BSS_ROLE_LABELS: Record<BssRole, string> = {
  bss_admin:  'Administrador',
  bss_lt:     'Lead Técnico',
  bss_po:     'Product Owner',
  bss_viewer: 'Visualizador',
  bss_dev:    'Desarrollador',
};

// ── Proyecto ──────────────────────────────────────────────────────────────────

export interface Proyecto {
  id: string;
  nombre: string;
  descripcion?: string;
  propietario_id: string;
  creado_en: string;
  actualizado_en: string;
}

export interface ProyectoCreate {
  nombre: string;
  descripcion?: string;
  propietario_id: string;
}

// ── Usuario ───────────────────────────────────────────────────────────────────

export interface Usuario {
  id: string;
  nombre: string;
  email: string;
  rol: RolUsuario;
  bss_roles?: string[];
  activo?: boolean;
  creado_en?: string;
}

// ── Feature ───────────────────────────────────────────────────────────────────

export interface Feature {
  id: string;
  titulo_idea: string;
  descripcion_idea: string;
  estado_flujo_feature: EstadoFlujoFeature;
  proyecto_id: string;
  lt_responsable_id?: string;
  gi_artefacto_id?: string;
  repo_url?: string | null;
  creado_en: string;
  actualizado_en: string;
}

export interface FeatureCreate {
  titulo_idea: string;
  descripcion_idea: string;
  proyecto_id: string;
  lt_responsable_id?: string;
  repo_url?: string | null;
}

// ── Interrupt HITL ────────────────────────────────────────────────────────────

export type TipoInterrupt =
  | 'DIAGNOSTICO_REVISION'
  | 'COMPRENSION_REVISION'
  | 'TANDA_PREGUNTAS'
  | 'GI_BORRADOR_REVISION'
  | 'GI_REVISION'
  | 'PLAN_REVISION'
  | 'HU_REVISION';
export type EstadoInterrupt = 'ESPERANDO_RESPUESTA' | 'RESPONDIDO' | 'ABANDONADO';

export interface InterruptHITL {
  id: string;
  feature_id: string;
  tipo: TipoInterrupt;
  payload: Record<string, unknown>;
  estado: EstadoInterrupt;
  thread_id?: string;
  creado_en: string;
}

export interface InterruptResponder {
  interrupt_id: string;
  tipo: 'CONFIRMACION' | 'APROBACION' | 'CORRECCION' | 'ABANDONO';
  payload: Record<string, unknown>;
}

// ── Artefacto Memoria ─────────────────────────────────────────────────────────

export interface ArtefactoMemoria {
  id: string;
  feature_id: string;
  tipo_artefacto: string;
  grafo_id?: string;
  contenido: Record<string, unknown>;
  version: number;
  creado_en: string;
}

// ── GI Borrador (Grafo 1) ─────────────────────────────────────────────────────

export interface GiBorradorSeccion {
  titulo: string;
  contenido: string;
  estado: 'COMPLETO' | 'PARCIAL' | 'PENDIENTE';
  ronda?: number;
}

// Tipos del contenido del GI Borrador generado por el Grafo 1
export interface GiCasoUso {
  id: string;
  actor: string;
  titulo: string;
  flujoNormal: string;
  flujoAlternativo?: string | null;
  precondiciones: string;
  postcondiciones: string;
  condicionesBorde?: string[];
}

export interface GiReglaNegocio {
  id: string;
  tipo: 'RESTRICCION' | 'PROCESO' | 'DISPARADOR' | string;
  condicion: string;
  descripcion: string;
}

export interface GiCriterioAceptacion {
  id: string;
  moscow: 'MUST' | 'SHOULD' | 'COULD' | 'WONT' | string;
  descripcion: string;
  origenId?: string;
}

export interface GiFlujoUX {
  pantalla: string;
  estadosUI: string[];
  accesibilidad: string;
}

export interface GiEntidadDatos {
  nombre: string;
  owner: string;
  accion: 'NUEVA' | 'MODIFICADA' | string;
  sensible: boolean;
  cicloVida: string;
}

export interface GiRequisitoLegal {
  tipo: string;
  aplicable: boolean;
  descripcion: string;
}

export interface GiDependenciaExterna {
  tipo: string;
  sistema: string;
  descripcion: string;
}

export interface GiVacio {
  area: string;
  descripcion: string;
}

export interface GiCalidadRequisito {
  requisitoId: string;
  dimensionFallida: string;
  descripcionProblema: string;
  accionRequerida: string;
}

export interface GiRequirementSmell {
  tipo: string;
  texto: string;
  descripcion: string;
  sugerencia: string;
}

export interface GiSupuesto {
  supuesto: string;
  riesgo: string;
}

export interface GiRiesgoTemprano {
  impacto: 'ALTO' | 'MEDIO' | 'BAJO' | string;
  descripcion: string;
}

export interface GiCasoBorde {
  descripcion: string;
  impacto: string;
}

export interface GiImpacto {
  modulosAfectados: string[];
  featuresAfectadas: string[];
  superficieRegresion: string;
}

export interface GiBorradorContenido {
  version?: number;
  feature_id?: string;
  segmentacion?: string;
  alcanceMVP?: string;
  flujoExtremoAExtremo?: string;
  evaluacionAlcance?: { tipo: string; justificacion: string; recomendacion?: string | null };
  casosDeUso?: GiCasoUso[];
  reglasNegocio?: GiReglaNegocio[];
  criteriosAceptacionPreliminares?: GiCriterioAceptacion[];
  flujosUX?: GiFlujoUX[];
  entidadesDatos?: GiEntidadDatos[];
  impactoEsquema?: string;
  requisitosLegales?: GiRequisitoLegal[];
  dependenciasExternas?: GiDependenciaExterna[];
  vaciosDetectados?: GiVacio[];
  calidadRequisitos?: GiCalidadRequisito[];
  requirementsSmells?: GiRequirementSmell[];
  supuestosImplicitos?: GiSupuesto[];
  riesgosTecnicosTemprano?: GiRiesgoTemprano[];
  casosBorde?: GiCasoBorde[];
  impacto?: GiImpacto;
  interaccionesNoTriviales?: Array<{ tipo: string; descripcion: string }>;
  stakeholdersIREB?: Array<{ nombre: string; categoria: string; requisitoORestriccion: string }>;
  conflictos?: unknown[];
  conflictosADR?: unknown[];
  contradiccionesDetectadas?: unknown[];
  restriccionesTecnicas?: Array<{ descripcion: string; impactoFuncional: string }>;
  componentesImplicados?: Array<{ nombre: string; rol: string }>;
  correccionesPO?: string | null;
  ambiguedadesFuncionales?: Array<{ tipo: string; contexto: string; pregunta: string }>;
  dependenciasEntreRequisitos?: Array<{ requisitoOrigen: string; requisitoDependiente: string; naturaleza: string; bloqueaDesarrollo: boolean }>;
  dependenciasTecnicasInternas?: Array<{ sistema: string; descripcion: string }>;
  restriccionesExternas?: Array<{ sistema: string; descripcion: string }>;
  requisitosTransicion?: Array<{ descripcion: string; impactoUsuario: string }>;
  justificacionSegmentacion?: string;
}

export interface GiBorrador {
  // Estructura real que devuelve el backend (wrapping el contenido)
  version: string | number;
  feature_id: string;
  estado: 'EN_CONSTRUCCION' | 'BORRADOR';
  // Campos del GI antiguo (compatibilidad)
  descripcionGeneral?: string;
  criteriosAceptacion?: Array<{ id: string; descripcion: string }>;
  requisitosNoFuncionales?: Array<{ id: string; metrica: string; valor: string; unidad?: string }>;
  flujosPrincipales?: Array<{ id: string; nombre: string; pasos: string[] }>;
  consideracionesLegales?: string;
  impactoModulos?: string;
  secciones?: GiBorradorSeccion[];
  pendientes?: string[];
  rondaActual?: number;
  totalRondas?: number;
  // Contenido rico del Grafo 1 (estructura nueva)
  contenido?: GiBorradorContenido;
}

// ── Sesión Elicitación ────────────────────────────────────────────────────────

export interface SesionElicitacion {
  id: string;
  feature_id: string;
  numero: number;
  cerrada: boolean;
  creado_en: string;
}

// ── Estado descriptivo de la feature en el stepper ────────────────────────────

export interface StepInfo {
  label: string;
  estado: EstadoFlujoFeature;
  index: number;
}

// ── GI Final (Grafo 2) ────────────────────────────────────────────────────────

export interface NfrTecnico {
  metrica: string;
  valor: string | number;
  unidad: string;
  tipo?: string;
  contexto?: string;
}

export interface AdrTecnico {
  titulo: string;
  tipo: string;
  decision: string;
  contexto?: string;
  alternativas?: string | string[];
  consecuencias?: string | string[];
  responsable?: string;
}

export interface ComponenteTecnico {
  nombre: string;
  responsabilidad: string;
  capa?: string;
  tecnologia?: string;
  dependencias?: string[];
}

export interface IntegracionTecnica {
  sistema: string;
  tipo: string;
  descripcion?: string;
  protocolo?: string;
}

export interface RiesgoTecnico {
  impacto: 'CRITICO' | 'ALTO' | 'MEDIO' | 'BAJO' | string;
  descripcion: string;
  mitigacion?: string;
  probabilidad?: string;
}

export interface DeudaTecnicaGI {
  tbds?: Array<{ descripcion: string; owner?: string; deadline?: string }>;
  atajos?: Array<{ descripcion: string; impacto?: string }>;
  refactorizaciones?: Array<{ descripcion: string; prioridad?: string }>;
}

export interface DevOpsTecnico {
  ci?: string;
  cd?: string;
  monitoreo?: string;
  alertas?: string[];
  ambientes?: string[];
}

export interface GiFinalContenido {
  descripcionFuncional?: string;
  nfrs?: NfrTecnico[];
  adrs?: AdrTecnico[];
  componentesTecnicos?: ComponenteTecnico[];
  integraciones?: IntegracionTecnica[];
  devops?: DevOpsTecnico;
  riesgos?: RiesgoTecnico[];
  migraciones?: Array<{ descripcion: string; tipo?: string }>;
  cambiosEsquema?: Array<{ tabla: string; cambio: string }>;
  deudaTecnica?: DeudaTecnicaGI;
  tbds?: Array<{ descripcion: string; owner?: string; deadline?: string }>;
}

export interface GiFinal {
  version?: string | number;
  feature_id?: string;
  estado?: string;
  contenido?: GiFinalContenido;
}

export interface WorkerCompletadoPayload {
  subagente: string;
  ronda: number;
  analisis: string;
  itemsNuevos?: string[];
  itemsCerrados?: string[];
  adrsEscritos?: number;
  preguntasLT?: string[];
}

export interface SesionTecnicaHistorial {
  sesion: Record<string, unknown> | null;
  tandas: Array<{
    tanda: Record<string, unknown>;
    respuesta: Record<string, unknown> | null;
  }>;
}

export const STEPS: StepInfo[] = [
  { label: '1 · Borrador',       estado: 'BORRADOR',                  index: 0 },
  { label: '2 · Diagnosticando', estado: 'DIAGNOSTICANDO',            index: 1 },
  { label: '3 · Elicitando',     estado: 'ELICITANDO',                index: 2 },
  { label: '4 · Elic. Completa', estado: 'ELICITACION_COMPLETADA',    index: 3 },
  { label: '5 · GI Borrador',    estado: 'GI_BORRADOR',               index: 4 },
  { label: '6 · Def. Técnica',   estado: 'DEFINIENDO_REQ_TECNICOS',   index: 5 },
  { label: '7 · GI Final Pend.', estado: 'GI_FINAL_PENDIENTE',        index: 6 },
  { label: '8 · Req. Aprobados', estado: 'REQ_TECNICOS_APROBADOS',    index: 7 },
  { label: '9 · Gen. HU',        estado: 'GENERANDO_HU',              index: 8 },
  { label: '10 · HU Aprobadas',  estado: 'HU_APROBADAS',              index: 9 },
  { label: '11 · Lista Dev',     estado: 'LISTA_PARA_DESARROLLO',     index: 10 },
];

// ── Sesión de autenticación cross-app ─────────────────────────────────────────

/** Representa la sesión validada con el security-apigateway. */
export interface AuthSession {
  /** Token JWT emitido por security-apigateway (BotSquad JWT). */
  token: string;
  /** Nombre de usuario (campo `username` del payload JWT). */
  username: string;
  /** Nombre de pila del usuario. */
  firstName: string;
  /** Apellido del usuario. */
  lastName: string;
  /** Roles/grupos asignados al usuario en el gateway. */
  roles: string[];
  /** ID interno del usuario en el microservicio de usuarios. */
  userId?: string;
  /** Rol BSS activo seleccionado por el usuario (null si aún no ha seleccionado). */
  activeRole?: BssRole;
}
