"""Nodo 1: leer_contexto — lee el payload de la feature via MCP Tool Contexto."""
from __future__ import annotations

from typing import Any

import structlog

from grafo_0.estado import Grafo0Estado
from grafo_0.herramientas.mcp_contexto import leer_contexto_feature

logger = structlog.get_logger(__name__)


async def leer_contexto(estado: Grafo0Estado) -> dict[str, Any]:
    """Nodo LangGraph: lee el contexto de la feature y popula el estado.

    Campos populados: titulo_idea, descripcion_idea, proyecto_id, lt_responsable_id.
    """
    feature_id = estado["feature_id"]
    log = logger.bind(feature_id=feature_id, grafo="grafo_0", nodo="leer_contexto", fase="PRE_VALIDACION")

    log.info("leer_contexto.INICIADO")

    contexto = await leer_contexto_feature(feature_id)

    updates = {
        "titulo_idea": contexto.get("titulo_idea", ""),
        "descripcion_idea": contexto.get("descripcion_idea", ""),
        "proyecto_id": contexto.get("proyecto_id", ""),
        "lt_responsable_id": contexto.get("lt_responsable_id", ""),
    }

    log.info("leer_contexto.COMPLETADO", proyecto_id=updates["proyecto_id"])
    return updates
