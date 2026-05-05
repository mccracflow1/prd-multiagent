"""persistir_plan.py — Nodo 4 del Grafo 3: persiste el PlanDesarrollo en MCP.

Llama a plan_crear en MCP para registrar el plan, luego crea el interrupt
PLAN_REVISION para que el PO lo revise.
"""
from __future__ import annotations

from typing import Any

import structlog

from grafo_3.estado import Grafo3Estado
from grafo_3.herramientas.mcp_interrupt import crear_interrupt
from grafo_3.herramientas.mcp_plan import crear_plan
from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_3.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def persistir_plan(estado: Grafo3Estado) -> dict[str, Any]:
    """Nodo: persiste el PlanDesarrollo en MCP y crea el interrupt PLAN_REVISION."""
    feature_id = estado["feature_id"]
    plan_desarrollo = estado.get("plan_desarrollo") or {}
    total_hus = estado.get("total_hus_estimadas", 0)

    log = logger.bind(feature_id=feature_id, nodo="persistir_plan")
    log.info("persistir_plan.INICIO")

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload={"nodo": "persistir_plan", "mensaje": "Persistiendo plan de HUs..."},
        ),
    )

    # Persistir plan en MCP
    plan_id: str | None = None
    try:
        resultado_plan = await crear_plan(
            feature_id=feature_id,
            componentes_desarrollo=plan_desarrollo,
            total_hus_estimadas=total_hus,
        )
        plan_id = str(resultado_plan.get("id", "")) if isinstance(resultado_plan, dict) else None
        log.info("persistir_plan.PLAN_PERSISTIDO", plan_id=plan_id)
    except Exception as exc:
        log.warning("persistir_plan.PLAN_PERSIST_ERROR", error=str(exc))
        # No bloqueamos — el interrupt PLAN_REVISION se crea igual

    # Crear interrupt PLAN_REVISION para el PO
    interrupt_payload = {
        "plan_id": plan_id or "",
        "plan_desarrollo": plan_desarrollo,
        "total_hus_estimadas": total_hus,
        "tipo": "PLAN_REVISION",
        "mensaje_al_po": (
            f"El Sub Planificador propone un plan con {total_hus} HUs estimadas. "
            "Por favor revise el plan y apruébelo o rechácelo con feedback."
        ),
    }

    interrupt_id = await crear_interrupt(
        feature_id=feature_id,
        tipo="PLAN_REVISION",
        payload=interrupt_payload,
    )

    # Emitir eventos al portal
    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.PLAN_REVISION_INTERRUPT,
            feature_id=feature_id,
            payload={
                "interrupt_id": interrupt_id,
                "plan_id": plan_id or "",
                "tipo": "PLAN_REVISION",
                "plan_desarrollo": plan_desarrollo,
                "total_hus_estimadas": total_hus,
            },
        ),
    )

    log.info("persistir_plan.COMPLETADO", interrupt_id=interrupt_id, plan_id=plan_id)

    return {
        "plan_id": plan_id,
        "interrupt_id_plan": interrupt_id,
    }
