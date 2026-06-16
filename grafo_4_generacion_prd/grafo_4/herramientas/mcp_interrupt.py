"""mcp_interrupt.py — Ciclo de vida de interrupts del Grafo 4.

El Grafo 4 tiene un único tipo de interrupt:
  - PRD_REVISION : el LT revisa y aprueba/itera el PRD generado

El interrupt se crea con:
  - feature_id = estado["feature_id"]  (FK real a features.id)
  - thread_id  = estado["prd_id"]      (para reanudar el run LangGraph correcto)

La búsqueda del interrupt activo usa thread_id (no feature_id) ya que un mismo
feature puede tener múltiples PRDs activos en parallel.

MCP tools:
  interrupt_crear(grafo_id, feature_id, tipo, thread_id, payload) → {id}
  interrupt_leer_activo(thread_id, grafo_id) → dict | None

marcar_procesado → via HTTP al API Backend (cliente_interno.py).
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_4.herramientas.mcp_cliente import mcp_client
from grafo_4.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)

_GRAFO_ID = "GRAFO_4"


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def crear_interrupt(
    prd_id: str,
    feature_id: str,
    tipo: str,
    payload: dict[str, Any],
) -> str:
    """Crea un InterruptHITL en el MCP Server.

    tipo: "PRD_REVISION"

    feature_id: UUID real de la feature (cumple FK en interrupts_hitl).
    prd_id: UUID del PRD, usado como thread_id para reanudar el grafo correcto.

    Returns:
        interrupt_id (UUID str).
    """
    log = logger.bind(prd_id=prd_id, feature_id=feature_id, tipo=tipo)
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.interrupt_crear") as span:
        span.set_attribute("mcp.tool", "interrupt_crear")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "interrupt_crear",
                {
                    "grafo_id": _GRAFO_ID,
                    "feature_id": feature_id,   # FK real a features.id
                    "tipo": tipo,
                    "thread_id": prd_id,         # prd_id para reanudar el run correcto
                    "payload": payload,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            interrupt_id: str = result["id"]
            log.info("mcp_interrupt.creado", interrupt_id=interrupt_id)
            return interrupt_id
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_interrupt.crear.error", error=str(exc))
            raise


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def leer_interrupt_activo(prd_id: str) -> dict[str, Any] | None:
    """Lee el interrupt activo (ESPERANDO_RESPUESTA) del GRAFO_4 para el PRD.

    Busca por thread_id = prd_id (ya que para Grafo 4, thread_id != feature_id).
    """
    log = logger.bind(prd_id=prd_id)
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.interrupt_leer_activo") as span:
        span.set_attribute("mcp.tool", "interrupt_leer_activo")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "interrupt_leer_activo",
                {"thread_id": prd_id, "grafo_id": _GRAFO_ID},
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            if result:
                log.info("mcp_interrupt.activo_encontrado", interrupt_id=result.get("id"))
            else:
                log.debug("mcp_interrupt.sin_activo")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_interrupt.leer_activo.error", error=str(exc))
            raise


async def marcar_procesado(interrupt_id: str) -> bool:
    """Marca un interrupt como PROCESADO (FR-024 deduplicación).

    Delegado al cliente_interno — el MCP no expone tool para esta operación.
    """
    from grafo_4.servicios.cliente_interno import marcar_interrupt_procesado

    return await marcar_interrupt_procesado(interrupt_id)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def leer_historial_interrupts(prd_id: str) -> list[dict[str, Any]]:
    """Lee el historial completo de interrupts del Grafo 4 para un PRD.

    MCP tool: interrupt_leer_historial(thread_id=prd_id, grafo_id="GRAFO_4")

    Returns:
        Lista de interrupts ordenados por creado_en ASC.
    """
    log = logger.bind(prd_id=prd_id)
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.interrupt_leer_historial") as span:
        span.set_attribute("mcp.tool", "interrupt_leer_historial")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "interrupt_leer_historial",
                {"thread_id": prd_id, "grafo_id": _GRAFO_ID},
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.info("mcp_interrupt.historial_leido", cantidad=len(result) if result else 0)
            return result if result else []  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_interrupt.historial_leer.error", error=str(exc))
            raise
