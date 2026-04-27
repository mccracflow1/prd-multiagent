"""leer_adrs.py — Lee ADRs GLOBAL, PROYECTO y FEATURE desde el MCP Server.

Nodo 2 del Grafo 1. Se ejecuta una sola vez al inicio.
Grafo 1 es READ-ONLY para ADRs (nunca escribe).
"""
from __future__ import annotations

import structlog

from grafo_1.estado import Grafo1Estado
from grafo_1.herramientas.mcp_adr import leer_adrs as _leer_adrs

logger = structlog.get_logger(__name__)


async def leer_adrs(estado: Grafo1Estado) -> dict:  # type: ignore[type-arg]
    """Nodo 2: carga todos los ADRs relevantes en estado.adrs_contexto."""
    feature_id = estado["feature_id"]
    proyecto_id = estado.get("proyecto_id", "")
    log = logger.bind(feature_id=feature_id, nodo="leer_adrs")
    log.info("leer_adrs.INICIO")

    try:
        adrs = await _leer_adrs(proyecto_id=proyecto_id, feature_id=feature_id)
        log.info("leer_adrs.COMPLETADO", count=len(adrs))
        return {"adrs_contexto": adrs}
    except Exception as exc:
        # Fallo graceful — el grafo puede continuar sin ADRs
        log.warning("leer_adrs.FALLO_GRACEFUL", error=str(exc))
        return {"adrs_contexto": []}
