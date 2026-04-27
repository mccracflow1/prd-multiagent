"""lanzar.py — Router para lanzar el Grafo 1 desde el API Backend.

Endpoint: POST /features/{feature_id}/lanzar
Llamado por el API Backend cuando la feature pasa a estado ELICITANDO.
Autentica con X-Service-Token.
"""
from __future__ import annotations

import structlog
from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, status
from pydantic import BaseModel

from grafo_1.config import get_settings
from grafo_1.servicios.lanzador import _ejecutar_grafo

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["lanzar"])


class LanzarGrafo1Request(BaseModel):
    feature_id: str
    proyecto_id: str = ""


class LanzarGrafo1Response(BaseModel):
    status: str
    feature_id: str
    mensaje: str


def _verificar_token(x_service_token: str = Header(default="")) -> None:
    """Verifica el X-Service-Token del API Backend."""
    settings = get_settings()
    if settings.service_token and x_service_token != settings.service_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de servicio inválido",
        )


@router.post(
    "/features/{feature_id}/lanzar",
    response_model=LanzarGrafo1Response,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(_verificar_token)],
)
async def lanzar(
    feature_id: str,
    body: LanzarGrafo1Request,
    background_tasks: BackgroundTasks,
) -> LanzarGrafo1Response:
    """Lanza el Grafo 1 como BackgroundTask.

    Retorna 202 inmediatamente. El grafo corre en background y emite eventos WS.
    """
    log = logger.bind(feature_id=feature_id)
    log.info("router.lanzar.RECIBIDO")

    async def _run() -> None:
        await _ejecutar_grafo(feature_id=feature_id, proyecto_id=body.proyecto_id)

    background_tasks.add_task(_run)

    log.info("router.lanzar.ACEPTADO")
    return LanzarGrafo1Response(
        status="ACEPTADO",
        feature_id=feature_id,
        mensaje="Grafo 1 lanzado en background",
    )
