"""revisar_plan.py — Interrupt HITL del Grafo 3: pausa esperando revisión del PO sobre el plan.

El PO puede:
  - APROBAR_PLAN  → ejecutar_workers_paralelo (generar HUs)
  - RECHAZAR_PLAN → generar_plan_hu (re-planificar con feedback del PO)
"""
from __future__ import annotations

from typing import Any

import structlog
from langgraph.types import interrupt

from grafo_3.estado import Grafo3Estado
from grafo_3.herramientas.mcp_interrupt import marcar_procesado
from grafo_3.herramientas.mcp_plan import aprobar_plan
from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_3.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def revisar_plan(estado: Grafo3Estado) -> dict[str, Any]:
    """Nodo HITL: pausa el grafo esperando respuesta del PO sobre el plan de HUs."""
    feature_id = estado["feature_id"]
    interrupt_id = estado.get("interrupt_id_plan") or ""
    plan_id = estado.get("plan_id") or ""
    log = logger.bind(feature_id=feature_id, interrupt_id=interrupt_id, nodo="revisar_plan")
    log.info("revisar_plan.ESPERANDO_RESPUESTA_PO")

    # Pausar el grafo — LangGraph serializa el estado en PostgreSQL
    respuesta: dict[str, Any] = interrupt(
        {
            "interrupt_id": interrupt_id,
            "feature_id": feature_id,
            "tipo": "PLAN_REVISION",
        }
    )

    # --- Reanudación ---
    log.info("revisar_plan.REANUDADO", tipo=respuesta.get("tipo"))

    tipo = respuesta.get("tipo", "")
    payload_resp = respuesta.get("payload", {})

    # Marcar interrupt como procesado (deduplicación FR-024)
    if interrupt_id:
        marcado = await marcar_procesado(interrupt_id)
        if not marcado:
            log.warning("revisar_plan.INTERRUPT_YA_PROCESADO", interrupt_id=interrupt_id)
            await ws_manager.broadcast(
                feature_id,
                build_evento(
                    tipo=TipoEventoWS.RESPUESTA_DUPLICADA_IGNORADA,
                    feature_id=feature_id,
                    payload={"interrupt_id": interrupt_id},
                ),
            )

    if tipo == "APROBAR_PLAN":
        # PO aprobó el plan → marcar APROBADO en MCP y lanzar workers
        from grafo_3.config import get_settings
        settings = get_settings()

        if plan_id:
            try:
                await aprobar_plan(plan_id=plan_id, aprobado_por=settings.po_actor_id)
                log.info("revisar_plan.PLAN_APROBADO_EN_MCP", plan_id=plan_id)
            except Exception as exc:
                log.warning("revisar_plan.PLAN_APROBAR_MCP_ERROR", error=str(exc))

        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.PLAN_APROBADO,
                feature_id=feature_id,
                payload={"plan_id": plan_id},
            ),
        )
        return {
            "po_aprobo_plan": True,
            "po_rechazo_plan": False,
            "interrupt_id_plan": None,
            "ajustes_plan_po": None,
        }

    elif tipo == "RECHAZAR_PLAN":
        # PO rechazó el plan → re-planificar con feedback
        feedback = payload_resp.get("feedback", "") or payload_resp.get("ajustes", "")
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.PLAN_RECHAZADO,
                feature_id=feature_id,
                payload={"feedback": feedback},
            ),
        )
        return {
            "po_aprobo_plan": False,
            "po_rechazo_plan": True,
            "interrupt_id_plan": None,
            "ajustes_plan_po": feedback,
        }

    else:
        log.warning("revisar_plan.TIPO_DESCONOCIDO", tipo=tipo)
        return {
            "po_aprobo_plan": True,  # default: aprobar para no bloquear
            "po_rechazo_plan": False,
            "interrupt_id_plan": None,
        }


def routing_revisar_plan(estado: Grafo3Estado) -> str:
    """Arista condicional tras el interrupt PLAN_REVISION.

    - APROBAR_PLAN  → ejecutar_workers_paralelo
    - RECHAZAR_PLAN → generar_plan_hu (re-planificar)
    """
    if estado.get("po_rechazo_plan"):
        return "generar_plan_hu"
    return "ejecutar_workers_paralelo"
