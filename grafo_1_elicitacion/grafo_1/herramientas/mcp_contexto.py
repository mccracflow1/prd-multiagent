"""mcp_contexto.py — Tool Contexto: lee SE_DIAG/SE_COMP del Grafo 0 y persiste contexto acumulado.

Herramientas MCP reales:
  - diagnostico_leer(feature_id) → dict | None  [SE_DIAG del Grafo 0]
  - comprension_leer(feature_id) → dict | None  [SE_COMP del Grafo 0]
  - contexto_upsert(feature_id, grafo_id, contenido) → dict  [CONTEXTO_SESION]
  - contexto_leer(feature_id, grafo_id) → dict | None
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_1.herramientas.mcp_cliente import mcp_client
from grafo_1.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def leer_se_diag(feature_id: str) -> dict[str, Any] | None:
    """Lee el artefacto SE_DIAG del Grafo 0 desde MCP.

    MCP tool: diagnostico_leer(feature_id) → dict | None
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="diagnostico_leer")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.diagnostico_leer") as span:
        span.set_attribute("mcp.tool", "diagnostico_leer")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="diagnostico_leer",
                arguments={"feature_id": feature_id},
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            if result:
                log.info("mcp_contexto.se_diag_leido")
                # Extraer el payload funcional del wrapper MCP
                # El servidor devuelve { id, feature_id, grafo_id, tipo_artefacto, contenido, version, creado_en }
                # El contenido funcional del SE_DIAG está en el campo "contenido"
                if isinstance(result, dict) and "contenido" in result:
                    return result["contenido"]  # type: ignore[no-any-return]
            else:
                log.warning("mcp_contexto.se_diag_no_encontrado")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_contexto.se_diag.error", error=str(exc))
            raise


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def leer_se_comp(feature_id: str) -> dict[str, Any] | None:
    """Lee el artefacto SE_COMP del Grafo 0 desde MCP.

    MCP tool: comprension_leer(feature_id) → dict | None
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="comprension_leer")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.comprension_leer") as span:
        span.set_attribute("mcp.tool", "comprension_leer")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="comprension_leer",
                arguments={"feature_id": feature_id},
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            if result:
                log.info("mcp_contexto.se_comp_leido")
                # Extraer el payload funcional del wrapper MCP
                if isinstance(result, dict) and "contenido" in result:
                    return result["contenido"]  # type: ignore[no-any-return]
            else:
                log.warning("mcp_contexto.se_comp_no_encontrado")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_contexto.se_comp.error", error=str(exc))
            raise


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def upsert_contexto_sesion(feature_id: str, contenido: dict[str, Any]) -> dict[str, Any]:
    """Upsert del contexto acumulado de la sesión del Grafo 1 en MCP.

    MCP tool: contexto_upsert(feature_id, grafo_id, contenido) → dict
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="contexto_upsert")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.contexto_upsert") as span:
        span.set_attribute("mcp.tool", "contexto_upsert")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="contexto_upsert",
                arguments={
                    "feature_id": feature_id,
                    "grafo_id": "GRAFO_1",
                    "contenido": contenido,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.info("mcp_contexto.sesion.upserted")
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_contexto.sesion.error", error=str(exc))
            raise


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def leer_contexto_sesion(feature_id: str) -> dict[str, Any]:
    """Lee el contexto acumulado más reciente del Grafo 1 desde MCP.

    Fuente de verdad durable — no depende del estado LangGraph en memoria.
    MCP tool: contexto_leer(feature_id, grafo_id) → dict | None
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="contexto_leer")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.contexto_leer") as span:
        span.set_attribute("mcp.tool", "contexto_leer")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="contexto_leer",
                arguments={
                    "feature_id": feature_id,
                    "grafo_id": "GRAFO_1",
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            if result and isinstance(result, dict):
                contenido = result.get("contenido") or result
                if isinstance(contenido, dict) and contenido:
                    log.info("mcp_contexto.sesion.leido", n_keys=len(contenido))
                    return contenido
            log.warning("mcp_contexto.sesion.leer.vacio")
            return {}
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.warning("mcp_contexto.sesion.leer.error", error=str(exc))
            return {}
