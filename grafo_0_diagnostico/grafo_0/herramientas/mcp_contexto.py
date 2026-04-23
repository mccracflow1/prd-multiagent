"""mcp_contexto.py — Tool Contexto: lee contexto de sesión del agente desde el MCP Server.

NOTA IMPORTANTE sobre el uso de esta herramienta en el Grafo 0:
  - Esta función lee el CONTEXTO_SESION (memoria acumulada del agente entre rondas).
  - NO se usa en leer_contexto.py para leer los datos de la Feature (titulo_idea, etc.).
    Esos datos provienen del estado inicial inyectado por el lanzador (POST /lanzar).
  - Esta función queda disponible para nodos que necesiten leer el contexto
    acumulado de una sesión anterior del agente (p.ej. reanudaciones futuras).

MCP tool: contexto_leer(feature_id, grafo_id) → dict | None
  Retorna: ArtefactoMemoriaAgente {id, feature_id, grafo_id, tipo_artefacto,
                                    contenido, version, ...}
           o None si no hay contexto previo para este grafo.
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
async def leer_contexto_sesion(feature_id: str) -> dict[str, Any] | None:
    """Lee el contexto de sesión acumulado del Grafo 0 para una feature.

    Retorna el ArtefactoMemoriaAgente de tipo CONTEXTO_SESION más reciente,
    o None si no existe contexto previo para GRAFO_0 en esta feature.

    MCP tool: contexto_leer(feature_id, grafo_id) → dict | None
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="contexto_leer")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.contexto_leer") as span:
        span.set_attribute("mcp.tool", "contexto_leer")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="contexto_leer",
                arguments={
                    "feature_id": feature_id,
                    "grafo_id": "GRAFO_0",
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            if result:
                log.info("mcp_contexto.sesion_leida", version=result.get("version"))
            else:
                log.debug("mcp_contexto.sin_contexto_previo")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_contexto.error", error=str(exc))
            raise
