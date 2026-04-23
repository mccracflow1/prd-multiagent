"""
CRUD + transiciones de estado para /features.
Implementa la máquina de estados descrita en docs/dominio/maquina-estados.mmd.
"""
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from ..dependencies import DbSession
from ...services import feature_service, sesion_service, artefacto_service, nfr_service, componente_service, adr_service, plan_service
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
)

router = APIRouter(prefix="/features", tags=["Features"])


# ── CRUD BASE ────────────────────────────────────────────────────────────────

@router.post("/", response_model=FeatureRead, status_code=status.HTTP_201_CREATED)
async def crear_feature(data: FeatureCreate, db: DbSession):
    return await feature_service.create(db, obj_in=data.model_dump())


@router.get("/", response_model=list[FeatureRead])
async def listar_features(db: DbSession, proyecto_id: uuid.UUID | None = None, skip: int = 0, limit: int = 100):
    if proyecto_id:
        return await feature_service.listar_por_proyecto(db, proyecto_id=proyecto_id, skip=skip, limit=limit)
    return await feature_service.list(db, skip=skip, limit=limit)


@router.get("/{feature_id}", response_model=FeatureRead)
async def obtener_feature(feature_id: uuid.UUID, db: DbSession):
    obj = await feature_service.get(db, feature_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Feature no encontrada")
    return obj


@router.put("/{feature_id}", response_model=FeatureRead)
async def actualizar_feature(feature_id: uuid.UUID, data: FeatureUpdate, db: DbSession):
    obj = await feature_service.update(db, id=feature_id, obj_in=data.model_dump(exclude_unset=True))
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Feature no encontrada")
    return obj


@router.delete("/{feature_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_feature(feature_id: uuid.UUID, db: DbSession):
    ok = await feature_service.delete(db, id=feature_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Feature no encontrada")


# ── TRANSICIONES DE ESTADO ───────────────────────────────────────────────────

@router.patch("/{feature_id}/estado", response_model=FeatureRead)
async def transicionar_estado(
    feature_id: uuid.UUID,
    data: FeatureEstadoUpdate,
    background_tasks: BackgroundTasks,
    db: DbSession,
):
    """
    Transiciones manuales (usuario PO o LT vía portal).
    Incluye disparos de grafos como BackgroundTasks.
    """
    feature = await feature_service.get(db, feature_id)
    if not feature:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Feature no encontrada")

    nuevo_estado = data.estado_flujo_feature
    estado_actual = feature.estado_flujo_feature

    # Validación especial para REQ_TECNICOS_APROBADOS (requiere DSR completo)
    # Se maneja en endpoint dedicado. Bloqueamos aquí.
    if nuevo_estado == EstadoFlujoFeature.REQ_TECNICOS_APROBADOS:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Use PATCH /features/{id}/aprobar-gi para esta transición (requiere DSR checklist).",
        )

    extra: dict = {}
    if data.gi_artefacto_id:
        extra["gi_artefacto_id"] = data.gi_artefacto_id

    try:
        feature = await feature_service.transicionar(
            db, id=feature_id, nuevo_estado=nuevo_estado, extra=extra or None
        )
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e))

    # Efectos secundarios: cerrar sesión de elicitación
    if nuevo_estado == EstadoFlujoFeature.ELICITACION_COMPLETADA:
        await feature_service.cerrar_sesion_activa(db, feature_id=feature_id)

    # Auto-advance ELICITACION_COMPLETADA → GI_BORRADOR si giArtefactoId está presente
    if nuevo_estado == EstadoFlujoFeature.ELICITACION_COMPLETADA and data.gi_artefacto_id:
        try:
            feature = await feature_service.transicionar(
                db, id=feature_id, nuevo_estado=EstadoFlujoFeature.GI_BORRADOR
            )
        except ValueError:
            pass  # ya estaba en GI_BORRADOR

    # TODO: disparar BackgroundTask del grafo correspondiente
    # background_tasks.add_task(lanzar_grafo, feature_id=feature_id, estado=nuevo_estado)

    return feature


@router.patch("/{feature_id}/aprobar-gi", response_model=FeatureRead)
async def aprobar_gi_final(
    feature_id: uuid.UUID,
    data: FeatureAprobacionGI,
    db: DbSession,
):
    """
    GI_FINAL_PENDIENTE → REQ_TECNICOS_APROBADOS.
    Requiere DSR checklist completo (6 ítems).
    """
    if data.estado_flujo_feature != EstadoFlujoFeature.REQ_TECNICOS_APROBADOS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "estadoFlujo debe ser REQ_TECNICOS_APROBADOS")

    checklist = data.dsr_checklist
    campos_dsr = checklist.model_dump()
    fallidos = [k for k, v in campos_dsr.items() if not v]
    if fallidos:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            {"error": "DSR_INCOMPLETO", "items_fallidos": fallidos},
        )

    try:
        feature = await feature_service.transicionar(
            db, id=feature_id, nuevo_estado=EstadoFlujoFeature.REQ_TECNICOS_APROBADOS
        )
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e))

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


@router.get("/{feature_id}/gi")
async def get_gi_final(feature_id: uuid.UUID, db: DbSession):
    gi = await artefacto_service.get_ultimo_por_tipo(db, feature_id=feature_id, tipo=TipoArtefacto.GI_FINAL)
    if not gi:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "GI Final no encontrado")
    return ArtefactoMemoriaRead.model_validate(gi)


@router.get("/{feature_id}/resumen", response_model=FeatureResumen)
async def get_resumen(feature_id: uuid.UUID, db: DbSession):
    feature = await feature_service.get(db, feature_id)
    if not feature:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Feature no encontrada")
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
