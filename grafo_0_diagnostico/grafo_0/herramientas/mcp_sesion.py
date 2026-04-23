"""mcp_sesion.py — Tool Sesión: upsert de artefactos SE_DIAG y SE_COMP en el MCP Server.

Herramientas MCP reales:
  - diagnostico_escribir(feature_id, contenido) → dict  [ArtefactoMemoriaAgente]
  - comprension_escribir(feature_id, contenido) → dict  [ArtefactoMemoriaAgente]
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
async def upsert_se_diag(feature_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Upsert idempotente del artefacto SE_DIAG en el MCP Server.

    Siempre usa upsert (nunca insert) por idempotencia pre-interrupt (Art. II).

    MCP tool: diagnostico_escribir(feature_id, contenido) → ArtefactoMemoriaAgente dict
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="diagnostico_escribir")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.diagnostico_escribir") as span:
        span.set_attribute("mcp.tool", "diagnostico_escribir")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="diagnostico_escribir",
                arguments={
                    "feature_id": feature_id,
                    "contenido": payload,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.info("mcp_sesion.se_diag.upserted")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_sesion.se_diag.error", error=str(exc))
            raise


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def upsert_se_comp(feature_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Upsert idempotente del artefacto SE_COMP en el MCP Server.

    MCP tool: comprension_escribir(feature_id, contenido) → ArtefactoMemoriaAgente dict
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="comprension_escribir")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.comprension_escribir") as span:
        span.set_attribute("mcp.tool", "comprension_escribir")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="comprension_escribir",
                arguments={
                    "feature_id": feature_id,
                    "contenido": payload,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.info("mcp_sesion.se_comp.upserted")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_sesion.se_comp.error", error=str(exc))
            raise
