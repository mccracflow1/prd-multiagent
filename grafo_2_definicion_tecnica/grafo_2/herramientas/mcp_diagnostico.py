"""mcp_diagnostico.py — Lectura de SE_DIAG y SE_COMP del Grafo 0.

El Grafo 2 lee estos artefactos como contexto funcional de arranque.
Solo lectura — escritura es exclusiva de GRAFO_0.

MCP tools reales (servidor):
  diagnostico_leer(feature_id)  → dict | None   [ArtefactoMemoriaRead]
  comprension_leer(feature_id)  → dict | None   [ArtefactoMemoriaRead]

La respuesta de ambas tools es un wrapper:
  { id, feature_id, grafo_id, tipo_artefacto, contenido, version, creado_en }
El payload funcional está en el campo "contenido".
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_2.herramientas.mcp_cliente import mcp_client
from grafo_2.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def leer_se_diag(feature_id: str) -> dict[str, Any] | None:
    """Lee el SE_DIAG (Fase 0 del Grafo 0) desde el MCP Server.

    MCP tool: diagnostico_leer(feature_id) → ArtefactoMemoriaRead | null
    Retorna el campo "contenido" del artefacto, o None si no existe.
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="diagnostico_leer")
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.diagnostico_leer") as span:
        span.set_attribute("mcp.tool", "diagnostico_leer")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "diagnostico_leer",
                {"feature_id": feature_id},
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            if result is None:
                log.debug("mcp_diagnostico.se_diag_no_encontrado")
                return None
            # El servidor devuelve el wrapper ArtefactoMemoriaRead; el payload está en "contenido"
            contenido: dict[str, Any] = result.get("contenido") if isinstance(result, dict) else result
            log.info("mcp_diagnostico.se_diag_leido")
            return contenido
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.warning("mcp_diagnostico.se_diag.error_ignorado", error=str(exc))
            # Fallo graceful — SE_DIAG es contexto enriquecedor, no bloqueante para Grafo 2
            return None


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def leer_se_comp(feature_id: str) -> dict[str, Any] | None:
    """Lee el SE_COMP (Fase 1 del Grafo 0) desde el MCP Server.

    MCP tool: comprension_leer(feature_id) → ArtefactoMemoriaRead | null
    Retorna el campo "contenido" del artefacto, o None si no existe.
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="comprension_leer")
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.comprension_leer") as span:
        span.set_attribute("mcp.tool", "comprension_leer")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "comprension_leer",
                {"feature_id": feature_id},
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            if result is None:
                log.debug("mcp_diagnostico.se_comp_no_encontrado")
                return None
            contenido = result.get("contenido") if isinstance(result, dict) else result
            log.info("mcp_diagnostico.se_comp_leido")
            return contenido
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.warning("mcp_diagnostico.se_comp.error_ignorado", error=str(exc))
            return None
