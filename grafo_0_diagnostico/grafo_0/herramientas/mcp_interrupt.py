"""mcp_interrupt.py — Tool InterruptHITL: ciclo de vida de interrupts HITL."""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_0.herramientas.mcp_cliente import mcp_client
from grafo_0.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)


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

    Retorna el interrupt_id (UUID) generado.
    """
    log = logger.bind(feature_id=feature_id, tipo=tipo, mcp_tool="interrupt_crear")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.interrupt_hitl_crear") as span:
        span.set_attribute("mcp.tool", "interrupt_hitl_crear")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="interrupt_hitl_crear",
                arguments={
                    "feature_id": feature_id,
                    "grafo": "GRAFO_0",
                    "tipo": tipo,
                    "payload": payload,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            interrupt_id: str = result["interrupt_id"]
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

    Retorna el interrupt o None si no existe ninguno activo.
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="interrupt_leer_activo")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.interrupt_hitl_leer_activo") as span:
        span.set_attribute("mcp.tool", "interrupt_hitl_leer_activo")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="interrupt_hitl_leer_activo",
                arguments={
                    "feature_id": feature_id,
                    "estado": "ESPERANDO_RESPUESTA",
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            if result:
                log.info("mcp_interrupt.activo_encontrado", interrupt_id=result.get("interrupt_id"))
            else:
                log.debug("mcp_interrupt.sin_activo")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_interrupt.leer_activo.error", error=str(exc))
            raise


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def marcar_procesado(interrupt_id: str) -> bool:
    """Marca un interrupt como PROCESADO de forma atómica.

    Retorna True si se marcó exitosamente, False si ya estaba procesado/respondido
    por otro cliente (primera-en-llegar-gana).
    """
    log = logger.bind(interrupt_id=interrupt_id, mcp_tool="interrupt_marcar_procesado")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.interrupt_hitl_marcar_respondido") as span:
        span.set_attribute("mcp.tool", "interrupt_hitl_marcar_respondido")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="interrupt_hitl_marcar_respondido",
                arguments={"interrupt_id": interrupt_id},
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            exitoso: bool = result.get("exitoso", False)
            log.info("mcp_interrupt.marcado_procesado", exitoso=exitoso)
            return exitoso
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_interrupt.marcar_procesado.error", error=str(exc))
            raise
