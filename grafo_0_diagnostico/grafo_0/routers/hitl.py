"""Router HITL — POST /features/{feature_id}/hitl/responder.

Spec: T030 (endpoint base) + T031 (resume logic) — US2

Implementación completa en T030/T031. Este archivo es el stub
inicial que permite que app.py arranque sin errors.

El endpoint implementado en T030:
- Valida RespuestaHITLRequest (Pydantic v2)
- Llama mcp_interrupt.marcar_procesado() atómicamente
- Retorna ACEPTADO o DUPLICADO_IGNORADO

T031 añade:
- asyncio.create_task(reanudar_grafo_0(...)) sin bloquear la respuesta HTTP
- deduplicación (FR-024, T047)
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

from grafo_0.herramientas.mcp_interrupt import leer_interrupt_activo, marcar_procesado
from grafo_0.schemas import RespuestaHITLRequest, RespuestaHITLResponse

router = APIRouter(prefix="/features", tags=["hitl"])


@router.get(
    "/{feature_id}/hitl/activo",
    summary="Obtener el interrupt HITL activo para una feature",
)
async def get_interrupt_activo(feature_id: str) -> dict[str, Any] | None:
    """Retorna el interrupt HITL en estado ESPERANDO_RESPUESTA para la feature,
    o null si no existe ninguno activo.
    """
    return await leer_interrupt_activo(feature_id)


@router.post(
    "/{feature_id}/hitl/responder",
    response_model=RespuestaHITLResponse,
    summary="Enviar respuesta HITL del PO al interrupt activo",
)
async def responder_hitl(
    feature_id: str,
    body: RespuestaHITLRequest,
) -> RespuestaHITLResponse:
    """Endpoint HITL: recibe la respuesta del PO y reanuda el grafo.

    FR-024: primera-en-llegar-gana — si el interrupt ya fue procesado,
    retorna DUPLICADO_IGNORADO sin error.
    """
    import asyncio

    from grafo_0.servicios.lanzador import reanudar_grafo_0
    from grafo_0.transporte.evento_ws import TipoEventoWS, build_evento
    from grafo_0.transporte.ws_manager import ws_manager

    # Verificar que el interrupt existe y corresponde a esta feature
    interrupt_activo = await leer_interrupt_activo(feature_id)
    if interrupt_activo is None:
        raise HTTPException(status_code=404, detail="No hay interrupt activo para esta feature")

    # Comparar normalizando ambos a str (el dict de MCP tiene "id" como str tras _ser())
    if interrupt_activo.get("id") != str(body.interrupt_id):
        raise HTTPException(
            status_code=409,
            detail=f"interrupt_id no coincide con el activo: {interrupt_activo.get('id')}",
        )

    # T047 — primera-en-llegar-gana (FR-024): marcado atómico
    fue_procesado = await marcar_procesado(body.interrupt_id)

    if not fue_procesado:
        # Otro cliente ya respondió primero
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.RESPUESTA_DUPLICADA_IGNORADA,
                feature_id=feature_id,
                payload={"interrupt_id": body.interrupt_id},
            ),
        )
        return RespuestaHITLResponse(
            status="DUPLICADO_IGNORADO",
            interrupt_id=body.interrupt_id,
            mensaje="Este interrupt ya fue respondido por otro cliente.",
        )

    # Reanudar grafo en background (T031): no bloquea la respuesta HTTP
    respuesta_dict = {
        "tipo": body.tipo.value,
        "payload": body.payload,
    }
    asyncio.create_task(
        reanudar_grafo_0(feature_id, body.interrupt_id, respuesta_dict),
        name=f"reanudar_grafo_0_{feature_id}_{body.interrupt_id}",
    )

    return RespuestaHITLResponse(
        status="ACEPTADO",
        interrupt_id=body.interrupt_id,
        mensaje="Respuesta recibida. El grafo continúa en background.",
    )
