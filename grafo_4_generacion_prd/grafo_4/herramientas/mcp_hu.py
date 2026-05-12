"""mcp_hu.py — Herramientas MCP para Historias de Usuario (Grafo 4, solo lectura + marcar).

El Grafo 4 tiene permiso de LECTURA sobre HUs (producidas por Grafo 3)
y puede marcarlas como CON_PRD al finalizar.

MCP tools:
  hu_leer(hu_ids, plan_desarrollo_id?) → list[HistoriaUsuarioRead]
  hu_actualizar(hu_id, estado) → HistoriaUsuarioRead   ← para marcar CON_PRD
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
async def leer_hus_por_ids(hu_ids: list[str]) -> list[dict[str, Any]]:
    """Lee HUs por lista de IDs."""
    log = logger.bind(n_ids=len(hu_ids))
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.hu_leer_por_ids") as span:
        span.set_attribute("mcp.tool", "hu_leer")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool("hu_leer", {"hu_ids": hu_ids})
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            hus: list[dict[str, Any]] = result if isinstance(result, list) else []
            log.info("mcp_hu.leidas_por_ids", n_hus=len(hus))
            return hus
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_hu.leer_por_ids.error", error=str(exc))
            return []


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def leer_hus_por_feature(plan_desarrollo_id: str) -> list[dict[str, Any]]:
    """Lee todas las HUs de un feature (plan_desarrollo_id)."""
    log = logger.bind(plan_desarrollo_id=plan_desarrollo_id)
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.hu_leer_por_feature") as span:
        span.set_attribute("mcp.tool", "hu_leer")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "hu_leer", {"plan_desarrollo_id": plan_desarrollo_id}
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            hus: list[dict[str, Any]] = result if isinstance(result, list) else []
            log.info("mcp_hu.leidas_por_feature", n_hus=len(hus))
            return hus
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_hu.leer_por_feature.error", error=str(exc))
            return []


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def marcar_hus_con_prd(hu_ids: list[str]) -> None:
    """Marca un conjunto de HUs con estado CON_PRD al finalizar el Grafo 4."""
    log = logger.bind(n_hu_ids=len(hu_ids))
    tracer = get_tracer()
    for hu_id in hu_ids:
        with tracer.start_as_current_span("mcp.hu_actualizar_con_prd") as span:
            span.set_attribute("mcp.tool", "hu_actualizar")
            t = time.monotonic()
            try:
                await mcp_client.call_tool(
                    "hu_actualizar", {"hu_id": hu_id, "estado": "CON_PRD"}
                )
                span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            except Exception as exc:
                span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
                log.error("mcp_hu.marcar_con_prd.error", hu_id=hu_id, error=str(exc))
    log.info("mcp_hu.marcadas_con_prd")
