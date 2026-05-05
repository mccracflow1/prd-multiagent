"""mcp_gi.py — Herramienta GI para el Grafo 3 (solo lectura).

El Grafo 3 solo tiene permiso de LECTURA sobre GI_FINAL (producido por Grafo 2).

MCP tools:
  gi_leer(feature_id, tipo) → dict | None
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_3.herramientas.mcp_cliente import mcp_client
from grafo_3.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)

_TIPO_GI_FINAL = "GI_FINAL"
_TIPO_GI_BORRADOR = "GI_BORRADOR"


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def leer_gi_final(feature_id: str) -> dict[str, Any] | None:
    """Lee el GI Final desde el MCP Server (producido por el Grafo 2).

    IMPORTANTE — wrapper MCP vs contenido funcional:
      gi_leer() devuelve { id, feature_id, grafo_id, tipo_artefacto, contenido, version, creado_en }
      El payload funcional del GI está en el campo "contenido".
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="gi_leer")
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.gi_leer_final") as span:
        span.set_attribute("mcp.tool", "gi_leer")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "gi_leer", {"feature_id": feature_id, "tipo": _TIPO_GI_FINAL}
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            if result:
                log.info("mcp_gi.final_leido")
            else:
                log.debug("mcp_gi.final_no_encontrado")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_gi.final_leer.error", error=str(exc))
            raise


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def leer_gi_borrador(feature_id: str) -> dict[str, Any] | None:
    """Lee el GI Borrador desde el MCP Server (producido por el Grafo 1, referencia funcional)."""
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
