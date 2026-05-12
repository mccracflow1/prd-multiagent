"""persistir_conflictos.py — Persiste el mapa de conflictos actualizado en MCP (PUT PRD)."""
from __future__ import annotations

import structlog

from grafo_4.estado import Grafo4Estado
from grafo_4.herramientas.mcp_prd import prd_actualizar

logger = structlog.get_logger(__name__)


async def persistir_conflictos(estado: Grafo4Estado) -> dict:
    prd_id = estado["prd_id"]
    mapa_conflictos = estado.get("mapa_conflictos", {"detectados": [], "resueltos": []})

    log = logger.bind(prd_id=prd_id)
    log.info("nodo.persistir_conflictos.inicio")

    try:
        await prd_actualizar(
            prd_id=prd_id,
            conflictos=mapa_conflictos,
            estado="GENERANDO",
        )
        log.info("nodo.persistir_conflictos.ok")
    except Exception as exc:
        log.warning("nodo.persistir_conflictos.fallo", error=str(exc))
        # No bloquea el flujo — continúa igual

    return {}
