"""routers/hitl.py — Router HITL del Grafo 4: responder interrupts del LT."""
from __future__ import annotations

import asyncio
from typing import Any

import structlog
from fastapi import APIRouter, BackgroundTasks, status

from grafo_4.herramientas.mcp_interrupt import leer_historial_interrupts, leer_interrupt_activo, marcar_procesado
from grafo_4.schemas import HITLPRDRequest, HITLPRDResponse
from grafo_4.servicios.lanzador import reanudar_prd
from grafo_4.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_4.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["hitl"])

# Per-prd asyncio lock — previene resumes concurrentes del mismo thread.
_resume_locks: dict[str, asyncio.Lock] = {}


@router.post(
    "/prds/{prd_id}/hitl/responder",
    response_model=HITLPRDResponse,
    status_code=status.HTTP_200_OK,
)
async def responder_hitl(
    prd_id: str,
    body: HITLPRDRequest,
    background_tasks: BackgroundTasks,
) -> HITLPRDResponse:
    """LT responde a un interrupt HITL del Grafo 4.

    Implementa deduplicación FR-024 con lock por prd_id + pre-marcado atómico:
    1. Adquiere lock exclusivo para este prd_id.
    2. Verifica que existe un interrupt ESPERANDO_RESPUESTA.
    3. Lo marca PROCESADO DENTRO del lock antes de soltarlo.
    4. Schedula reanudar_prd como tarea en background.
    """
    log = logger.bind(prd_id=prd_id, interrupt_id=str(body.interrupt_id), tipo=body.tipo)
    log.info("router.hitl.responder.RECIBIDO")

    lock = _resume_locks.setdefault(prd_id, asyncio.Lock())

    async with lock:
        # prd_id se usa como feature_id semántico en la capa MCP de interrupts
        interrupt_activo = await leer_interrupt_activo(prd_id)
        if not interrupt_activo:
            log.warning("router.hitl.responder.SIN_INTERRUPT_ACTIVO")
            await ws_manager.broadcast(
                prd_id,
                build_evento(
                    tipo=TipoEventoWS.RESPUESTA_DUPLICADA_IGNORADA,
                    prd_id=prd_id,
                    payload={
                        "interrupt_id": str(body.interrupt_id),
                        "razon": "Sin interrupt activo",
                    },
                ),
            )
            return HITLPRDResponse(
                status="DUPLICADO_IGNORADO",
                interrupt_id=body.interrupt_id,
                mensaje="No hay interrupt activo para este PRD",
            )

        interrupt_activo_id = str(interrupt_activo.get("id", ""))
        if interrupt_activo_id:
            marcado = await marcar_procesado(interrupt_activo_id)
            if not marcado:
                log.warning(
                    "router.hitl.responder.INTERRUPT_YA_PROCESADO",
                    interrupt_id=interrupt_activo_id,
                )
                return HITLPRDResponse(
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
            reanudar_prd,
            prd_id=prd_id,
            interrupt_id=str(body.interrupt_id),
            respuesta=respuesta,
        )

    log.info("router.hitl.responder.ACEPTADO")
    return HITLPRDResponse(
        status="ACEPTADO",
        interrupt_id=body.interrupt_id,
        mensaje="Respuesta recibida, grafo reanudando...",
    )


@router.get(
    "/prds/{prd_id}/hitl/activo",
    response_model=dict,
    status_code=status.HTTP_200_OK,
)
async def obtener_interrupt_activo(prd_id: str) -> Any:
    """Retorna el interrupt activo (ESPERANDO_RESPUESTA) para un PRD."""
    interrupt = await leer_interrupt_activo(prd_id)
    return interrupt or {}


@router.get(
    "/prds/{prd_id}/sesion-historial",
    response_model=dict,
    status_code=status.HTTP_200_OK,
)
async def obtener_sesion_historial(prd_id: str) -> Any:
    """Devuelve el historial completo de interrupts HITL del Grafo 4.

    Usado por el portal para reconstruir el chat al recargar S9.
    Estructura de respuesta:
      { interrupts: [{id, tipo, estado, payload, respuesta, creado_en, respondido_en}] }
    """
    interrupts = await leer_historial_interrupts(prd_id)
    return {"interrupts": interrupts}
