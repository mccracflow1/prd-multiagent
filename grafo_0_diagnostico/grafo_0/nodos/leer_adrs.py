"""Nodo: leer_adrs — carga ADRs GLOBAL+PROYECTO una sola vez al inicio del grafo.

Spec: T050
- Llama mcp_adr.leer_adrs(proyecto_id) una única vez
- Popula adrs_contexto en estado
- NO re-consulta en nodos posteriores (ver AGENTS.md Art. IV — Economía de Contexto)
- Fallo graceful: si MCP no responde, adrs_contexto = [] (grafo continúa sin ADRs)
"""
from __future__ import annotations

from typing import Any

import structlog

from grafo_0.estado import Grafo0Estado
from grafo_0.herramientas.mcp_adr import leer_adrs as _leer_adrs

logger = structlog.get_logger(__name__)


async def leer_adrs(estado: Grafo0Estado) -> dict[str, Any]:
    """Nodo LangGraph: carga ADRs GLOBAL+PROYECTO en estado.

    Campos populados: adrs_contexto (list[dict]).
    Fallo graceful: retorna [] si MCP no responde.
    """
    feature_id = estado["feature_id"]
    proyecto_id = estado.get("proyecto_id", "")
    log = logger.bind(
        feature_id=feature_id,
        grafo="grafo_0",
        nodo="leer_adrs",
        fase="PRE_VALIDACION",
    )

    log.info("leer_adrs.INICIADO", proyecto_id=proyecto_id)

    try:
        adrs = await _leer_adrs(proyecto_id)
    except Exception as exc:
        # Graceful degradation: ADR loading failure must not block the graph
        log.warning("leer_adrs.FALLIDO_IGNORADO", error=str(exc))
        adrs = []

    log.info("leer_adrs.COMPLETADO", count=len(adrs))
    return {"adrs_contexto": adrs}
