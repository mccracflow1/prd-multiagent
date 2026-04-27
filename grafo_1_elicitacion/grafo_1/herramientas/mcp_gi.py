"""mcp_gi.py — Tool GI: persiste y lee el GI Borrador desde el MCP Server.

Grafo 1 tiene permiso de escritura sobre GI_BORRADOR (ver AGENTS.md ACL Matrix).

MCP tools reales (nombres verificados contra el servidor):
  - gi_escribir(grafo_id, feature_id, tipo, contenido) → dict  [ArtefactoMemoriaAgente]
  - gi_leer(feature_id, tipo) → dict | None
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_1.herramientas.mcp_cliente import mcp_client
from grafo_1.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)

_GRAFO_ID = "GRAFO_1"
_TIPO_GI_BORRADOR = "GI_BORRADOR"


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def upsert_gi_borrador(feature_id: str, contenido: dict[str, Any]) -> dict[str, Any]:
    """Persiste el GI Borrador en el MCP Server (upsert idempotente).

    MCP tool: gi_escribir(grafo_id, feature_id, tipo, contenido) → dict con campo "id"

    Returns:
        dict del artefacto persistido (con campo "id").
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="gi_escribir")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.gi_escribir") as span:
        span.set_attribute("mcp.tool", "gi_escribir")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="gi_escribir",
                arguments={
                    "grafo_id": _GRAFO_ID,
                    "feature_id": feature_id,
                    "tipo": _TIPO_GI_BORRADOR,
                    "contenido": contenido,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.info(
                "mcp_gi.borrador_upserted",
                artefacto_id=result.get("id") if isinstance(result, dict) else None,
            )
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_gi.borrador.error", error=str(exc))
            raise


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def leer_gi_borrador(feature_id: str) -> dict[str, Any] | None:
    """Lee el GI Borrador desde el MCP Server.

    MCP tool: gi_leer(feature_id, tipo) → dict | None
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="gi_leer")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.gi_leer") as span:
        span.set_attribute("mcp.tool", "gi_leer")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="gi_leer",
                arguments={"feature_id": feature_id, "tipo": _TIPO_GI_BORRADOR},
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            if result:
                log.info("mcp_gi.borrador_leido")
            else:
                log.debug("mcp_gi.borrador_no_encontrado")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_gi.borrador_leer.error", error=str(exc))
            raise
