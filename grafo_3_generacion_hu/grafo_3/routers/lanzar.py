"""routers/lanzar.py — Endpoint para lanzar el Grafo 3 en background."""
from __future__ import annotations

import structlog
from fastapi import APIRouter, HTTPException, status

from grafo_3.schemas import LanzarGrafo3Request, LanzarGrafo3Response
from grafo_3.servicios.lanzador import continuar_grafo_3, lanzar_grafo_3

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["lanzar"])


@router.post(
    "/features/{feature_id}/lanzar",
    response_model=LanzarGrafo3Response,
    status_code=status.HTTP_202_ACCEPTED,
)
async def lanzar_grafo(
    feature_id: str,
    body: LanzarGrafo3Request,
) -> LanzarGrafo3Response:
    """Lanza el Grafo 3 para una feature en estado GENERANDO_HU.

    El grafo corre en background — la respuesta es inmediata (202 Accepted).
    El progreso se sigue via WebSocket en /ws/features/{feature_id}.
    """
    log = logger.bind(feature_id=feature_id)
    log.info("router.lanzar.RECIBIDO")

    try:
        lanzar_grafo_3(feature_id=feature_id, proyecto_id=body.proyecto_id or "")
        log.info("router.lanzar.ACEPTADO")
        return LanzarGrafo3Response(
            status="LANZADO",
            feature_id=feature_id,
            mensaje="Grafo 3 iniciado. Siga el progreso via WebSocket.",
        )
    except Exception as exc:
        log.error("router.lanzar.ERROR", error=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post(
    "/features/{feature_id}/continuar",
    status_code=status.HTTP_202_ACCEPTED,
)
async def continuar_grafo(feature_id: str) -> dict:
    """Retoma el Grafo 3 desde el último checkpoint guardado, sin resetear el estado.

    Útil cuando la ejecución fue interrumpida por un error en un nodo y se quiere
    reintentar desde donde se quedó (ej: workers fallaron por bug, ya corregido).
    """
    log = logger.bind(feature_id=feature_id)
    log.info("router.continuar.RECIBIDO")

    try:
        continuar_grafo_3(feature_id=feature_id)
        log.info("router.continuar.ACEPTADO")
        return {
            "status": "CONTINUANDO",
            "feature_id": feature_id,
            "mensaje": "Grafo 3 retomando desde checkpoint. Siga el progreso via WebSocket.",
        }
    except Exception as exc:
        log.error("router.continuar.ERROR", error=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc
