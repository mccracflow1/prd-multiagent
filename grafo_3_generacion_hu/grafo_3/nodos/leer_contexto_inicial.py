"""leer_contexto_inicial.py — Nodo 1 del Grafo 3.

Lee desde el MCP Server:
  - GI_FINAL    via gi_leer(feature_id, tipo="GI_FINAL")    → obligatorio
  - GI_BORRADOR via gi_leer(feature_id, tipo="GI_BORRADOR") → referencia funcional (opcional)

IMPORTANTE — wrapper MCP vs contenido funcional:
  gi_leer() devuelve { id, feature_id, grafo_id, tipo_artefacto, contenido, version, creado_en }
  El payload funcional del GI está en el campo "contenido".
"""
from __future__ import annotations

import asyncio
from typing import Any

import structlog

from grafo_3.estado import Grafo3Estado
from grafo_3.herramientas.mcp_gi import leer_gi_borrador, leer_gi_final
from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_3.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def leer_contexto_inicial(estado: Grafo3Estado) -> dict[str, Any]:
    """Nodo: carga el GI Final + GI Borrador desde el MCP Server."""
    feature_id = estado["feature_id"]
    log = logger.bind(feature_id=feature_id, nodo="leer_contexto_inicial")
    log.info("leer_contexto_inicial.INICIO")

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.GRAFO_INICIADO,
            feature_id=feature_id,
            payload={"grafo": "GRAFO_3", "mensaje": "Iniciando generación de Historias de Usuario..."},
        ),
    )
    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload={"nodo": "leer_contexto_inicial", "mensaje": "Cargando contexto inicial..."},
        ),
    )

    # ── 1. GI Final (obligatorio) + GI Borrador (opcional) en paralelo ───────
    gi_final_wrapper, gi_borrador_wrapper = await asyncio.gather(
        leer_gi_final(feature_id),
        leer_gi_borrador(feature_id),
        return_exceptions=False,
    )

    if not gi_final_wrapper:
        log.error("leer_contexto_inicial.GI_FINAL_NO_ENCONTRADO")
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                feature_id=feature_id,
                payload={
                    "nodo": "leer_contexto_inicial",
                    "error": (
                        "GI Final no encontrado en MCP. "
                        "El Grafo 3 requiere que el Grafo 2 haya completado exitosamente."
                    ),
                    "reintentos": 0,
                },
            ),
        )
        return {"fase_actual": "ERROR", "error_mensaje": "GI Final no encontrado en MCP"}

    # Extraer contenido funcional del wrapper MCP
    if isinstance(gi_final_wrapper, dict) and "contenido" in gi_final_wrapper:
        gi_final: dict[str, Any] = gi_final_wrapper["contenido"]
    else:
        gi_final = gi_final_wrapper  # type: ignore[assignment]

    gi_borrador: dict[str, Any] | None = None
    if gi_borrador_wrapper:
        if isinstance(gi_borrador_wrapper, dict) and "contenido" in gi_borrador_wrapper:
            gi_borrador = gi_borrador_wrapper["contenido"]
        else:
            gi_borrador = gi_borrador_wrapper  # type: ignore[assignment]

    log.info(
        "leer_contexto_inicial.COMPLETADO",
        gi_final_ok=True,
        gi_borrador_ok=bool(gi_borrador),
        gi_final_secciones=list(gi_final.keys()) if isinstance(gi_final, dict) else [],
    )

    return {
        "gi_final": gi_final,
        "gi_borrador": gi_borrador,
        "fase_actual": "INICIANDO",
    }
