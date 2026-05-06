"""mcp_plan.py — Herramientas MCP para el PlanDesarrollo (Grafo 3).

MCP tools:
  plan_crear(feature_id, componentes_desarrollo, total_hus_estimadas) → PlanDesarrolloRead
  plan_leer(feature_id) → PlanDesarrolloRead | None
  plan_aprobar(plan_id, aprobado_por) → PlanDesarrolloRead
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_3.herramientas.mcp_cliente import mcp_client
from grafo_3.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def crear_plan(
    feature_id: str,
    componentes_desarrollo: dict[str, Any],
    total_hus_estimadas: int,
) -> dict[str, Any]:
    """Crea el PlanDesarrollo en MCP (Sub Planificador).

    Returns:
        PlanDesarrolloRead { id, feature_id, componentes_desarrollo, total_hus_estimadas,
                             estado, aprobado_por, aprobado_en, version }
    """
    log = logger.bind(feature_id=feature_id)
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.plan_crear") as span:
        span.set_attribute("mcp.tool", "plan_crear")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "plan_crear",
                {
                    "feature_id": feature_id,
                    "componentes_desarrollo": componentes_desarrollo,
                    "total_hus_estimadas": total_hus_estimadas,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.info("mcp_plan.creado", plan_id=result.get("id") if isinstance(result, dict) else None)
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_plan.crear.error", error=str(exc))
            raise


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def leer_plan(feature_id: str) -> dict[str, Any] | None:
    """Lee el PlanDesarrollo más reciente de una feature."""
    log = logger.bind(feature_id=feature_id)
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.plan_leer") as span:
        span.set_attribute("mcp.tool", "plan_leer")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool("plan_leer", {"feature_id": feature_id})
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            if result:
                log.info("mcp_plan.leido", plan_id=result.get("id"))
            else:
                log.debug("mcp_plan.no_encontrado")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_plan.leer.error", error=str(exc))
            raise


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def aprobar_plan(plan_id: str, aprobado_por: str | None = None) -> dict[str, Any]:
    """Marca el PlanDesarrollo como APROBADO en MCP.

    Returns:
        PlanDesarrolloRead actualizado.
    """
    log = logger.bind(plan_id=plan_id)
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.plan_aprobar") as span:
        span.set_attribute("mcp.tool", "plan_aprobar")
        t = time.monotonic()
        try:
            args: dict[str, Any] = {"plan_id": plan_id}
            if aprobado_por:
                args["aprobado_por"] = aprobado_por
            result = await mcp_client.call_tool("plan_aprobar", args)
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.info("mcp_plan.aprobado")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_plan.aprobar.error", error=str(exc))
            raise
