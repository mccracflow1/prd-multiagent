"""Nodo: persistir_se_diag — persiste SE_DIAG en MCP y emite DIAGNOSTICO_LISTO.

Spec: T021
1. Upsert SE_DIAG en MCP (idempotente — puede llamarse N veces)
2. Crea InterruptHITL tipo DIAGNOSTICO_REVISION en MCP
3. Popula interrupt_id_diag en el estado
4. Emite DIAGNOSTICO_LISTO (primera vez) o DIAGNOSTICO_ACTUALIZADO (iteraciones)
   via WebSocket
"""
from __future__ import annotations

from typing import Any

import structlog

from grafo_0.estado import Grafo0Estado
from grafo_0.herramientas.mcp_interrupt import crear_interrupt
from grafo_0.herramientas.mcp_sesion import upsert_se_diag
from grafo_0.transporte.evento_ws import (
    TipoEventoWS,
    build_evento,
)
from grafo_0.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def persistir_se_diag(estado: Grafo0Estado) -> dict[str, Any]:
    """Nodo LangGraph: persiste SE_DIAG y crea el interrupt DIAGNOSTICO_REVISION.

    Determina si es la primera vez (DIAGNOSTICO_LISTO) o una actualización
    (DIAGNOSTICO_ACTUALIZADO) basándose en si interrupt_id_diag ya existe.
    """
    feature_id = estado["feature_id"]
    se_diag = estado.get("se_diag") or {}
    es_actualizacion = bool(estado.get("interrupt_id_diag"))

    log = logger.bind(
        feature_id=feature_id,
        grafo="grafo_0",
        nodo="persistir_se_diag",
        fase="FASE_0",
        es_actualizacion=es_actualizacion,
    )
    log.info("persistir_se_diag.INICIADO")

    # 1. Upsert idempotente de SE_DIAG en MCP
    await upsert_se_diag(feature_id, se_diag)

    # 2. Crear interrupt DIAGNOSTICO_REVISION en MCP
    interrupt_id = await crear_interrupt(
        feature_id=feature_id,
        tipo="DIAGNOSTICO_REVISION",
        payload={
            "se_diag": se_diag,
            "es_actualizacion": es_actualizacion,
        },
    )

    # 3. Emitir evento WebSocket (tipo depende de si es primera vez o actualización)
    tipo_evento = (
        TipoEventoWS.DIAGNOSTICO_ACTUALIZADO if es_actualizacion else TipoEventoWS.DIAGNOSTICO_LISTO
    )
    evento = build_evento(
        tipo=tipo_evento,
        feature_id=feature_id,
        payload={"se_diag": se_diag, "interrupt_id": interrupt_id},
    )
    await ws_manager.broadcast(feature_id, evento)

    log.info("persistir_se_diag.COMPLETADO", interrupt_id=interrupt_id)

    return {"interrupt_id_diag": interrupt_id}
