"""mcp_gi.py — Herramienta GI para el Grafo 2.

Grafo 2 tiene permiso de:
  - LEER  GI_BORRADOR  (producido por el Grafo 1)
  - ESCRIBIR GI_FINAL  (producido por el Grafo 2)

MCP tools:
  gi_leer(feature_id, tipo) → dict | None
  gi_escribir(grafo_id, feature_id, tipo, contenido) → dict {id, ...}
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_2.herramientas.mcp_cliente import mcp_client
from grafo_2.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)

_GRAFO_ID = "GRAFO_2"
_TIPO_GI_BORRADOR = "GI_BORRADOR"
_TIPO_GI_FINAL = "GI_FINAL"


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def leer_gi_borrador(feature_id: str) -> dict[str, Any] | None:
    """Lee el GI Borrador desde el MCP Server (producido por el Grafo 1)."""
    log = logger.bind(feature_id=feature_id, mcp_tool="gi_leer")
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.gi_leer_borrador") as span:
        span.set_attribute("mcp.tool", "gi_leer")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "gi_leer", {"feature_id": feature_id, "tipo": _TIPO_GI_BORRADOR}
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            if result:
                log.info("mcp_gi.borrador_leido")
            else:
                log.debug("mcp_gi.borrador_no_encontrado")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_gi.borrador_leer.error", error=str(exc))
            raise


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def upsert_gi_final(feature_id: str, contenido: dict[str, Any]) -> dict[str, Any]:
    """Persiste el GI Final en el MCP Server (upsert idempotente).

    Returns:
        dict del artefacto persistido con campo "id".
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="gi_escribir")
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.gi_escribir_final") as span:
        span.set_attribute("mcp.tool", "gi_escribir")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "gi_escribir",
                {
                    "grafo_id": _GRAFO_ID,
                    "feature_id": feature_id,
                    "tipo": _TIPO_GI_FINAL,
                    "contenido": contenido,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.info(
                "mcp_gi.final_upserted",
                artefacto_id=result.get("id") if isinstance(result, dict) else None,
            )
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_gi.final.error", error=str(exc))
            raise


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def leer_gi_final(feature_id: str) -> dict[str, Any] | None:
    """Lee el GI Final desde el MCP Server."""
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.gi_leer_final") as span:
        span.set_attribute("mcp.tool", "gi_leer")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "gi_leer", {"feature_id": feature_id, "tipo": _TIPO_GI_FINAL}
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            logger.bind(feature_id=feature_id).error("mcp_gi.final_leer.error", error=str(exc))
            raise
