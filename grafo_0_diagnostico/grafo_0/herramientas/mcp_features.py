"""mcp_features.py — Tool Feature: lista features existentes del proyecto.

Grafo 0 es estrictamente READ-ONLY para features (solo lectura de backlog).
Las features se cargan una sola vez al inicio del grafo (nodo leer_contexto_proyecto)
y se cachean en estado.features_existentes.

Tool name en el MCP Server: "feature_listar_por_proyecto"
  - Parámetros: proyecto_id (str), excluir_feature_id (str | None)
  - Retorna: list[dict]  — resumen de features existentes en el proyecto,
                           excluyendo la feature que se está diagnosticando.
  - Campos por feature: id, titulo_idea, descripcion_idea,
                        estado_flujo_feature, feature_padre_id

Propósito:
  El LLM usa esta lista para detectar solapamiento o duplicados con ideas
  ya registradas en el backlog antes de generar el SE_DIAG.
"""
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
async def listar_features_proyecto(
    proyecto_id: str,
    excluir_feature_id: str,
) -> list[dict[str, Any]]:
    """Lista las features existentes del proyecto, excluyendo la feature actual.

    Retorna lista con: id, titulo_idea, descripcion_idea,
                       estado_flujo_feature, feature_padre_id.
    Lista vacía si no hay otras features o el MCP no responde.

    MCP tool: feature_listar_por_proyecto(proyecto_id, excluir_feature_id) → list[dict]

    Args:
        proyecto_id:         UUID del proyecto.
        excluir_feature_id:  UUID de la feature que se está diagnosticando.

    Returns:
        Lista de features serializada. Lista vacía ante fallo graceful.
    """
    log = logger.bind(
        proyecto_id=proyecto_id,
        excluir_feature_id=excluir_feature_id,
        mcp_tool="feature_listar_por_proyecto",
    )

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.feature_listar_por_proyecto") as span:
        span.set_attribute("mcp.tool", "feature_listar_por_proyecto")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="feature_listar_por_proyecto",
                arguments={
                    "proyecto_id": proyecto_id,
                    "excluir_feature_id": excluir_feature_id,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            features: list[dict[str, Any]] = result if isinstance(result, list) else []
            log.info("mcp_features.listadas", count=len(features))
            return features
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_features.error", error=str(exc))
            raise
