"""persistir_prd.py — Guarda el PRD final en MCP y crea el interrupt HITL para el LT.

Acciones:
  1. Persiste PRD en MCP con estado EN_REVISION_LT
  2. Crea interrupt PRD_REVISION en MCP
  3. Emite evento WS PRD_REVISION_INTERRUPT con payload completo
"""
from __future__ import annotations

import structlog

from grafo_4.estado import Grafo4Estado
from grafo_4.herramientas.mcp_interrupt import crear_interrupt
from grafo_4.herramientas.mcp_prd import prd_actualizar
from grafo_4.transporte.evento_ws import (
    TipoEventoWS,
    build_evento,
    payload_prd_revision,
)
from grafo_4.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def persistir_prd(estado: Grafo4Estado) -> dict:
    prd_id = estado["prd_id"]
    feature_id = estado["feature_id"]
    prd_markdown = estado.get("prd_markdown") or ""
    mapa_conflictos = estado.get("mapa_conflictos", {"detectados": [], "resueltos": []})

    log = logger.bind(prd_id=prd_id, feature_id=feature_id)
    log.info("nodo.persistir_prd.inicio")

    # 1. Persistir en MCP
    try:
        await prd_actualizar(
            prd_id=prd_id,
            contenido_markdown=prd_markdown,
            conflictos=mapa_conflictos,
            estado="EN_REVISION_LT",
        )
        log.info("nodo.persistir_prd.mcp_ok")
    except Exception as exc:
        log.warning("nodo.persistir_prd.mcp_fallo", error=str(exc))

    # 2. Crear interrupt HITL
    interrupt_id = await crear_interrupt(
        prd_id=prd_id,
        feature_id=feature_id,
        tipo="PRD_REVISION",
        payload={
            "prd_id": prd_id,
            "prd_markdown": prd_markdown,
            "mapa_conflictos": mapa_conflictos,
        },
    )
    log.info("nodo.persistir_prd.interrupt_creado", interrupt_id=interrupt_id)

    # 3. Emitir evento WS
    await ws_manager.broadcast(
        prd_id,
        build_evento(
            TipoEventoWS.PRD_REVISION_INTERRUPT,
            prd_id,
            payload_prd_revision(interrupt_id, prd_markdown, mapa_conflictos),
        ),
    )

    return {
        "interrupt_id_prd": interrupt_id,
        "fase_actual": "REVISION_LT",
    }
