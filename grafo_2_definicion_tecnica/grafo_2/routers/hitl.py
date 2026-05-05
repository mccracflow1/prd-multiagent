"""routers/hitl.py — Router HITL del Grafo 2: responder interrupts del LT."""
from __future__ import annotations

from typing import Any

import structlog
from fastapi import APIRouter, BackgroundTasks, status

from grafo_2.herramientas.mcp_gi import leer_gi_final
from grafo_2.herramientas.mcp_interrupt import leer_interrupt_activo
from grafo_2.herramientas.mcp_sesion import leer_sesion_tecnica, leer_tandas_tecnicas, leer_respuesta_tanda
from grafo_2.schemas import RespuestaHITLRequest, RespuestaHITLResponse
from grafo_2.servicios.lanzador import reanudar_grafo_2
from grafo_2.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_2.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["hitl"])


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
    """LT responde a un interrupt HITL del Grafo 2.

    Implementa deduplicación FR-024 verificando estado del interrupt antes de reanudar.
    """
    log = logger.bind(feature_id=feature_id, interrupt_id=str(body.interrupt_id), tipo=body.tipo)
    log.info("router.hitl.responder.RECIBIDO")

    # Deduplicación: verificar interrupt activo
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

    # Enriquecer payload si es RESPUESTA_TANDA
    payload_enriquecido = dict(body.payload) if body.payload else {}
    if body.tipo == "RESPUESTA_TANDA" and interrupt_activo:
        interrupt_payload = interrupt_activo.get("payload", {})
        payload_enriquecido["preguntas_tanda"] = interrupt_payload.get("preguntas", [])
        payload_enriquecido["items_abiertos"] = interrupt_payload.get("items_abiertos", [])
        payload_enriquecido["tanda_id"] = interrupt_payload.get("tanda_id", "")

    respuesta = {
        "tipo": body.tipo,
        "payload": payload_enriquecido,
        "interrupt_id": str(body.interrupt_id),
    }

    background_tasks.add_task(
        reanudar_grafo_2,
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
    "/features/{feature_id}/gi-final",
    response_model=dict,
    status_code=status.HTTP_200_OK,
)
async def obtener_gi_final(feature_id: str) -> Any:
    """Retorna el GI Final actual para una feature, o {} si no existe aún."""
    gi = await leer_gi_final(feature_id)
    return gi or {}


@router.get(
    "/features/{feature_id}/sesion-historial",
    response_model=dict,
    status_code=status.HTTP_200_OK,
)
async def obtener_sesion_historial(feature_id: str) -> Any:
    """Devuelve el historial completo de la sesión técnica: tandas ordenadas + respuestas del LT.

    Usado por el portal para reconstruir el chat al recargar la pantalla S5.
    Estructura de respuesta:
      { sesion: dict|null, tandas: [{tanda, respuesta}] }
    """
    sesion = await leer_sesion_tecnica(feature_id)
    if not sesion:
        return {"sesion": None, "tandas": []}

    sesion_id = str(sesion.get("id", ""))
    tandas_raw = await leer_tandas_tecnicas(sesion_id)

    # Ordenar por numero_ronda
    tandas_raw.sort(key=lambda t: t.get("numero_ronda", 0))

    # Para cada tanda, cargar su respuesta del LT
    tandas = []
    for tanda in tandas_raw:
        tanda_id = str(tanda.get("id", ""))
        respuesta = await leer_respuesta_tanda(tanda_id) if tanda_id else None
        tandas.append({"tanda": tanda, "respuesta": respuesta})

    return {"sesion": sesion, "tandas": tandas}
