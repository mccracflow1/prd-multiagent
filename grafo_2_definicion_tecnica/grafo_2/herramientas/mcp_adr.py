"""mcp_adr.py — Herramienta ADR para el Grafo 2.

Grafo 2 tiene permiso de LECTURA y ESCRITURA sobre ADRs (ver AGENTS.md ACL Matrix).

Tipos de ADR que puede escribir:
  - FORMAL             → Sub Arquitecto (mín. 2 alternativas con tradeoffs explícitos)
  - DECISION_IMPLEMENTACION → Otros workers (Sub Datos, Sub Integraciones, Sub Performance, Sub DevOps)

MCP tools (nombres canónicos del servidor):
  adr_consulta_inicial(proyecto_id, feature_id?) → list[dict]
  adr_crear(grafo_id, titulo, contexto, decision_elegida, consecuencias, tipo_adr,
            alcance, capa, subagente, proyecto_id, feature_id?, alternativas?, estado?) → dict
  adr_actualizar_estado(grafo_id, adr_id, nuevo_estado) → dict
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_2.herramientas.mcp_cliente import mcp_client
from grafo_2.observabilidad.metricas import adrs_escritos_total
from grafo_2.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)

_GRAFO_ID = "GRAFO_2"


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def leer_adrs(proyecto_id: str, feature_id: str | None = None) -> list[dict[str, Any]]:
    """Lee ADRs GLOBAL + PROYECTO + FEATURE desde el MCP Server.

    MCP tool: adr_consulta_inicial(proyecto_id, feature_id) → list[dict]
    """
    log = logger.bind(proyecto_id=proyecto_id, feature_id=feature_id)
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.adr_consulta_inicial") as span:
        span.set_attribute("mcp.tool", "adr_consulta_inicial")
        t = time.monotonic()
        try:
            args: dict[str, Any] = {"proyecto_id": proyecto_id}
            if feature_id:
                args["feature_id"] = feature_id

            result = await mcp_client.call_tool("adr_consulta_inicial", args)
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))

            if isinstance(result, list):
                adrs: list[dict[str, Any]] = result
            elif isinstance(result, dict):
                adrs = result.get("adrs", [])
            else:
                adrs = []

            log.info("mcp_adr.leidos", count=len(adrs))
            return adrs
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_adr.leer.error", error=str(exc))
            log.warning("mcp_adr.fallo_graceful_retornando_vacio")
            return []


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def escribir_adr_formal(
    proyecto_id: str,
    feature_id: str,
    capa: str,
    subagente: str,
    titulo: str,
    contexto_adr: str,
    alternativas: list[dict[str, Any]],
    decision_elegida: str,
    consecuencias: str,
    alcance: str = "FEATURE",
) -> dict[str, Any]:
    """Escribe un ADR FORMAL en el MCP Server.

    Solo el Sub Arquitecto debe llamar esta función.
    alternativas: lista de ≥2 dicts con {titulo, pros: [str], contras: [str]}

    MCP tool: adr_crear(grafo_id, titulo, contexto, decision_elegida, consecuencias,
                        tipo_adr, alcance, capa, subagente, proyecto_id, feature_id,
                        alternativas, estado)
    """
    log = logger.bind(feature_id=feature_id, subagente=subagente, tipo="FORMAL")
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.adr_crear_formal") as span:
        span.set_attribute("mcp.tool", "adr_crear")
        t = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                "adr_crear",
                {
                    "grafo_id": _GRAFO_ID,
                    "titulo": titulo,
                    "contexto": contexto_adr,
                    "decision_elegida": decision_elegida,
                    "consecuencias": consecuencias,
                    "tipo_adr": "FORMAL",
                    "alcance": alcance,
                    "capa": capa,
                    "subagente": subagente,
                    "proyecto_id": proyecto_id,
                    "feature_id": feature_id,
                    "alternativas": alternativas,
                    "estado": "BORRADOR",
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            adr_id = result.get("id", "") if isinstance(result, dict) else ""
            log.info("mcp_adr.formal_escrito", adr_id=adr_id)
            adrs_escritos_total.labels(grafo="grafo_2", tipo_adr="FORMAL").inc()
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_adr.formal.error", error=str(exc))
            raise


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10), reraise=True)
async def escribir_adr_decision(
    proyecto_id: str,
    feature_id: str,
    capa: str,
    subagente: str,
    titulo: str,
    contexto_adr: str,
    decision_elegida: str,
    consecuencias: str,
    alcance: str = "FEATURE",
    alternativas: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Escribe un ADR DECISION_IMPLEMENTACION en el MCP Server.

    Para Sub Datos, Sub Integraciones, Sub Performance, Sub DevOps.
    Estado se fija en APROBADO automáticamente (no requiere HITL).

    MCP tool: adr_crear(grafo_id, titulo, contexto, decision_elegida, consecuencias,
                        tipo_adr, alcance, capa, subagente, proyecto_id, feature_id,
                        alternativas?, estado)
    """
    log = logger.bind(feature_id=feature_id, subagente=subagente, tipo="DECISION_IMPLEMENTACION")
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.adr_crear_decision") as span:
        span.set_attribute("mcp.tool", "adr_crear")
        t = time.monotonic()
        try:
            payload: dict[str, Any] = {
                "grafo_id": _GRAFO_ID,
                "titulo": titulo,
                "contexto": contexto_adr,
                "decision_elegida": decision_elegida,
                "consecuencias": consecuencias,
                "tipo_adr": "DECISION_IMPLEMENTACION",
                "alcance": alcance,
                "capa": capa,
                "subagente": subagente,
                "proyecto_id": proyecto_id,
                "feature_id": feature_id,
                "estado": "APROBADO",
            }
            if alternativas:
                payload["alternativas"] = alternativas

            result = await mcp_client.call_tool("adr_crear", payload)
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            adr_id = result.get("id", "") if isinstance(result, dict) else ""
            log.info("mcp_adr.decision_escrito", adr_id=adr_id)
            adrs_escritos_total.labels(grafo="grafo_2", tipo_adr="DECISION_IMPLEMENTACION").inc()
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t) * 1000, 2))
            log.error("mcp_adr.decision.error", error=str(exc))
            raise
