"""
Router interno — sólo accesible con X-Service-Token.
Usado por los grafos LangGraph para señalizar transiciones de estado.
"""
from __future__ import annotations

import logging
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status

from ..dependencies import DbSession, verify_service_token
from ...services import feature_service, sesion_service, prd_service
from ...services.graph_launcher import GraphLauncher, ESTADOS_INTERNOS_PERMITIDOS
from ...models.domain import EstadoFlujoFeature
from ...schemas.domain import (
    FeatureEstadoInternoUpdate,
    FeatureIdeaUpdate,
    FeatureRead,
    PrdAprobadoPayload,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/internal", tags=["Internal (service token only)"])

_HTTPS_403 = status.HTTP_403_FORBIDDEN
_HTTPS_404 = status.HTTP_404_NOT_FOUND
_HTTPS_422 = status.HTTP_422_UNPROCESSABLE_ENTITY


def _validar_estado_interno(estado) -> None:
    if estado not in ESTADOS_INTERNOS_PERMITIDOS:
        raise HTTPException(
            _HTTPS_403,
            f"Estado {estado} no permitido por señal interna. "
            f"Permitidos: {[s.value for s in ESTADOS_INTERNOS_PERMITIDOS]}",
        )


def _assert_feature_found(feature, feature_id):
    if not feature:
        raise HTTPException(_HTTPS_404, "Feature no encontrada")


async def _transicionar_seguro(service, db, feature_id, nuevo_estado, extra=None):
    try:
        return await service.transicionar(db, id=feature_id, nuevo_estado=nuevo_estado, extra=extra or None)
    except ValueError as e:
        raise HTTPException(_HTTPS_422, str(e))


async def _senalar_estado_interno(
    feature_id: uuid.UUID,
    data: FeatureEstadoInternoUpdate,
    background_tasks: BackgroundTasks,
    launcher: GraphLauncher,
    db: DbSession,
) -> FeatureRead:
    """Lógica compartida para POST y PATCH /internal/features/{fid}/estado."""
    nuevo_estado = data.estado_flujo_feature
    _validar_estado_interno(nuevo_estado)

    feature = await feature_service.get(db, feature_id)
    _assert_feature_found(feature, feature_id)

    extra = {"gi_artefacto_id": data.gi_artefacto_id} if data.gi_artefacto_id else None
    feature = await _transicionar_seguro(feature_service, db, feature_id, nuevo_estado, extra)

    if nuevo_estado == EstadoFlujoFeature.ELICITANDO:
        await sesion_service.create(db, obj_in={"feature_id": feature_id, "numero_rondas": 0, "grafo_id": "GRAFO_1"})
        background_tasks.add_task(
            launcher.lanzar_grafo_1,
            str(feature_id),
            str(feature.proyecto_id) if feature.proyecto_id else "",
        )

    if nuevo_estado == EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS:
        background_tasks.add_task(
            launcher.lanzar_grafo_2,
            str(feature_id),
            str(feature.proyecto_id) if feature.proyecto_id else "",
            feature.repo_url,
        )

    return feature


@router.post(
    "/features/{feature_id}/estado",
    response_model=FeatureRead,
    dependencies=[Depends(verify_service_token)],
)
async def senal_interna_estado(
    feature_id: uuid.UUID,
    data: FeatureEstadoInternoUpdate,
    background_tasks: BackgroundTasks,
    launcher: GraphLauncher,
    db: DbSession,
):
    """
    Señal interna de grafos LangGraph para avanzar el estado de una feature.
    Solo ELICITANDO y GI_FINAL_PENDIENTE son permitidos.
    """
    return await _senalar_estado_interno(feature_id, data, background_tasks, launcher, db)


@router.patch(
    "/features/{feature_id}/idea",
    response_model=FeatureRead,
    dependencies=[Depends(verify_service_token)],
    summary="Enriquecer idea de feature (Grafo 0 — FR-020)",
)
async def actualizar_idea_interna(
    feature_id: uuid.UUID,
    data: FeatureIdeaUpdate,
    db: DbSession,
) -> FeatureRead:
    """Permite que el Grafo 0 actualice título e idea descriptiva tras la fase
    de Diagnóstico, antes de señalizar ELICITANDO.

    Solo accesible con X-Service-Token válido.
    """
    feature = await feature_service.get(db, feature_id)
    _assert_feature_found(feature, feature_id)

    return await feature_service.update(db, id=feature_id, obj_in=data)


@router.patch(
    "/features/{feature_id}/estado",
    response_model=FeatureRead,
    dependencies=[Depends(verify_service_token)],
)
async def senal_interna_estado_patch(
    feature_id: uuid.UUID,
    data: FeatureEstadoInternoUpdate,
    background_tasks: BackgroundTasks,
    launcher: GraphLauncher,
    db: DbSession,
):
    """PATCH — usado por Grafo 1 para señalar ELICITACION_COMPLETADA."""
    return await _senalar_estado_interno(feature_id, data, background_tasks, launcher, db)


# ─────────────────────────────────────────────────────────────────────────────
# Grafo 4 — notificación PRD aprobado
# ─────────────────────────────────────────────────────────────────────────────

@router.patch(
    "/features/{feature_id}/prd-aprobado",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(verify_service_token)],
    summary="Grafo 4 notifica que el PRD fue aprobado por el LT",
)
async def prd_aprobado(
    feature_id: uuid.UUID,
    data: PrdAprobadoPayload,
    db: DbSession,
):
    """
    Grafo 4 llama este endpoint después de que el LT aprueba el PRD (FR-040).

    Acciones:
      - Verifica que el PRD existe y pertenece al feature.
      - Registra el evento (log). No cambia el estado de la feature —
        la transición a LISTA_PARA_DESARROLLO es manual desde el portal.
    """
    prd = await prd_service.get(db, uuid.UUID(data.prd_id))
    if not prd:
        raise HTTPException(_HTTPS_404, f"PRD {data.prd_id} no encontrado")
    if prd.feature_id != feature_id:
        raise HTTPException(
            _HTTPS_422,
            f"PRD {data.prd_id} no pertenece a la feature {feature_id}",
        )

    logger.info("internal.prd_aprobado feature_id=%s prd_id=%s", feature_id, data.prd_id)
    return {"ok": True, "prd_id": data.prd_id, "feature_id": str(feature_id)}
