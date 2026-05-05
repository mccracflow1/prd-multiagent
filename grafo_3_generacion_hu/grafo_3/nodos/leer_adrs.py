"""leer_adrs.py — Nodo 2 del Grafo 3: carga ADRs desde el MCP Server (solo lectura)."""
from __future__ import annotations

from typing import Any

import structlog

from grafo_3.estado import Grafo3Estado
from grafo_3.herramientas.mcp_adr import leer_adrs as mcp_leer_adrs
from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_3.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def leer_adrs(estado: Grafo3Estado) -> dict[str, Any]:
    """Nodo: carga ADRs GLOBAL + PROYECTO + FEATURE desde el MCP Server.

    El Grafo 3 solo lee ADRs — no puede escribirlos.
    Los ADRs se cachean en estado.adrs_contexto para que los workers los usen como referencia.
    """
    feature_id = estado["feature_id"]
    proyecto_id = estado.get("proyecto_id", "")
    log = logger.bind(feature_id=feature_id, nodo="leer_adrs")

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload={"nodo": "leer_adrs", "mensaje": "Cargando ADRs de contexto..."},
        ),
    )

    adrs = await mcp_leer_adrs(proyecto_id=proyecto_id, feature_id=feature_id)
    log.info("leer_adrs.COMPLETADO", count=len(adrs))

    return {"adrs_contexto": adrs}
