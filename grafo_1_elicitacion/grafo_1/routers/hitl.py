"""hitl.py — Router HITL del Grafo 1: responder tandas de preguntas y cierre del GI.

Endpoints:
  POST /features/{feature_id}/hitl/responder — PO responde tanda de preguntas o confirma cierre
  GET  /features/{feature_id}/hitl/activo    — Portal consulta el interrupt activo
"""
from __future__ import annotations

import structlog
from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from pydantic import BaseModel, Field
from uuid import UUID
from typing import Any

from grafo_1.herramientas.mcp_gi import leer_gi_borrador
from grafo_1.herramientas.mcp_interrupt import leer_interrupt_activo
from grafo_1.herramientas.mcp_sesion import leer_sesion_activa, leer_tandas, leer_respuesta
from grafo_1.schemas import RespuestaHITLRequest, RespuestaHITLResponse, TipoRespuestaHITL
from grafo_1.servicios.lanzador import reanudar_grafo_1
from grafo_1.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_1.transporte.ws_manager import ws_manager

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
    """PO responde a un interrupt HITL del Grafo 1.

    Implementa deduplicación FR-024 verificando estado del interrupt antes de reanudar.
    La reanudación del grafo corre en background para no bloquear el response HTTP.
    """
    log = logger.bind(feature_id=feature_id, interrupt_id=str(body.interrupt_id), tipo=body.tipo)
    log.info("router.hitl.responder.RECIBIDO")

    # Deduplicación: verificar que el interrupt existe y está ESPERANDO_RESPUESTA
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

    # Verificar que el interrupt_id coincide
    if str(interrupt_activo.get("id", "")) != str(body.interrupt_id):
        log.warning(
            "router.hitl.responder.INTERRUPT_ID_MISMATCH",
            activo=interrupt_activo.get("id"),
            recibido=str(body.interrupt_id),
        )

    # Construir payload de respuesta para Command(resume=...)
    # Si es RESPUESTA_TANDA, enriquecer con las preguntas originales de la tanda
    # para que persistir_contexto tenga el par pregunta→respuesta completo.
    payload_enriquecido = dict(body.payload) if body.payload else {}
    if body.tipo == "RESPUESTA_TANDA" and interrupt_activo:
        # Enriquecer payload con preguntas e ítems del interrupt activo,
        # para que persistir_contexto tenga el par pregunta→respuesta completo.
        interrupt_payload = interrupt_activo.get("payload", {})
        payload_enriquecido["preguntas_tanda"] = interrupt_payload.get("preguntas", [])
        payload_enriquecido["items_abiertos"] = interrupt_payload.get("items_abiertos", [])
        payload_enriquecido["tanda_id"] = interrupt_payload.get("tanda_id", "")

    respuesta = {
        "tipo": body.tipo,
        "payload": payload_enriquecido,
        "interrupt_id": str(body.interrupt_id),
    }

    # Reanudar el grafo en background
    background_tasks.add_task(
        reanudar_grafo_1,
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
    """Retorna el interrupt activo (ESPERANDO_RESPUESTA) para una feature.

    Retorna null si no hay interrupt activo.
    """
    interrupt = await leer_interrupt_activo(feature_id)
    return interrupt or {}


@router.get(
    "/features/{feature_id}/gi-borrador",
    response_model=dict,
    status_code=status.HTTP_200_OK,
)
async def obtener_gi_borrador(feature_id: str) -> Any:
    """Retorna el GI Borrador actual para una feature, o {} si no existe aún."""
    gi = await leer_gi_borrador(feature_id)
    return gi or {}


@router.get(
    "/features/{feature_id}/sesion-historial",
    response_model=dict,
    status_code=status.HTTP_200_OK,
)
async def obtener_sesion_historial(feature_id: str) -> Any:
    """Devuelve el historial completo de la sesión: tandas ordenadas + respuestas.

    Usado por el portal para reconstruir el chat al recargar S3.
    Estructura de respuesta:
      { sesion: dict|null, tandas: [{tanda, respuesta}] }
    """
    sesion = await leer_sesion_activa(feature_id)
    if not sesion:
        return {"sesion": None, "tandas": []}

    sesion_id = str(sesion.get("id", ""))
    tandas_raw = await leer_tandas(sesion_id)

    # Ordenar por numero_ronda
    tandas_raw.sort(key=lambda t: t.get("numero_ronda", 0))

    # Para cada tanda, cargar su respuesta
    tandas = []
    for tanda in tandas_raw:
        tanda_id = str(tanda.get("id", ""))
        respuesta = await leer_respuesta(tanda_id) if tanda_id else None
        tandas.append({"tanda": tanda, "respuesta": respuesta})

    return {"sesion": sesion, "tandas": tandas}
