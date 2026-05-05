"""persistir_hus.py — Nodo del Grafo 3: consolida el listado de HUs y crea interrupt HU_REVISION.

Se ejecuta cuando el Sub Crítico declara completitud o se alcanza el límite de rondas.
Crea el interrupt HU_REVISION para que el PO revise y apruebe las HUs.
"""
from __future__ import annotations

from typing import Any

import structlog

from grafo_3.estado import Grafo3Estado
from grafo_3.herramientas.mcp_interrupt import crear_interrupt
from grafo_3.herramientas.mcp_hu import leer_hus
from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_3.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def persistir_hus(estado: Grafo3Estado) -> dict[str, Any]:
    """Nodo: consolida las HUs generadas y crea el interrupt HU_REVISION para el PO."""
    feature_id = estado["feature_id"]
    plan_id = estado.get("plan_id") or ""
    ronda = estado.get("ronda_actual", 1)
    hus_generadas = estado.get("hus_generadas", [])

    log = logger.bind(feature_id=feature_id, nodo="persistir_hus")
    log.info("persistir_hus.INICIO", n_hus=len(hus_generadas))

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload={"nodo": "persistir_hus", "mensaje": "Consolidando Historias de Usuario..."},
        ),
    )

    # Refrescar HUs desde MCP si hay plan_id (fuente de verdad durable)
    hus_actualizadas = hus_generadas
    if plan_id:
        try:
            hus_mcp = await leer_hus(plan_desarrollo_id=plan_id)
            if hus_mcp:
                hus_actualizadas = hus_mcp
                log.info("persistir_hus.HUS_REFRESCADAS_MCP", n_hus=len(hus_actualizadas))
        except Exception as exc:
            log.warning("persistir_hus.HUS_REFRESH_ERROR", error=str(exc))

    # Emitir HUS_LISTAS al portal
    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.HUS_LISTAS,
            feature_id=feature_id,
            payload={
                "n_hus": len(hus_actualizadas),
                "rondas_completadas": ronda,
                "plan_id": plan_id,
            },
        ),
    )

    # Crear interrupt HU_REVISION para el PO
    interrupt_payload = {
        "plan_id": plan_id,
        "n_hus": len(hus_actualizadas),
        "rondas_completadas": ronda,
        "tipo": "HU_REVISION",
        "mensaje_al_po": (
            f"Se han generado {len(hus_actualizadas)} Historias de Usuario en {ronda} ronda(s). "
            "Por favor revise y apruebe las HUs o marque las que necesitan iteración."
        ),
    }

    interrupt_id = await crear_interrupt(
        feature_id=feature_id,
        tipo="HU_REVISION",
        payload=interrupt_payload,
    )

    # Emitir HU_REVISION_INTERRUPT
    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.HU_REVISION_INTERRUPT,
            feature_id=feature_id,
            payload={
                "interrupt_id": interrupt_id,
                "tipo": "HU_REVISION",
                "plan_id": plan_id,
                "n_hus": len(hus_actualizadas),
            },
        ),
    )

    log.info("persistir_hus.COMPLETADO", interrupt_id=interrupt_id)

    return {
        "hus_generadas": hus_actualizadas,
        "interrupt_id_hus": interrupt_id,
        "fase_actual": "REVISION_HU",
    }
