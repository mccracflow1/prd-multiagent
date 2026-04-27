"""mcp_adr.py — Tool ADR: consulta ADRs GLOBAL, PROYECTO y FEATURE desde el MCP Server.

Grafo 1 es estrictamente READ-ONLY para ADRs (ver AGENTS.md ACL Matrix).
Los ADRs se cargan una sola vez al inicio del grafo (nodo leer_adrs)
y se cachean en estado.adrs_contexto. Cada worker filtra por su capa antes de actuar.

Tool name en el MCP Server: "adr_consulta_inicial"
  - Parámetros: proyecto_id (str), feature_id (str | None)
  - Retorna: list[dict] — ADRs con alcance GLOBAL ∪ PROYECTO ∪ FEATURE,
                          estado APROBADO o VIGENTE.
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_1.herramientas.mcp_cliente import mcp_client
from grafo_1.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def leer_adrs(proyecto_id: str, feature_id: str | None = None) -> list[dict[str, Any]]:
    """Lee ADRs de alcance GLOBAL, PROYECTO y FEATURE desde el MCP Server.

    Grafo 1 nunca escribe ADRs — operación estrictamente de lectura.
    Cada worker filtrará por capa relevante antes de actuar.

    MCP tool: adr_consulta_inicial(proyecto_id, feature_id) → list[dict]

    Returns:
        Lista de ADRs. Lista vacía si no hay ADRs o el MCP no responde.
    """
    log = logger.bind(proyecto_id=proyecto_id, feature_id=feature_id, mcp_tool="adr_consulta_inicial")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.adr_consulta_inicial") as span:
        span.set_attribute("mcp.tool", "adr_consulta_inicial")
        t_start = time.monotonic()
        try:
            args: dict[str, Any] = {"proyecto_id": proyecto_id}
            if feature_id:
                args["feature_id"] = feature_id

            result = await mcp_client.call_tool(
                tool_name="adr_consulta_inicial",
                arguments=args,
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))

            if isinstance(result, list):
                adrs: list[dict[str, Any]] = result
            elif isinstance(result, dict):
                adrs = result.get("adrs", [])
            else:
                adrs = []

            log.info("mcp_adr.leidos", count=len(adrs))
            return adrs
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_adr.error", error=str(exc))
            # Fallo graceful — retornar lista vacía para que el grafo continúe
            log.warning("mcp_adr.fallo_graceful_retornando_vacio")
            return []
