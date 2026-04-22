"""Nodo: persistir_se_comp — persiste SE_COMP en MCP y emite COMPRENSION_LISTA.

Spec: T037
1. Upsert SE_COMP en MCP (idempotente — puede llamarse N veces)
2. Crea InterruptHITL tipo COMPRENSION_REVISION en MCP
3. Popula interrupt_id_comp en el estado
4. Emite COMPRENSION_LISTA (primera vez) o COMPRENSION_ACTUALIZADA (iteraciones)
   via WebSocket
"""
from __future__ import annotations

from typing import Any

import structlog

from grafo_0.estado import Grafo0Estado
from grafo_0.herramientas.mcp_interrupt import crear_interrupt
from grafo_0.herramientas.mcp_sesion import upsert_se_comp
from grafo_0.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_0.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def persistir_se_comp(estado: Grafo0Estado) -> dict[str, Any]:
    """Nodo LangGraph: persiste SE_COMP y crea el interrupt COMPRENSION_REVISION.

    Determina si es la primera vez (COMPRENSION_LISTA) o una actualización
    (COMPRENSION_ACTUALIZADA) basándose en si interrupt_id_comp ya existe.
    """
    feature_id = estado["feature_id"]
    se_comp = estado.get("se_comp") or {}
    es_actualizacion = bool(estado.get("interrupt_id_comp"))

    log = logger.bind(
        feature_id=feature_id,
        grafo="grafo_0",
        nodo="persistir_se_comp",
        fase="FASE_1",
        es_actualizacion=es_actualizacion,
    )
    log.info("persistir_se_comp.INICIADO")

    # 1. Upsert idempotente de SE_COMP en MCP
    await upsert_se_comp(feature_id, se_comp)

    # 2. Crear interrupt COMPRENSION_REVISION en MCP
    interrupt_id = await crear_interrupt(
        feature_id=feature_id,
        tipo="COMPRENSION_REVISION",
        payload={
            "se_comp": se_comp,
            "es_actualizacion": es_actualizacion,
        },
    )

    # 3. Emitir evento WebSocket (tipo depende de si es primera vez o actualización)
    tipo_evento = (
        TipoEventoWS.COMPRENSION_ACTUALIZADA
        if es_actualizacion
        else TipoEventoWS.COMPRENSION_LISTA
    )
    evento = build_evento(
        tipo=tipo_evento,
        feature_id=feature_id,
        payload={"se_comp": se_comp, "interrupt_id": interrupt_id},
    )
    await ws_manager.broadcast(feature_id, evento)

    log.info("persistir_se_comp.COMPLETADO", interrupt_id=interrupt_id)

    return {"interrupt_id_comp": interrupt_id}
