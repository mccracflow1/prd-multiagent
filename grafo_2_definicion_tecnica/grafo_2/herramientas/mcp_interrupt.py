"""mcp_interrupt.py — Ciclo de vida de interrupts del Grafo 2.

El Grafo 2 tiene dos tipos de interrupt:
  - TANDA_PREGUNTAS : preguntas técnicas al LT durante el loop de definición
  - GI_REVISION     : revisión final del GI Final por el LT

MCP tools:
  interrupt_crear(grafo_id, feature_id, tipo, thread_id, payload) → {id}
  interrupt_leer_activo(feature_id) → dict | None

marcar_procesado → via HTTP al API Backend (cliente_interno.py) — igual que Grafo 0/1.
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_2.herramientas.mcp_cliente import mcp_client
from grafo_2.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)

_GRAFO_ID = "GRAFO_2"


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def crear_interrupt(
    feature_id: str,
    tipo: str,
    payload: dict[str, Any],
) -> str:
    """Crea un InterruptHITL en el MCP Server.

    tipo: "TANDA_PREGUNTAS" | "GI_REVISION"

    Returns:
        interrupt_id (UUID str).
    """
    log = logger.bind(feature_id=feature_id, tipo=tipo)
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.interrupt_crear") as span:
        span.set_attribute("mcp.tool", "interrupt_crear")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "interrupt_crear",
                {
                    "grafo_id": _GRAFO_ID,
                    "feature_id": feature_id,
                    "tipo": tipo,
                    "thread_id": feature_id,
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
async def leer_interrupt_activo(feature_id: str) -> dict[str, Any] | None:
    """Lee el interrupt activo (ESPERANDO_RESPUESTA) para la feature."""
    log = logger.bind(feature_id=feature_id)
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.interrupt_leer_activo") as span:
        span.set_attribute("mcp.tool", "interrupt_leer_activo")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "interrupt_leer_activo", {"feature_id": feature_id, "grafo_id": _GRAFO_ID}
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
    from grafo_2.servicios.cliente_interno import marcar_interrupt_procesado

    return await marcar_interrupt_procesado(interrupt_id)
