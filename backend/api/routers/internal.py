"""
Router interno — sólo accesible con X-Service-Token.
Usado por los grafos LangGraph para señalizar transiciones de estado.
"""
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status

from ..dependencies import DbSession, verify_service_token
from ...services import feature_service, sesion_service
from ...models.domain import EstadoFlujoFeature, EstadoSesion
from ...schemas.domain import FeatureEstadoInternoUpdate, FeatureIdeaUpdate, FeatureRead

# Estados que los grafos pueden señalizar automáticamente
ESTADOS_INTERNOS_PERMITIDOS = {
    EstadoFlujoFeature.ELICITANDO,
    EstadoFlujoFeature.GI_FINAL_PENDIENTE,
}

router = APIRouter(prefix="/internal", tags=["Internal (service token only)"])


@router.post(
    "/features/{feature_id}/estado",
    response_model=FeatureRead,
    dependencies=[Depends(verify_service_token)],
)
async def senal_interna_estado(
    feature_id: uuid.UUID,
    data: FeatureEstadoInternoUpdate,
    background_tasks: BackgroundTasks,
    db: DbSession,
):
    """
    Señal interna de grafos LangGraph para avanzar el estado de una feature.
    Solo ELICITANDO y GI_FINAL_PENDIENTE son permitidos.
    """
    nuevo_estado = data.estado_flujo_feature

    if nuevo_estado not in ESTADOS_INTERNOS_PERMITIDOS:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            f"Estado {nuevo_estado} no permitido por señal interna. "
            f"Permitidos: {[s.value for s in ESTADOS_INTERNOS_PERMITIDOS]}",
        )

    feature = await feature_service.get(db, feature_id)
    if not feature:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Feature no encontrada")

    try:
        feature = await feature_service.transicionar(db, id=feature_id, nuevo_estado=nuevo_estado)
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e))

    # Efectos de ELICITANDO: crear sesión + disparar Grafo 1
    if nuevo_estado == EstadoFlujoFeature.ELICITANDO:
        await sesion_service.create(
            db,
            obj_in={"feature_id": feature_id, "numero_rondas": 0},
        )
        # TODO: background_tasks.add_task(lanzar_grafo_1, feature_id=feature_id)

    # GI_FINAL_PENDIENTE: no dispara grafo, espera HITL del LT
    return feature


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
    if not feature:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Feature no encontrada")

    feature = await feature_service.update(
        db,
        id=feature_id,
        obj_in=data,
    )
    return feature  # type: ignore[return-value]
