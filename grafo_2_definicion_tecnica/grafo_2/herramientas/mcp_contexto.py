"""mcp_contexto.py — Herramienta Contexto: acumula el contexto técnico por ronda."""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_2.herramientas.mcp_cliente import mcp_client
from grafo_2.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)

_GRAFO_ID = "GRAFO_2"
_TIPO_CONTEXTO = "CONTEXTO_TECNICO"


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def upsert_contexto_tecnico(
    feature_id: str,
    contexto: dict[str, Any],
) -> dict[str, Any] | None:
    """Persiste el contexto técnico acumulado en el MCP Server.

    Se llama al final de cada ronda (nodo persistir_contexto_tecnico).
    """
    log = logger.bind(feature_id=feature_id)
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.contexto_upsert") as span:
        span.set_attribute("mcp.tool", "contexto_upsert")
        t = time.monotonic()
        try:
            # MCP tool canónico: contexto_upsert(grafo_id, feature_id, contenido)
            result = await mcp_client.call_tool(
                "contexto_upsert",
                {
                    "grafo_id": _GRAFO_ID,
                    "feature_id": feature_id,
                    "contenido": contexto,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.debug("mcp_contexto.upserted")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.warning("mcp_contexto.upsert.error_ignorado", error=str(exc))
            # Fallo graceful — el contexto se sigue acumulando en estado en memoria
            return None


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def leer_contexto_tecnico(feature_id: str) -> dict[str, Any]:
    """Lee el contexto técnico más reciente desde el MCP Server.

    Fuente de verdad durable — no depende del estado LangGraph en memoria.
    """
    log = logger.bind(feature_id=feature_id)
    try:
        result = await mcp_client.call_tool(
            "contexto_leer",
            {
                "grafo_id": _GRAFO_ID,
                "feature_id": feature_id,
            },
        )
        if result and isinstance(result, dict):
            contenido = result.get("contenido") or result
            if isinstance(contenido, dict) and contenido:
                log.info("mcp_contexto.leido", n_keys=len(contenido))
                return contenido
        log.warning("mcp_contexto.leer.vacio")
        return {}
    except Exception as exc:
        log.warning("mcp_contexto.leer.error", error=str(exc))
        return {}
