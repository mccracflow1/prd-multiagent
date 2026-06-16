"""routers/hitl.py — Router HITL del Grafo 3: responder interrupts del PO."""
from __future__ import annotations

import asyncio
from typing import Any

import structlog
from fastapi import APIRouter, BackgroundTasks, status

from grafo_3.herramientas.mcp_hu import leer_hus
from grafo_3.herramientas.mcp_interrupt import leer_historial_interrupts, leer_interrupt_activo, marcar_procesado
from grafo_3.schemas import RespuestaHITLRequest, RespuestaHITLResponse
from grafo_3.servicios.lanzador import reanudar_grafo_3
from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_3.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["hitl"])

# Per-feature asyncio lock — previene resumes concurrentes del mismo thread.
_resume_locks: dict[str, asyncio.Lock] = {}


@router.post(
    "/features/{feature_id}/hitl/responder",
    response_model=RespuestaHITLResponse,
    status_code=status.HTTP_200_OK,
)
async def responder_hitl(
    feature_id: str,
    body: RespuestaHITLRequest,
    background_tasks: BackgroundTasks,
) -> RespuestaHITLResponse:
    """PO responde a un interrupt HITL del Grafo 3.

    Implementa deduplicación FR-024 con lock por feature_id + pre-marcado atómico:
    1. Adquiere lock exclusivo para este feature_id.
    2. Verifica que existe un interrupt ESPERANDO_RESPUESTA.
    3. Lo marca PROCESADO DENTRO del lock antes de soltarlo.
    4. Schedula reanudar_grafo_3 como tarea en background.
    """
    log = logger.bind(feature_id=feature_id, interrupt_id=str(body.interrupt_id), tipo=body.tipo)
    log.info("router.hitl.responder.RECIBIDO")

    lock = _resume_locks.setdefault(feature_id, asyncio.Lock())

    async with lock:
        interrupt_activo = await leer_interrupt_activo(feature_id)
        if not interrupt_activo:
            log.warning("router.hitl.responder.SIN_INTERRUPT_ACTIVO")
            await ws_manager.broadcast(
                feature_id,
                build_evento(
                    tipo=TipoEventoWS.RESPUESTA_DUPLICADA_IGNORADA,
                    feature_id=feature_id,
                    payload={"interrupt_id": str(body.interrupt_id), "razon": "Sin interrupt activo"},
                ),
            )
            return RespuestaHITLResponse(
                status="DUPLICADO_IGNORADO",
                interrupt_id=body.interrupt_id,
                mensaje="No hay interrupt activo para esta feature",
            )

        interrupt_activo_id = str(interrupt_activo.get("id", ""))
        if interrupt_activo_id:
            marcado = await marcar_procesado(interrupt_activo_id)
            if not marcado:
                log.warning("router.hitl.responder.INTERRUPT_YA_PROCESADO", interrupt_id=interrupt_activo_id)
                return RespuestaHITLResponse(
                    status="DUPLICADO_IGNORADO",
                    interrupt_id=body.interrupt_id,
                    mensaje="El interrupt ya fue procesado por una respuesta concurrente",
                )

        payload_enriquecido = dict(body.payload) if body.payload else {}

        respuesta = {
            "tipo": body.tipo,
            "payload": payload_enriquecido,
            "interrupt_id": str(body.interrupt_id),
        }

        background_tasks.add_task(
            reanudar_grafo_3,
            feature_id=feature_id,
            interrupt_id=str(body.interrupt_id),
            respuesta=respuesta,
        )

    log.info("router.hitl.responder.ACEPTADO")
    return RespuestaHITLResponse(
        status="ACEPTADO",
        interrupt_id=body.interrupt_id,
        mensaje="Respuesta recibida, grafo reanudando...",
    )


@router.get(
    "/features/{feature_id}/hitl/activo",
    response_model=dict,
    status_code=status.HTTP_200_OK,
)
async def obtener_interrupt_activo(feature_id: str) -> Any:
    """Retorna el interrupt activo (ESPERANDO_RESPUESTA) para una feature."""
    interrupt = await leer_interrupt_activo(feature_id)
    return interrupt or {}


@router.get(
    "/features/{feature_id}/hus",
    response_model=list,
    status_code=status.HTTP_200_OK,
)
async def obtener_hus(feature_id: str, plan_id: str | None = None) -> Any:
    """Retorna las HUs generadas para una feature (por plan_id)."""
    if not plan_id:
        return []
    hus = await leer_hus(plan_desarrollo_id=plan_id)
    return hus or []


@router.get(
    "/features/{feature_id}/sesion-historial",
    response_model=dict,
    status_code=status.HTTP_200_OK,
)
async def obtener_sesion_historial(feature_id: str) -> Any:
    """Devuelve el historial completo de interrupts HITL del Grafo 3.

    Usado por el portal para reconstruir el chat al recargar S7.
    Estructura de respuesta:
      { interrupts: [{id, tipo, estado, payload, respuesta, creado_en, respondido_en}] }
    """
    interrupts = await leer_historial_interrupts(feature_id)
    return {"interrupts": interrupts}
