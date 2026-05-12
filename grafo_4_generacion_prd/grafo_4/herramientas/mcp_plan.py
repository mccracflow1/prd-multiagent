"""mcp_plan.py — Herramienta Plan de Desarrollo para el Grafo 4 (solo lectura).

El Grafo 4 lee el PlanDesarrollo producido por el Grafo 3 para entender
el desglose en componentes, las HUs estimadas y el alcance técnico del feature.

MCP tools:
  plan_leer(feature_id) → dict | None
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_4.herramientas.mcp_cliente import mcp_client
from grafo_4.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def leer_plan(feature_id: str) -> dict[str, Any] | None:
    """Lee el PlanDesarrollo más reciente del feature (producido por el Grafo 3).

    Estructura:
      { id, feature_id, componentes_desarrollo, total_hus_estimadas,
        estado, aprobado_por, aprobado_en, version }

    componentes_desarrollo:
      { objetivos: [str],
        componentes: [{ nombre: str, descripcion: str, hus_estimadas: int }] }

    Retorna None si no existe plan aún (feature aún no pasó por Grafo 3).
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="plan_leer")
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.plan_leer") as span:
        span.set_attribute("mcp.tool", "plan_leer")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "plan_leer", {"feature_id": feature_id}
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            if result:
                log.info("mcp_plan.leido", componentes=len(
                    (result.get("componentes_desarrollo") or {}).get("componentes", [])
                ))
            else:
                log.debug("mcp_plan.no_encontrado")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_plan.leer.error", error=str(exc))
            raise
