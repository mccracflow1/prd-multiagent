"""
CRUD + transiciones de estado para /features.
Implementa la máquina de estados descrita en docs/dominio/maquina-estados.mmd.
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from ..dependencies import DbSession
from ...services import (
    feature_service,
    artefacto_service,
    componente_service,
    adr_service,
    nfr_service,
    plan_service,
)
from ...services.graph_launcher import GraphLauncher, ESTADOS_INTERNOS_PERMITIDOS
from ...models.domain import EstadoFlujoFeature, TipoArtefacto
from ...schemas.domain import (
    FeatureCreate,
    FeatureRead,
    FeatureUpdate,
    FeatureEstadoUpdate,
    FeatureAprobacionGI,
    FeatureResumen,
    ArtefactoMemoriaRead,
    ComponenteTecnicoRead,
    ADRRead,
    NFRRead,
    PlanDesarrolloRead,
    IniciarGeneracionPRDRequest,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/features", tags=["Features"])

_HTTPS_422 = status.HTTP_422_UNPROCESSABLE_ENTITY
_HTTPS_404 = status.HTTP_404_NOT_FOUND


def _assert_feature_found(feature, feature_id):
    if not feature:
        raise HTTPException(_HTTPS_404, "Feature no encontrada")


def _assert_feature_state(feature, allowed_states: set, msg: str):
    if feature.estado_flujo_feature not in allowed_states:
        raise HTTPException(_HTTPS_422, msg.format(actual=feature.estado_flujo_feature))


async def _transicionar_seguro(service, db, feature_id, nuevo_estado, extra=None):
    try:
        return await service.transicionar(db, id=feature_id, nuevo_estado=nuevo_estado, extra=extra or None)
    except ValueError as e:
        raise HTTPException(_HTTPS_422, str(e))


async def _intentar_auto_advance(service, db, feature_id, desde_estado, a_estado, grafo_lanzador=None):
    try:
        feature = await service.transicionar(db, id=feature_id, nuevo_estado=a_estado)
        if grafo_lanzador and feature:
            await grafo_lanzador(feature)
        return feature
    except ValueError:
        return None


async def _cerrar_sesion_si_elic_completada(service, db, feature_id, nuevo_estado):
    if nuevo_estado == EstadoFlujoFeature.ELICITACION_COMPLETADA:
        await service.cerrar_sesion_activa(db, feature_id=feature_id)


def _build_estado_invalid_msg(estado_actual, estados_validos: set) -> str:
    return f"La feature debe estar en {', '.join(s.value for s in estados_validos)} (estado actual: {estado_actual})"


# ── CRUD BASE ────────────────────────────────────────────────────────────────

@router.post("/", response_model=FeatureRead, status_code=status.HTTP_201_CREATED)
async def crear_feature(data: FeatureCreate, db: DbSession):
    return await feature_service.create(db, obj_in=data.model_dump())


@router.get("/", response_model=list[FeatureRead])
async def listar_features(
    db: DbSession, proyecto_id: uuid.UUID | None = None, skip: int = 0, limit: int = 100
):
    if proyecto_id:
        return await feature_service.listar_por_proyecto(db, proyecto_id=proyecto_id, skip=skip, limit=limit)
    return await feature_service.list(db, skip=skip, limit=limit)


@router.get("/{feature_id}", response_model=FeatureRead)
async def obtener_feature(feature_id: uuid.UUID, db: DbSession):
    obj = await feature_service.get(db, feature_id)
    _assert_feature_found(obj, feature_id)
    return obj


@router.put("/{feature_id}", response_model=FeatureRead)
async def actualizar_feature(feature_id: uuid.UUID, data: FeatureUpdate, db: DbSession):
    obj = await feature_service.update(db, id=feature_id, obj_in=data.model_dump(exclude_unset=True))
    _assert_feature_found(obj, feature_id)
    return obj


@router.delete("/{feature_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_feature(feature_id: uuid.UUID, db: DbSession):
    ok = await feature_service.delete(db, id=feature_id)
    if not ok:
        raise HTTPException(_HTTPS_404, "Feature no encontrada")


# ── TRANSICIONES DE ESTADO ───────────────────────────────────────────────────

@router.patch("/{feature_id}/estado", response_model=FeatureRead)
async def transicionar_estado(
    feature_id: uuid.UUID,
    data: FeatureEstadoUpdate,
    background_tasks: BackgroundTasks,
    launcher: GraphLauncher,
    db: DbSession,
):
    """
    Transiciones manuales (usuario PO o LT vía portal).
    Incluye disparos de grafos como BackgroundTasks.
    """
    feature = await feature_service.get(db, feature_id)
    _assert_feature_found(feature, feature_id)

    nuevo_estado = data.estado_flujo_feature

    if nuevo_estado == EstadoFlujoFeature.REQ_TECNICOS_APROBADOS:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Use PATCH /features/{id}/aprobar-gi para esta transición (requiere DSR checklist).",
        )

    extra = {"gi_artefacto_id": data.gi_artefacto_id} if data.gi_artefacto_id else None
    feature = await _transicionar_seguro(feature_service, db, feature_id, nuevo_estado, extra)

    await _cerrar_sesion_si_elic_completada(feature_service, db, feature_id, nuevo_estado)

    if nuevo_estado == EstadoFlujoFeature.ELICITACION_COMPLETADA and data.gi_artefacto_id:
        await _intentar_auto_advance(
            feature_service, db, feature_id,
            EstadoFlujoFeature.ELICITACION_COMPLETADA,
            EstadoFlujoFeature.GI_BORRADOR,
        )

    if feature and feature.estado_flujo_feature == EstadoFlujoFeature.GI_BORRADOR:
        async def _lanzar_grafo_2(f):
            background_tasks.add_task(
                launcher.lanzar_grafo_2,
                str(feature_id),
                str(f.proyecto_id) if f.proyecto_id else "",
                f.repo_url,
            )
        feature = await _intentar_auto_advance(
            feature_service, db, feature_id,
            EstadoFlujoFeature.GI_BORRADOR,
            EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS,
            _lanzar_grafo_2,
        )

    return feature


@router.patch("/{feature_id}/aprobar-gi", response_model=FeatureRead)
async def aprobar_gi_final(
    feature_id: uuid.UUID,
    data: FeatureAprobacionGI,
    background_tasks: BackgroundTasks,
    launcher: GraphLauncher,
    db: DbSession,
):
    """
    GI_FINAL_PENDIENTE → REQ_TECNICOS_APROBADOS → GENERANDO_HU (auto).
    Requiere DSR checklist completo (6 ítems).
    Tras aprobar el GI Final lanza el Grafo 3 automáticamente.
    """
    if data.estado_flujo_feature != EstadoFlujoFeature.REQ_TECNICOS_APROBADOS:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "estadoFlujo debe ser REQ_TECNICOS_APROBADOS",
        )

    campos_dsr = data.dsr_checklist.model_dump()
    fallidos = [k for k, v in campos_dsr.items() if not v]
    if fallidos:
        raise HTTPException(
            _HTTPS_422,
            {"error": "DSR_INCOMPLETO", "items_fallidos": fallidos},
        )

    feature = await _transicionar_seguro(
        feature_service, db, feature_id, EstadoFlujoFeature.REQ_TECNICOS_APROBADOS
    )

    async def _lanzar_grafo_3(f):
        background_tasks.add_task(
            launcher.lanzar_grafo_3,
            str(feature_id),
            str(f.proyecto_id) if f.proyecto_id else "",
        )
    feature = await _intentar_auto_advance(
        feature_service, db, feature_id,
        EstadoFlujoFeature.REQ_TECNICOS_APROBADOS,
        EstadoFlujoFeature.GENERANDO_HU,
        _lanzar_grafo_3,
    )

    return feature


# ── LECTURA DE ARTEFACTOS DE AGENTE ──────────────────────────────────────────

@router.get("/{feature_id}/diagnostico")
async def get_diagnostico(feature_id: uuid.UUID, db: DbSession):
    diag = await artefacto_service.get_ultimo_por_tipo(db, feature_id=feature_id, tipo=TipoArtefacto.SE_DIAG)
    comp = await artefacto_service.get_ultimo_por_tipo(db, feature_id=feature_id, tipo=TipoArtefacto.SE_COMP)
    return {
        "diagnostico": ArtefactoMemoriaRead.model_validate(diag) if diag else None,
        "comprension": ArtefactoMemoriaRead.model_validate(comp) if comp else None,
    }


@router.get("/{feature_id}/diagnostico/historial")
async def get_diagnostico_historial(feature_id: uuid.UUID, db: DbSession):
    """Retorna todas las versiones de SE_DIAG y SE_COMP ordenadas de más antigua a más nueva.

    Usado por el frontend para reconstruir el hilo completo de la conversación al recargar.
    """
    diags = await artefacto_service.listar_versiones(db, feature_id=feature_id, tipo=TipoArtefacto.SE_DIAG)
    comps = await artefacto_service.listar_versiones(db, feature_id=feature_id, tipo=TipoArtefacto.SE_COMP)
    return {
        "diagnosticos": [ArtefactoMemoriaRead.model_validate(d) for d in diags],
        "comprensiones": [ArtefactoMemoriaRead.model_validate(c) for c in comps],
    }


@router.get("/{feature_id}/gi")
async def get_gi_final(feature_id: uuid.UUID, db: DbSession):
    gi = await artefacto_service.get_ultimo_por_tipo(db, feature_id=feature_id, tipo=TipoArtefacto.GI_FINAL)
    if not gi:
        raise HTTPException(_HTTPS_404, "GI Final no encontrado")
    return ArtefactoMemoriaRead.model_validate(gi)


@router.get("/{feature_id}/gi-borrador")
async def get_gi_borrador(feature_id: uuid.UUID, db: DbSession):
    gi = await artefacto_service.get_ultimo_por_tipo(db, feature_id=feature_id, tipo=TipoArtefacto.GI_BORRADOR)
    if not gi:
        raise HTTPException(_HTTPS_404, "GI Borrador no encontrado")
    return ArtefactoMemoriaRead.model_validate(gi)


@router.get("/{feature_id}/resumen", response_model=FeatureResumen)
async def get_resumen(feature_id: uuid.UUID, db: DbSession):
    feature = await feature_service.get(db, feature_id)
    _assert_feature_found(feature, feature_id)
    gi = await artefacto_service.get_ultimo_por_tipo(db, feature_id=feature_id, tipo=TipoArtefacto.GI_FINAL)
    componentes = await componente_service.listar_por_feature(db, feature_id=feature_id)
    adrs = await adr_service.listar_por_feature(db, feature_id=feature_id)
    nfrs = await nfr_service.listar_por_feature(db, feature_id=feature_id)
    plan = await plan_service.get_por_feature(db, feature_id=feature_id)
    return FeatureResumen(
        feature=FeatureRead.model_validate(feature),
        gi_final=ArtefactoMemoriaRead.model_validate(gi) if gi else None,
        componentes_tecnicos=[ComponenteTecnicoRead.model_validate(c) for c in componentes],
        adrs=[ADRRead.model_validate(a) for a in adrs],
        nfrs=[NFRRead.model_validate(n) for n in nfrs],
        plan_desarrollo=PlanDesarrolloRead.model_validate(plan) if plan else None,
    )


# ── RELANZAR GRAFO 0 ─────────────────────────────────────────────────────────

@router.post("/{feature_id}/relanzar-diagnostico", response_model=FeatureRead)
async def relanzar_diagnostico(
    feature_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    launcher: GraphLauncher,
    db: DbSession,
):
    """Re-lanza el Grafo 0 para una feature en estado DIAGNOSTICANDO.

    Útil tras un reset manual o cuando el grafo terminó sin avanzar de estado.
    """
    feature = await feature_service.get(db, feature_id)
    _assert_feature_found(feature, feature_id)

    _assert_feature_state(
        feature,
        {EstadoFlujoFeature.DIAGNOSTICANDO},
        f"La feature debe estar en DIAGNOSTICANDO (estado actual: {feature.estado_flujo_feature})",
    )

    lt_id = str(feature.lt_responsable_id) if feature.lt_responsable_id else "00000000-0000-0000-0000-000000000000"
    background_tasks.add_task(
        launcher.lanzar_grafo_0,
        str(feature_id),
        feature.titulo_idea,
        feature.descripcion_idea,
        str(feature.proyecto_id),
        lt_id,
    )
    return feature


# ── INICIAR DEFINICIÓN TÉCNICA (LT) ──────────────────────────────────────────

@router.post("/{feature_id}/iniciar-definicion-tecnica", response_model=FeatureRead)
async def iniciar_definicion_tecnica(
    feature_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    launcher: GraphLauncher,
    db: DbSession,
):
    """Relanza el Grafo 2 en caso de fallo o para forzar reinicio.

    Normalmente el Grafo 2 se lanza automáticamente al confirmar el cierre de
    elicitación (transición GI_BORRADOR → DEFINIENDO_REQ_TECNICOS automática).
    Este endpoint permite al LT relanzarlo si el grafo falló o se necesita reiniciar.
    Acepta la feature en GI_BORRADOR o DEFINIENDO_REQ_TECNICOS.
    """
    feature = await feature_service.get(db, feature_id)
    _assert_feature_found(feature, feature_id)

    estados_validos = {EstadoFlujoFeature.GI_BORRADOR, EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS}
    _assert_feature_state(
        feature,
        estados_validos,
        f"La feature debe estar en GI_BORRADOR o DEFINIENDO_REQ_TECNICOS (estado actual: {feature.estado_flujo_feature})",
    )

    if feature.estado_flujo_feature == EstadoFlujoFeature.GI_BORRADOR:
        feature = await _transicionar_seguro(
            feature_service, db, feature_id, EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS
        )

    background_tasks.add_task(
        launcher.lanzar_grafo_2,
        str(feature_id),
        str(feature.proyecto_id) if feature.proyecto_id else "",
        feature.repo_url,
    )

    return feature


# ── INICIAR GENERACIÓN HU (PO) ────────────────────────────────────────────────

@router.post("/{feature_id}/iniciar-generacion-hu", response_model=FeatureRead)
async def iniciar_generacion_hu(
    feature_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    launcher: GraphLauncher,
    db: DbSession,
):
    """El PO inicia la generación de Historias de Usuario (activa Grafo 3).

    Requiere que la feature esté en REQ_TECNICOS_APROBADOS.
    Transiciona a GENERANDO_HU y lanza el Grafo 3 en background.
    en GENERANDO_HU para que la pantalla S8 lo recoja cuando esté implementado.
    """
    feature = await feature_service.get(db, feature_id)
    _assert_feature_found(feature, feature_id)

    _assert_feature_state(
        feature,
        {EstadoFlujoFeature.REQ_TECNICOS_APROBADOS},
        f"La feature debe estar en REQ_TECNICOS_APROBADOS (estado actual: {feature.estado_flujo_feature})",
    )

    feature = await _transicionar_seguro(feature_service, db, feature_id, EstadoFlujoFeature.GENERANDO_HU)

    background_tasks.add_task(
        launcher.lanzar_grafo_3,
        str(feature_id),
        str(feature.proyecto_id) if feature.proyecto_id else "",
    )

    return feature


# ── INICIAR GENERACIÓN PRD (PO/LT) ───────────────────────────────────────────

@router.post("/{feature_id}/iniciar-generacion-prd")
async def iniciar_generacion_prd(
    feature_id: uuid.UUID,
    data: IniciarGeneracionPRDRequest,
    launcher: GraphLauncher,
    db: DbSession,
):
    """PO o LT lanza la generación del PRD a partir de HUs aprobadas.

    Requiere que la feature esté en HU_APROBADAS.
    Llama al Grafo 4 de forma síncrona para obtener el prd_id, luego
    transiciona la feature a GENERANDO_PRD y devuelve el prd_id al portal.
    Si el Grafo 4 falla, la feature permanece en HU_APROBADAS (idempotente).
    """
    feature = await feature_service.get(db, feature_id)
    _assert_feature_found(feature, feature_id)

    if feature.estado_flujo_feature not in (
        EstadoFlujoFeature.HU_APROBADAS,
        EstadoFlujoFeature.GENERANDO_PRD,
    ):
        raise HTTPException(
            _HTTPS_422,
            _build_estado_invalid_msg(
                feature.estado_flujo_feature,
                {EstadoFlujoFeature.HU_APROBADAS, EstadoFlujoFeature.GENERANDO_PRD},
            ),
        )

    if feature.estado_flujo_feature == EstadoFlujoFeature.GENERANDO_PRD:
        await _transicionar_seguro(feature_service, db, feature_id, EstadoFlujoFeature.HU_APROBADAS)

    hu_ids_str = [str(h) for h in data.hu_ids]
    proyecto_id = str(feature.proyecto_id) if feature.proyecto_id else ""

    try:
        prd_id = await launcher.lanzar_grafo_4(str(feature_id), hu_ids_str, proyecto_id)
    except Exception as exc:
        logger.error("iniciar_generacion_prd.ERROR feature_id=%s error=%s", feature_id, exc)
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            f"Error al lanzar el Grafo 4: {exc}",
        )

    await _transicionar_seguro(feature_service, db, feature_id, EstadoFlujoFeature.GENERANDO_PRD)

    return {"status": "LANZADO", "prd_id": prd_id}
