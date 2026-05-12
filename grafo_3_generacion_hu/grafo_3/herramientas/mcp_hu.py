"""mcp_hu.py — Herramientas MCP para Historias de Usuario (Grafo 3).

MCP tools:
  hu_limpiar_plan(plan_desarrollo_id) → { plan_desarrollo_id, eliminadas }
  hu_crear_batch(plan_desarrollo_id, historias) → list[HistoriaUsuarioRead]
  hu_leer(plan_desarrollo_id, hu_ids) → list[HistoriaUsuarioRead]
  hu_actualizar(hu_id, titulo, descripcion, estado, comentario_po, criterios) → HistoriaUsuarioRead
  criterio_leer(hu_id) → list[CriterioGherkinRead]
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
async def limpiar_hus_plan(plan_desarrollo_id: str) -> int:
    """Elimina todas las HUs (y criterios) del plan antes de una nueva ronda de generación.

    Retorna la cantidad de HUs eliminadas.
    """
    log = logger.bind(plan_desarrollo_id=plan_desarrollo_id)
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.hu_limpiar_plan") as span:
        span.set_attribute("mcp.tool", "hu_limpiar_plan")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "hu_limpiar_plan", {"plan_desarrollo_id": plan_desarrollo_id}
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            eliminadas: int = result.get("eliminadas", 0) if isinstance(result, dict) else 0
            log.info("mcp_hu.plan_limpiado", eliminadas=eliminadas)
            return eliminadas
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_hu.limpiar_plan.error", error=str(exc))
            raise


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def crear_hus_batch(
    plan_desarrollo_id: str,
    historias: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Crea un batch de HUs en MCP (workers en paralelo).

    Cada historia debe incluir:
      { titulo, descripcion, worker_responsable, componente_desarrollo,
        criterios: [{ escenario, dado, cuando, entonces }] }

    Returns:
        list[HistoriaUsuarioRead]
    """
    log = logger.bind(plan_desarrollo_id=plan_desarrollo_id, n_historias=len(historias))
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.hu_crear_batch") as span:
        span.set_attribute("mcp.tool", "hu_crear_batch")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "hu_crear_batch",
                {
                    "plan_desarrollo_id": plan_desarrollo_id,
                    "historias": historias,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            hus: list[dict[str, Any]] = result if isinstance(result, list) else []
            log.info("mcp_hu.batch_creado", n_hus=len(hus))
            return hus
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_hu.crear_batch.error", error=str(exc))
            raise


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def leer_hus(
    plan_desarrollo_id: str | None = None,
    hu_ids: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Lee HUs por plan o por IDs específicos."""
    log = logger.bind(plan_desarrollo_id=plan_desarrollo_id)
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.hu_leer") as span:
        span.set_attribute("mcp.tool", "hu_leer")
        t = time.monotonic()
        try:
            args: dict[str, Any] = {}
            if plan_desarrollo_id:
                args["plan_desarrollo_id"] = plan_desarrollo_id
            if hu_ids:
                args["hu_ids"] = hu_ids
            result = await mcp_client.call_tool("hu_leer", args)
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            hus: list[dict[str, Any]] = result if isinstance(result, list) else []
            log.info("mcp_hu.leidas", n_hus=len(hus))
            return hus
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_hu.leer.error", error=str(exc))
            return []


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def actualizar_hu(
    hu_id: str,
    titulo: str | None = None,
    descripcion: str | None = None,
    estado: str | None = None,
    comentario_po: str | None = None,
    criterios: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Actualiza una HU en MCP (iteración tras HU_REVISION)."""
    log = logger.bind(hu_id=hu_id)
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.hu_actualizar") as span:
        span.set_attribute("mcp.tool", "hu_actualizar")
        t = time.monotonic()
        try:
            args: dict[str, Any] = {"hu_id": hu_id}
            if titulo is not None:
                args["titulo"] = titulo
            if descripcion is not None:
                args["descripcion"] = descripcion
            if estado is not None:
                args["estado"] = estado
            if comentario_po is not None:
                args["comentario_po"] = comentario_po
            if criterios is not None:
                args["criterios"] = criterios
            result = await mcp_client.call_tool("hu_actualizar", args)
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.info("mcp_hu.actualizada")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_hu.actualizar.error", error=str(exc))
            raise


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def leer_criterios(hu_id: str) -> list[dict[str, Any]]:
    """Lee los criterios Gherkin de una HU."""
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.criterio_leer") as span:
        span.set_attribute("mcp.tool", "criterio_leer")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool("criterio_leer", {"hu_id": hu_id})
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            return result if isinstance(result, list) else []  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            logger.bind(hu_id=hu_id).error("mcp_hu.criterios_leer.error", error=str(exc))
            return []
