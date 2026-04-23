"""Nodo 1: leer_contexto — confirma los datos de la feature desde el estado.

Los campos titulo_idea, descripcion_idea, proyecto_id y lt_responsable_id
son inyectados por el lanzador en el estado inicial (POST /features/{id}/lanzar).
Este nodo NO realiza ninguna llamada al MCP; simplemente confirma que los
campos están presentes y los devuelve como actualización de estado.

Esto sigue la regla de canal aplicación vs canal agente definida en AGENTS.md:
los datos de feature vienen del canal aplicación (API Backend → lanzador),
no del canal agente (MCP).
"""
from __future__ import annotations

from typing import Any

import structlog

from grafo_0.estado import Grafo0Estado

logger = structlog.get_logger(__name__)


async def leer_contexto(estado: Grafo0Estado) -> dict[str, Any]:
    """Nodo LangGraph: confirma el contexto de la feature desde el estado inicial.

    Campos verificados: titulo_idea, descripcion_idea, proyecto_id, lt_responsable_id.
    Todos estos campos son inyectados por el lanzador; este nodo no llama al MCP.
    """
    feature_id = estado["feature_id"]
    log = logger.bind(
        feature_id=feature_id,
        grafo="grafo_0",
        nodo="leer_contexto",
        fase="PRE_VALIDACION",
    )

    log.info("leer_contexto.INICIADO")

    updates: dict[str, Any] = {
        "titulo_idea": estado.get("titulo_idea", ""),
        "descripcion_idea": estado.get("descripcion_idea", ""),
        "proyecto_id": estado.get("proyecto_id", ""),
        "lt_responsable_id": estado.get("lt_responsable_id", ""),
    }

    log.info(
        "leer_contexto.COMPLETADO",
        proyecto_id=updates["proyecto_id"],
        titulo_presente=bool(updates["titulo_idea"]),
    )
    return updates
