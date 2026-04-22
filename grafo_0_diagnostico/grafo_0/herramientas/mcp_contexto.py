"""mcp_contexto.py — Tool Contexto: lee el payload de la feature desde el MCP Server."""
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
async def leer_contexto_feature(feature_id: str) -> dict[str, Any]:
    """Lee el contexto completo de la feature via Tool Contexto del MCP Server.

    Retorna: titulo_idea, descripcion_idea, proyecto_id, lt_responsable_id.
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="contexto")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.contexto_leer_feature") as span:
        span.set_attribute("mcp.tool", "contexto_leer_feature")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="contexto_leer_feature",
                arguments={"feature_id": feature_id},
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.info("mcp_contexto.leido")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_contexto.error", error=str(exc))
            raise
