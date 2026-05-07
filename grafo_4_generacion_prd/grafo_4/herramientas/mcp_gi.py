"""mcp_gi.py — Herramienta GI para el Grafo 4 (solo lectura).

El Grafo 4 lee tanto GI_BORRADOR (contexto de negocio original, Grafo 1)
como GI_FINAL (arquitectura técnica aprobada, Grafo 2).

MCP tools:
  gi_leer(feature_id, tipo) → dict | None
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_4.herramientas.mcp_cliente import mcp_client
from grafo_4.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)

_TIPO_GI_BORRADOR = "GI_BORRADOR"
_TIPO_GI_FINAL = "GI_FINAL"


async def _leer_gi(feature_id: str, tipo: str) -> dict[str, Any] | None:
    """Lectura genérica de un artefacto GI por tipo."""
    log = logger.bind(feature_id=feature_id, mcp_tool="gi_leer", tipo=tipo)
    tracer = get_tracer()
    span_name = f"mcp.gi_leer_{tipo.lower()}"
    with tracer.start_as_current_span(span_name) as span:
        span.set_attribute("mcp.tool", "gi_leer")
        span.set_attribute("gi.tipo", tipo)
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "gi_leer", {"feature_id": feature_id, "tipo": tipo}
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            if result:
                log.info("mcp_gi.leido")
            else:
                log.debug("mcp_gi.no_encontrado")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_gi.leer.error", error=str(exc))
            raise


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def leer_gi_borrador(feature_id: str) -> dict[str, Any] | None:
    """Lee el GI Borrador (Grafo 1) — contexto de negocio original del feature.

    Contiene: problema a resolver, hipótesis de valor, audiencia objetivo,
    métricas de éxito y alcance de negocio inicial.

    Estructura:
      { id, feature_id, grafo_id, tipo_artefacto: "GI_BORRADOR",
        contenido: { <payload funcional> }, version, creado_en }
    """
    return await _leer_gi(feature_id, _TIPO_GI_BORRADOR)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def leer_gi_final(feature_id: str) -> dict[str, Any] | None:
    """Lee el GI Final (Grafo 2) — arquitectura técnica aprobada del feature.

    Contiene: decisiones técnicas, stack tecnológico, patrones arquitectónicos,
    ADRs generados y alcance técnico validado.

    Estructura:
      { id, feature_id, grafo_id, tipo_artefacto: "GI_FINAL",
        contenido: { <payload funcional> }, version, creado_en }
    """
    return await _leer_gi(feature_id, _TIPO_GI_FINAL)
