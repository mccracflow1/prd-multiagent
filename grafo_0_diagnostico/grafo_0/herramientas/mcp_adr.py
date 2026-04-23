"""mcp_adr.py — Tool ADR: consulta ADRs GLOBAL y PROYECTO desde el MCP Server.

Grafo 0 es estrictamente READ-ONLY para ADRs (ver AGENTS.md ACL Matrix).
Los ADRs se cargan una sola vez al inicio del grafo (nodo leer_adrs)
y se cachean en estado.adrs_contexto. Ningún nodo posterior los vuelve a consultar.

Tool name en el MCP Server: "adr_consulta_inicial"
  - Parámetros: proyecto_id (str), feature_id (str | None)
  - Retorna: list[dict]  — ADRs con alcance GLOBAL ∪ PROYECTO ∪ FEATURE,
                           estado APROBADO o VIGENTE, ordenados GLOBAL primero.
  - El filtrado por alcance y estado lo realiza el MCP internamente.

Spec: T049 / T051
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_0.herramientas.mcp_cliente import mcp_client
from grafo_0.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def leer_adrs(proyecto_id: str) -> list[dict[str, Any]]:
    """Lee ADRs de alcance GLOBAL y PROYECTO desde el MCP Server.

    Filtra: alcance IN (GLOBAL, PROYECTO, FEATURE), estado IN (APROBADO, VIGENTE).
    Retorna lista ordenada GLOBAL primero, luego PROYECTO.
    Grafo 0 nunca escribe ADRs — operación estrictamente de lectura.

    MCP tool: adr_consulta_inicial(proyecto_id, feature_id=None) → list[dict]
      El MCP aplica internamente los filtros de alcance y estado.

    Args:
        proyecto_id: UUID del proyecto para filtrar ADRs de alcance PROYECTO.

    Returns:
        Lista de ADRs serializada. Lista vacía si no hay ADRs o el MCP no responde.
    """
    log = logger.bind(proyecto_id=proyecto_id, mcp_tool="adr_consulta_inicial")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.adr_consulta_inicial") as span:
        span.set_attribute("mcp.tool", "adr_consulta_inicial")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="adr_consulta_inicial",
                arguments={
                    "proyecto_id": proyecto_id,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            # MCP retorna list[dict] directamente
            if isinstance(result, list):
                adrs: list[dict[str, Any]] = result
            elif isinstance(result, dict):
                # Fallback defensivo: nunca debería ocurrir con adr_consulta_inicial
                adrs = result.get("adrs", [])
            else:
                adrs = []

            log.info("mcp_adr.leidos", count=len(adrs))
            return adrs
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_adr.error", error=str(exc))
            raise
