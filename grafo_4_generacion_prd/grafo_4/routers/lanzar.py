"""routers/lanzar.py — Endpoint para lanzar el Grafo 4 en background."""
from __future__ import annotations

import structlog
from fastapi import APIRouter, HTTPException, status

from grafo_4.schemas import LanzarPRDRequest, LanzarPRDResponse
from grafo_4.servicios.lanzador import continuar_prd, lanzar_prd

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["lanzar"])


@router.post(
    "/prds/generar",
    response_model=LanzarPRDResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def lanzar_grafo(body: LanzarPRDRequest) -> LanzarPRDResponse:
    """Lanza el Grafo 4 para generar un PRD a partir de HUs seleccionadas.

    El grafo corre en background — la respuesta es inmediata (202 Accepted).
    El progreso se sigue via WebSocket en /ws/prds/{prd_id}.
    """
    log = logger.bind(feature_id=body.feature_id, hu_count=len(body.hu_ids))
    log.info("router.lanzar.RECIBIDO")

    try:
        prd_id, _ = lanzar_prd(
            feature_id=body.feature_id,
            hu_ids=body.hu_ids,
            proyecto_id=body.proyecto_id,
        )
        log.info("router.lanzar.ACEPTADO", prd_id=prd_id)
        return LanzarPRDResponse(
            status="LANZADO",
            prd_id=prd_id,
        )
    except Exception as exc:
        log.error("router.lanzar.ERROR", error=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post(
    "/prds/{prd_id}/continuar",
    status_code=status.HTTP_202_ACCEPTED,
)
async def continuar_grafo(prd_id: str) -> dict:
    """Retoma el Grafo 4 desde el último checkpoint guardado, sin resetear el estado.

    Útil cuando la ejecución fue interrumpida por un error en un nodo y se quiere
    reintentar desde donde se quedó (ej: worker falló por timeout, ya resuelto).
    """
    log = logger.bind(prd_id=prd_id)
    log.info("router.continuar.RECIBIDO")

    try:
        continuar_prd(prd_id=prd_id)
        log.info("router.continuar.ACEPTADO")
        return {
            "status": "CONTINUANDO",
            "prd_id": prd_id,
            "mensaje": "Grafo 4 retomando desde checkpoint. Siga el progreso via WebSocket.",
        }
    except Exception as exc:
        log.error("router.continuar.ERROR", error=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc
