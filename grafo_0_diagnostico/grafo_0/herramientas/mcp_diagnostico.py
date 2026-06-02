"""mcp_diagnostico.py — Tools SE_DIAG y SE_COMP: lectura de artefactos previos.

Grafo 0 usa estas tools para detectar si la feature ya fue diagnosticada
o comprendida en un ciclo anterior (re-diagnóstico).

Tools name en el MCP Server:
  "diagnostico_leer"   → SE_DIAG previo de la feature
  "comprension_leer"   → SE_COMP previo de la feature

Ambas son READ-ONLY para el Grafo 0.
Se llaman una sola vez en el nodo leer_contexto_proyecto.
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
async def leer_diagnostico_previo(feature_id: str) -> dict[str, Any] | None:
    """Lee el SE_DIAG más reciente de la feature, si existe.

    Retorna el artefacto SE_DIAG completo o None si la feature nunca fue
    diagnosticada previamente.

    MCP tool: diagnostico_leer(feature_id) → ArtefactoMemoriaRead | null
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="diagnostico_leer")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.diagnostico_leer") as span:
        span.set_attribute("mcp.tool", "diagnostico_leer")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="diagnostico_leer",
                arguments={"feature_id": feature_id},
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            # MCP retorna ArtefactoMemoriaRead.contenido (dict) o null
            if result and isinstance(result, dict):
                contenido = result.get("contenido")
                log.info("mcp_diagnostico.leido", version=result.get("version"))
                return contenido if isinstance(contenido, dict) else result
            log.info("mcp_diagnostico.no_existe")
            return None
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_diagnostico.error", error=str(exc))
            raise


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def leer_comprension_previa(feature_id: str) -> dict[str, Any] | None:
    """Lee el SE_COMP más reciente de la feature, si existe.

    Retorna el artefacto SE_COMP completo o None si la feature nunca fue
    comprendida en un ciclo anterior.

    MCP tool: comprension_leer(feature_id) → ArtefactoMemoriaRead | null
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="comprension_leer")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.comprension_leer") as span:
        span.set_attribute("mcp.tool", "comprension_leer")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="comprension_leer",
                arguments={"feature_id": feature_id},
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            if result and isinstance(result, dict):
                contenido = result.get("contenido")
                log.info("mcp_comprension.leida", version=result.get("version"))
                return contenido if isinstance(contenido, dict) else result
            log.info("mcp_comprension.no_existe")
            return None
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_comprension.error", error=str(exc))
            raise
