"""mcp_gi.py — Tool GI: lectura de Guía de Implementación (GI_BORRADOR / GI_FINAL).

Grafo 0 es estrictamente READ-ONLY para GI.
Se usa para detectar si la feature ya avanzó en el flujo y tiene especificación
técnica generada por el Grafo 1 (GI_BORRADOR) o el Grafo 2 (GI_FINAL).

Tool name en el MCP Server: "gi_leer"
  - Parámetros: feature_id (str), tipo (str = "GI_FINAL" | "GI_BORRADOR")
  - Retorna: ArtefactoMemoriaRead | null
    { id, feature_id, grafo_id, tipo_artefacto, contenido, version, creado_en }

Se llama una sola vez en el nodo leer_contexto_proyecto.
Primero intenta GI_FINAL; si no existe, intenta GI_BORRADOR.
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
async def _leer_gi(feature_id: str, tipo: str) -> dict[str, Any] | None:
    """Llama a gi_leer para un tipo específico."""
    log = logger.bind(feature_id=feature_id, tipo=tipo, mcp_tool="gi_leer")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.gi_leer") as span:
        span.set_attribute("mcp.tool", "gi_leer")
        span.set_attribute("gi.tipo", tipo)
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="gi_leer",
                arguments={"feature_id": feature_id, "tipo": tipo},
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            if result and isinstance(result, dict):
                log.info("mcp_gi.leido", tipo=tipo, version=result.get("version"))
                return result
            log.info("mcp_gi.no_existe", tipo=tipo)
            return None
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_gi.error", tipo=tipo, error=str(exc))
            raise


async def leer_gi_disponible(feature_id: str) -> dict[str, Any] | None:
    """Lee el GI más avanzado disponible para la feature.

    Intenta en orden: GI_FINAL → GI_BORRADOR → None.
    Retorna el artefacto completo (ArtefactoMemoriaRead con campo 'contenido')
    o None si la feature aún no tiene ningún GI generado.
    """
    gi_final = await _leer_gi(feature_id, "GI_FINAL")
    if gi_final:
        return gi_final
    return await _leer_gi(feature_id, "GI_BORRADOR")
