"""leer_adrs.py — Nodo 2 del Grafo 2: carga ADRs desde el MCP Server."""
from __future__ import annotations

from typing import Any

import structlog

from grafo_2.estado import Grafo2Estado
from grafo_2.herramientas.mcp_adr import leer_adrs as mcp_leer_adrs
from grafo_2.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_2.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def leer_adrs(estado: Grafo2Estado) -> dict[str, Any]:
    """Nodo: carga ADRs GLOBAL + PROYECTO + FEATURE desde el MCP Server.

    Los ADRs se cachean en estado.adrs_contexto y cada worker filtra por su capa.
    El Sub Arquitecto puede ESCRIBIR ADRs FORMALES.
    Otros workers pueden escribir ADRs DECISION_IMPLEMENTACION.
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
