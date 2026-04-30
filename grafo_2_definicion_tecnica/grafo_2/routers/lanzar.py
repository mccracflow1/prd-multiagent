"""routers/lanzar.py — Endpoint para lanzar el Grafo 2 en background."""
from __future__ import annotations

import structlog
from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from grafo_2.schemas import LanzarGrafo2Request, LanzarGrafo2Response
from grafo_2.servicios.lanzador import lanzar_grafo_2

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["lanzar"])


@router.post(
    "/features/{feature_id}/lanzar",
    response_model=LanzarGrafo2Response,
    status_code=status.HTTP_202_ACCEPTED,
)
async def lanzar_grafo(
    feature_id: str,
    body: LanzarGrafo2Request,
    background_tasks: BackgroundTasks,
) -> LanzarGrafo2Response:
    """Lanza el Grafo 2 para una feature en estado GI_BORRADOR.

    El grafo corre en background — la respuesta es inmediata (202 Accepted).
    El progreso se sigue via WebSocket en /ws/features/{feature_id}.
    """
    log = logger.bind(feature_id=feature_id)
    log.info("router.lanzar.RECIBIDO")

    try:
        background_tasks.add_task(
            lanzar_grafo_2,
            feature_id=feature_id,
            proyecto_id=body.proyecto_id or "",
        )
        log.info("router.lanzar.ACEPTADO")
        return LanzarGrafo2Response(
            status="LANZADO",
            feature_id=feature_id,
            mensaje="Grafo 2 iniciado. Siga el progreso via WebSocket.",
        )
    except Exception as exc:
        log.error("router.lanzar.ERROR", error=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc
