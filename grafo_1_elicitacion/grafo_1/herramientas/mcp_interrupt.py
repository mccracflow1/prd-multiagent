"""mcp_interrupt.py — Tool InterruptHITL: ciclo de vida de interrupts del Grafo 1.

Herramientas MCP reales:
  - interrupt_crear(grafo_id, feature_id, tipo, thread_id, payload) → dict {id, ...}
  - interrupt_leer_activo(feature_id) → dict | None

NOTA: marcar como procesado se hace via HTTP al API Backend (cliente_interno.py),
      igual que en Grafo 0. El MCP no expone una tool para esa operación.

El único tipo de interrupt del Grafo 1 es: TANDA_PREGUNTAS
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_1.herramientas.mcp_cliente import mcp_client
from grafo_1.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)

_GRAFO_ID = "GRAFO_1"


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def crear_interrupt(
    feature_id: str,
    tipo: str,
    payload: dict[str, Any],
) -> str:
    """Crea un InterruptHITL en el MCP Server.

    Para Grafo 1 el tipo siempre es "TANDA_PREGUNTAS".
    MCP tool: interrupt_crear(grafo_id, feature_id, tipo, thread_id, payload) → dict {id}

    Returns:
        interrupt_id (str UUID) del interrupt creado.
    """
    log = logger.bind(feature_id=feature_id, tipo=tipo, mcp_tool="interrupt_crear")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.interrupt_crear") as span:
        span.set_attribute("mcp.tool", "interrupt_crear")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="interrupt_crear",
                arguments={
                    "grafo_id": _GRAFO_ID,
                    "feature_id": feature_id,
                    "tipo": tipo,
                    "thread_id": feature_id,  # thread_id == feature_id por convención
                    "payload": payload,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            interrupt_id: str = result["id"]
            log.info("mcp_interrupt.creado", interrupt_id=interrupt_id)
            return interrupt_id
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_interrupt.crear.error", error=str(exc))
            raise


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def leer_interrupt_activo(feature_id: str) -> dict[str, Any] | None:
    """Lee el interrupt activo (ESPERANDO_RESPUESTA) para la feature.

    MCP tool: interrupt_leer_activo(feature_id) → dict | None

    Returns:
        dict del interrupt (con "id", "estado", "payload", "tipo") o None.
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="interrupt_leer_activo")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.interrupt_leer_activo") as span:
        span.set_attribute("mcp.tool", "interrupt_leer_activo")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="interrupt_leer_activo",
                arguments={"feature_id": feature_id, "grafo_id": _GRAFO_ID},
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            if result:
                log.info("mcp_interrupt.activo_encontrado", interrupt_id=result.get("id"))
            else:
                log.debug("mcp_interrupt.sin_activo")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_interrupt.leer_activo.error", error=str(exc))
            raise


async def marcar_procesado(interrupt_id: str) -> bool:
    """Marca un interrupt como PROCESADO (primera-en-llegar-gana).

    Delegado al cliente_interno — el MCP no expone tool para esta operación.
    Retorna True si se marcó exitosamente, False si ya estaba procesado.
    """
    from grafo_1.servicios.cliente_interno import marcar_interrupt_procesado

    return await marcar_interrupt_procesado(interrupt_id)
