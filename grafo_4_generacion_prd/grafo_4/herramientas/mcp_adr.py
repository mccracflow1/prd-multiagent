"""mcp_adr.py — Herramienta ADR para el Grafo 4 (solo lectura).

El Grafo 4 tiene permiso solo de LECTURA sobre ADRs.

MCP tools:
  adr_consulta_inicial(proyecto_id, feature_id?) → list[dict]
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_4.herramientas.mcp_cliente import mcp_client
from grafo_4.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def leer_adrs(proyecto_id: str, feature_id: str | None = None) -> list[dict[str, Any]]:
    """Lee ADRs GLOBAL + PROYECTO + FEATURE desde el MCP Server.

    MCP tool: adr_consulta_inicial(proyecto_id, feature_id) → list[dict]
    """
    log = logger.bind(proyecto_id=proyecto_id, feature_id=feature_id)
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.adr_consulta_inicial") as span:
        span.set_attribute("mcp.tool", "adr_consulta_inicial")
        t = time.monotonic()
        try:
            args: dict[str, Any] = {"proyecto_id": proyecto_id}
            if feature_id:
                args["feature_id"] = feature_id

            result = await mcp_client.call_tool("adr_consulta_inicial", args)
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))

            if isinstance(result, list):
                adrs: list[dict[str, Any]] = result
            elif isinstance(result, dict):
                adrs = result.get("adrs", [])
            else:
                adrs = []

            log.info("mcp_adr.leidos", count=len(adrs))
            return adrs
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_adr.leer.error", error=str(exc))
            # Fallo graceful: retorna lista vacía para no bloquear el grafo
            return []
