"""mcp_componentes.py — Tool Componente: lectura de componentes técnicos del proyecto.

Grafo 0 es estrictamente READ-ONLY para componentes.
Se usa para contextualizar las subfeatures sugeridas con la arquitectura técnica
ya definida por el Grafo 2 en features anteriores del mismo proyecto.

Tool name en el MCP Server: "componente_leer"
  - Parámetros: feature_id (str)
  - Retorna: list[ComponenteTecnicoRead]
    [{ id, feature_id, nombre, responsabilidad, creado_en }]

Nota: componente_leer opera por feature_id, no por proyecto_id.
Para obtener componentes a nivel de proyecto, el nodo leer_contexto_proyecto
itera las features existentes que tengan estado avanzado (GI_FINAL o superior)
y agrega sus componentes. Esta lógica se centraliza en el nodo, no aquí.
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_0.herramientas.mcp_cliente import mcp_client
from grafo_0.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)

# Estados que indican que una feature ya tiene arquitectura técnica definida
_ESTADOS_CON_ARQUITECTURA = {
    "DEFINIENDO_REQ_TECNICOS",
    "GI_FINAL_PENDIENTE",
    "REQ_TECNICOS_APROBADOS",
    "GENERANDO_HU",
    "HU_APROBADAS",
    "GENERANDO_PRD",
    "LISTA_PARA_DESARROLLO",
}


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def leer_componentes_feature(feature_id: str) -> list[dict[str, Any]]:
    """Lee los ComponentesTécnicos registrados para una feature específica.

    MCP tool: componente_leer(feature_id) → list[ComponenteTecnicoRead]

    Returns:
        Lista de componentes. Lista vacía si la feature no tiene componentes.
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="componente_leer")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.componente_leer") as span:
        span.set_attribute("mcp.tool", "componente_leer")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="componente_leer",
                arguments={"feature_id": feature_id},
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            componentes: list[dict[str, Any]] = result if isinstance(result, list) else []
            log.info("mcp_componentes.leidos", count=len(componentes))
            return componentes
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_componentes.error", error=str(exc))
            raise


async def leer_componentes_proyecto(
    features_existentes: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Agrega componentes técnicos de todas las features del proyecto que ya
    tienen arquitectura definida (estado GI_FINAL_PENDIENTE o posterior).

    Llama componente_leer una vez por feature relevante. Fallo graceful
    por feature individual: si una falla, continúa con las demás.

    Args:
        features_existentes: lista de FeatureResumen del proyecto
                             (salida de feature_listar_por_proyecto).

    Returns:
        Lista unificada de componentes con campo extra 'feature_titulo'
        para que el LLM sepa a qué feature pertenece cada componente.
    """
    log = logger.bind(grafo="grafo_0", nodo="leer_contexto_proyecto")
    todos_componentes: list[dict[str, Any]] = []

    for feature in features_existentes:
        estado = feature.get("estado_flujo_feature", "")
        if estado not in _ESTADOS_CON_ARQUITECTURA:
            continue
        feature_id = feature.get("id", "")
        if not feature_id:
            continue
        try:
            componentes = await leer_componentes_feature(feature_id)
            for comp in componentes:
                comp["feature_titulo"] = feature.get("titulo_idea", "")
            todos_componentes.extend(componentes)
        except Exception as exc:
            log.warning(
                "mcp_componentes.feature_fallida_ignorada",
                feature_id=feature_id,
                error=str(exc),
            )

    log.info("mcp_componentes.proyecto_total", count=len(todos_componentes))
    return todos_componentes
