"""Tool Interrupt HITL — todos los grafos (GRAFO_0 a GRAFO_4).

Herramientas:
  interrupt_crear        — crea un InterruptHITL al alcanzar un nodo de pausa
  interrupt_leer_activo  — lee el interrupt activo o pendiente de una feature

NOTA ARQUITECTÓNICA: marcar un interrupt como PROCESADO se hace vía HTTP al API
Backend (canal aplicación), NO vía MCP. Ver cliente_interno.py en cada grafo.
El API Backend aplica la guarda de deduplicación first-wins (FR-024).

Respuesta de ambas herramientas: InterruptHITLRead
  { id, feature_id, grafo_id, thread_id, tipo, estado,
    payload, respuesta, creado_en, respondido_en }
"""
from __future__ import annotations

import uuid

from ...database import get_session
from ...models.domain import EstadoInterruptHITL, TipoInterruptHITL
from ...services import interrupt_service
from ..acl import check_acl_interrupt
from ..instance import mcp
from ..serializer import _ser


@mcp.tool()
async def interrupt_crear(
    grafo_id: str,
    feature_id: str,
    tipo: str,
    thread_id: str,
    payload: dict,
) -> dict:
    """
    Crea un InterruptHITL cuando un grafo alcanza un nodo de pausa HITL.

    Todos los grafos (GRAFO_0 a GRAFO_4) pueden usar esta herramienta.
    El portal recibe la notificación vía SSE y muestra el interrupt al actor.

    tipo:
      DIAGNOSTICO_REVISION  — Grafo 0, Fase 0 (PO revisa diagnóstico)
      COMPRENSION_REVISION  — Grafo 0, Fase 1 (PO aprueba comprensión)
      TANDA_PREGUNTAS       — Grafo 1 (PO responde preguntas de elicitación)
      GI_REVISION           — Grafo 2 (LT revisa GI Final)
      PLAN_REVISION         — Grafo 3 (PO aprueba el plan de HUs)
      HU_REVISION           — Grafo 3 (PO aprueba/itera las HUs generadas)
      PRD_REVISION          — Grafo 4 (LT aprueba/revisa el PRD)

    thread_id: ID del thread LangGraph para reanudar el grafo vía
      POST /features/{fid}/hitl/responder → ainvoke(Command(resume=...)).
      Por convención en este sistema: thread_id == feature_id.

    Respuesta: InterruptHITLRead
      { id, feature_id, grafo_id, thread_id, tipo, estado,
        payload, respuesta, creado_en, respondido_en }
    """
    check_acl_interrupt(grafo_id)
    async with get_session() as db:
        interrupt = await interrupt_service.create(
            db,
            obj_in={
                "feature_id": uuid.UUID(feature_id),
                "grafo_id": grafo_id,
                "tipo": TipoInterruptHITL(tipo),
                "thread_id": thread_id,
                "estado": EstadoInterruptHITL.ESPERANDO_RESPUESTA,
                "payload": payload,
            },
        )
        return _ser(interrupt)


@mcp.tool()
async def interrupt_leer_historial(
    feature_id: str | None = None,
    grafo_id: str | None = None,
    thread_id: str | None = None,
) -> list[dict]:
    """
    Lee el historial COMPLETO de interrupts para una feature o thread.
    A diferencia de interrupt_leer_activo que sólo retorna el activo,
    esta tool retorna TODOS los interrupts (todos los estados) en orden
    cronológico ascendente.

    Permite al portal reconstruir la conversación completa al recargar.

    feature_id: UUID de la feature (Grafos 0-3, donde thread_id == feature_id).
    thread_id:  ID del thread LangGraph (Grafo 4, donde thread_id == prd_id).
      Usar thread_id cuando feature_id y thread_id difieren (p.ej. Grafo 4).
    grafo_id: si se proporciona, filtra sólo los interrupts de ese grafo.
      Valores válidos: "GRAFO_0", "GRAFO_1", "GRAFO_2", "GRAFO_3", "GRAFO_4".

    Respuesta: Lista de InterruptHITLRead ordenados por creado_en ASC.
      [{ id, feature_id, grafo_id, thread_id, tipo, estado,
         payload, respuesta, creado_en, respondido_en }, ...]
    """
    async with get_session() as db:
        if thread_id is not None:
            interrupts = await interrupt_service.get_por_thread(
                db,
                thread_id=thread_id,
                grafo_id=grafo_id,
            )
        else:
            if feature_id is None:
                return []
            interrupts = await interrupt_service.get_por_feature(
                db,
                feature_id=uuid.UUID(feature_id),
                grafo_id=grafo_id,
            )
        return [_ser(i) for i in interrupts]


@mcp.tool()
async def interrupt_leer_activo(
    feature_id: str | None = None,
    grafo_id: str | None = None,
    thread_id: str | None = None,
) -> dict | None:
    """
    Lee el InterruptHITL activo (ESPERANDO_RESPUESTA) para una feature o thread.

    El grafo llama esto para verificar si hay un interrupt activo antes de
    procesar una respuesta del humano.

    feature_id: UUID de la feature (Grafos 0-3, donde thread_id == feature_id).
    thread_id:  ID del thread LangGraph (Grafo 4, donde thread_id == prd_id).
      Usar thread_id cuando feature_id y thread_id difieren (p.ej. Grafo 4).
    grafo_id: si se proporciona, filtra sólo los interrupts de ese grafo.
      Recomendado para evitar colisiones entre grafos en la misma feature.
      Valores válidos: "GRAFO_0", "GRAFO_1", "GRAFO_2", "GRAFO_3", "GRAFO_4".

    Retorna None si no hay interrupt activo o pendiente de procesar.

    Respuesta: InterruptHITLRead
      { id, feature_id, grafo_id, thread_id, tipo, estado,
        payload, respuesta, creado_en, respondido_en }
      null si no existe interrupt activo.
    """
    async with get_session() as db:
        if thread_id is not None:
            interrupt = await interrupt_service.get_activo_por_thread(
                db,
                thread_id=thread_id,
                grafo_id=grafo_id,
            )
        else:
            if feature_id is None:
                return None
            interrupt = await interrupt_service.get_activo(
                db,
                feature_id=uuid.UUID(feature_id),
                grafo_id=grafo_id,
            )
        return _ser(interrupt)
