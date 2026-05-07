"""
Router interno — sólo accesible con X-Service-Token.
Usado por los grafos LangGraph para señalizar transiciones de estado.
"""
import uuid
import logging

import httpx
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status

from pydantic import BaseModel

from ..dependencies import DbSession, verify_service_token
from ...services import feature_service, sesion_service, prd_service
from ...models.domain import EstadoFlujoFeature
from ...schemas.domain import FeatureEstadoInternoUpdate, FeatureIdeaUpdate, FeatureRead
from ...config import settings

logger = logging.getLogger(__name__)

# Estados que los grafos pueden señalizar automáticamente
ESTADOS_INTERNOS_PERMITIDOS = {
    EstadoFlujoFeature.ELICITANDO,
    EstadoFlujoFeature.GI_FINAL_PENDIENTE,
    EstadoFlujoFeature.ELICITACION_COMPLETADA,
    EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS,
    EstadoFlujoFeature.HU_APROBADAS,          # Grafo 3: señalizar fin de generación HU
}

router = APIRouter(prefix="/internal", tags=["Internal (service token only)"])


async def _lanzar_grafo_1(feature_id: str, proyecto_id: str = "") -> None:
    """Llama al endpoint POST /features/{id}/lanzar del Grafo 1.

    Se ejecuta como BackgroundTask — un fallo aquí no bloquea la respuesta al Grafo 0.
    """
    url = f"{settings.GRAFO1_URL}/features/{feature_id}/lanzar"
    payload = {"feature_id": feature_id, "proyecto_id": proyecto_id}
    headers = {"X-Service-Token": settings.SERVICE_TOKEN}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
        logger.info("internal._lanzar_grafo_1.OK feature_id=%s status=%s", feature_id, resp.status_code)
    except Exception as exc:
        logger.error("internal._lanzar_grafo_1.ERROR feature_id=%s error=%s", feature_id, exc)


async def _lanzar_grafo_2(feature_id: str, proyecto_id: str = "", repo_url: str | None = None) -> None:
    """Llama al endpoint POST /features/{id}/lanzar del Grafo 2.

    Se ejecuta como BackgroundTask — disparado cuando el LT inicia la definición técnica
    y el estado transiciona a DEFINIENDO_REQ_TECNICOS.
    """
    url = f"{settings.GRAFO2_URL}/features/{feature_id}/lanzar"
    payload = {"feature_id": feature_id, "proyecto_id": proyecto_id, "repo_url": repo_url}
    headers = {"X-Service-Token": settings.SERVICE_TOKEN}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
        logger.info("internal._lanzar_grafo_2.OK feature_id=%s status=%s", feature_id, resp.status_code)
    except Exception as exc:
        logger.error("internal._lanzar_grafo_2.ERROR feature_id=%s error=%s", feature_id, exc)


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
        proyecto_id_g1 = str(feature.proyecto_id) if feature.proyecto_id else ""
        background_tasks.add_task(_lanzar_grafo_1, str(feature_id), proyecto_id_g1)

    # DEFINIENDO_REQ_TECNICOS: disparar Grafo 2
    if nuevo_estado == EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS:
        proyecto_id = str(feature.proyecto_id) if feature.proyecto_id else ""
        repo_url = feature.repo_url or None
        background_tasks.add_task(_lanzar_grafo_2, str(feature_id), proyecto_id, repo_url)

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


@router.patch(
    "/features/{feature_id}/estado",
    response_model=FeatureRead,
    dependencies=[Depends(verify_service_token)],
)
async def senal_interna_estado_patch(
    feature_id: uuid.UUID,
    data: FeatureEstadoInternoUpdate,
    background_tasks: BackgroundTasks,
    db: DbSession,
):
    """PATCH — usado por Grafo 1 para señalar ELICITACION_COMPLETADA."""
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
        extra: dict | None = None
        if data.gi_artefacto_id:
            extra = {"gi_artefacto_id": data.gi_artefacto_id}
        feature = await feature_service.transicionar(
            db, id=feature_id, nuevo_estado=nuevo_estado, extra=extra
        )
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e))

    return feature


# ─────────────────────────────────────────────────────────────────────────────
# Grafo 4 — notificación PRD aprobado
# ─────────────────────────────────────────────────────────────────────────────

class PrdAprobadoPayload(BaseModel):
    prd_id: str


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
    import uuid as _uuid

    prd = await prd_service.get(db, _uuid.UUID(data.prd_id))
    if not prd:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"PRD {data.prd_id} no encontrado")
    if prd.feature_id != feature_id:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"PRD {data.prd_id} no pertenece a la feature {feature_id}",
        )

    logger.info(
        "internal.prd_aprobado feature_id=%s prd_id=%s",
        feature_id,
        data.prd_id,
    )
    return {"ok": True, "prd_id": data.prd_id, "feature_id": str(feature_id)}
