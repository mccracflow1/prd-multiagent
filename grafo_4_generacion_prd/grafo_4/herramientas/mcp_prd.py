"""mcp_prd.py — Herramientas MCP para PRDs (Grafo 4).

El Grafo 4 tiene permiso de ESCRITURA y LECTURA sobre PRDs.

MCP tools:
  prd_crear(prd_id, feature_id, hu_ids, titulo) → {id, ...}
  prd_actualizar(prd_id, contenido_markdown?, conflictos_json?, estado?) → {id, ...}
  prd_leer_por_feature(feature_id) → list[dict]
"""
from __future__ import annotations

import json
import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_4.herramientas.mcp_cliente import mcp_client
from grafo_4.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def prd_crear(
    prd_id: str,
    feature_id: str,
    hu_ids: list[str],
    titulo: str,
) -> dict[str, Any]:
    """Crea un PRD en MCP al inicio del Grafo 4.

    Returns: {id, feature_id, estado, ...}
    """
    log = logger.bind(prd_id=prd_id, feature_id=feature_id)
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.prd_crear") as span:
        span.set_attribute("mcp.tool", "prd_crear")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "prd_crear",
                {
                    "id": prd_id,
                    "feature_id": feature_id,
                    "hu_ids": hu_ids,
                    "titulo": titulo,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.info("mcp_prd.creado", estado=result.get("estado") if isinstance(result, dict) else None)
            return result if isinstance(result, dict) else {}
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_prd.crear.error", error=str(exc))
            raise


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def prd_actualizar(
    prd_id: str,
    contenido_markdown: str | None = None,
    conflictos: dict | None = None,
    estado: str | None = None,
) -> dict[str, Any]:
    """Actualiza un PRD existente en MCP.

    Parámetros opcionales:
      - contenido_markdown : texto completo del PRD
      - conflictos         : dict {detectados: [...], resueltos: [...]} serializado a JSON
      - estado             : "GENERANDO" | "EN_REVISION_LT" | "APROBADO"
    """
    log = logger.bind(prd_id=prd_id, estado=estado)
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.prd_actualizar") as span:
        span.set_attribute("mcp.tool", "prd_actualizar")
        t = time.monotonic()
        try:
            args: dict[str, Any] = {"prd_id": prd_id}
            if contenido_markdown is not None:
                args["contenido_markdown"] = contenido_markdown
            if conflictos is not None:
                args["conflictos_json"] = json.dumps(conflictos, ensure_ascii=False)
            if estado is not None:
                args["estado"] = estado

            result = await mcp_client.call_tool("prd_actualizar", args)
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.info("mcp_prd.actualizado")
            return result if isinstance(result, dict) else {}
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_prd.actualizar.error", error=str(exc))
            raise


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def prd_leer_por_feature(feature_id: str) -> list[dict[str, Any]]:
    """Lee todos los PRDs de un feature desde MCP."""
    log = logger.bind(feature_id=feature_id)
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.prd_leer_por_feature") as span:
        span.set_attribute("mcp.tool", "prd_leer_por_feature")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "prd_leer_por_feature", {"feature_id": feature_id}
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            prds: list[dict[str, Any]] = result if isinstance(result, list) else []
            log.info("mcp_prd.leidos_por_feature", n_prds=len(prds))
            return prds
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_prd.leer_por_feature.error", error=str(exc))
            return []
