"""mcp_interrupt.py — Tool InterruptHITL: ciclo de vida de interrupts HITL.

Herramientas MCP reales:
  - interrupt_crear(grafo_id, feature_id, tipo, thread_id, payload) → dict  {id, ...}
  - interrupt_leer_activo(feature_id) → dict | None  {id, estado, payload, ...}

NOTA: el MCP no expone una tool para marcar el interrupt como procesado.
      Esa operación se realiza vía HTTP al API Backend desde cliente_interno.py
      (función marcar_interrupt_procesado).
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_0.herramientas.mcp_cliente import mcp_client
from grafo_0.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)

_GRAFO_ID = "GRAFO_0"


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
    """Crea un nuevo InterruptHITL en el MCP Server.

    MCP tool: interrupt_crear(grafo_id, feature_id, tipo, thread_id, payload) → dict
      - grafo_id: siempre "GRAFO_0" para este servicio
      - thread_id: igual a feature_id (convención de este sistema — ver lanzador.py)
      - Retorna dict con campo "id" (UUID string) del interrupt creado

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
                    "thread_id": feature_id,  # thread_id == feature_id en este sistema
                    "payload": payload,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            # MCP retorna _ser(interrupt) → dict con campo "id"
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
    """Lee el interrupt activo (ESPERANDO_RESPUESTA) para una feature.

    MCP tool: interrupt_leer_activo(feature_id) → dict | None
      - Retorna dict con "id", "estado", "payload", "tipo", etc.
      - Retorna None si no hay interrupt activo.

    Returns:
        dict del interrupt (con campo "id") o None si no existe ninguno activo.
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="interrupt_leer_activo")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.interrupt_leer_activo") as span:
        span.set_attribute("mcp.tool", "interrupt_leer_activo")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="interrupt_leer_activo",
                arguments={
                    "feature_id": feature_id,
                    "grafo_id": _GRAFO_ID,
                },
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
    """Marca un interrupt como PROCESADO de forma atómica.

    NOTA ARQUITECTÓNICA: el MCP Server no expone una tool para esta operación.
    Se delega al cliente_interno que llama al API Backend via HTTP (canal aplicación).
    El API Backend aplica la guarda de deduplicación (FR-024).

    Retorna True si se marcó exitosamente, False si ya estaba procesado/respondido
    por otro cliente (primera-en-llegar-gana).
    """
    from grafo_0.servicios.cliente_interno import marcar_interrupt_procesado

    return await marcar_interrupt_procesado(interrupt_id)
