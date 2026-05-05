"""señalizar_completado.py — Señaliza al portal que la elicitación terminó y el grafo completa.

Nodo final del Grafo 1. Se ejecuta cuando el PO confirma el cierre del GI Borrador.

Nota: el PATCH /features/{fid}/estado { ELICITACION_COMPLETADA } LO HACE EL PORTAL (S4),
no este nodo. El portal llama directamente al API Backend cuando el PO confirma.
Este nodo solo:
  1. Emite GI_ELICITACION_COMPLETADA via SSE al portal
  2. Cierra el stream SSE de la feature
"""
from __future__ import annotations

import structlog

from grafo_1.estado import Grafo1Estado
from grafo_1.herramientas.mcp_sesion import registrar_cierre_sesion
from grafo_1.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_1.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def señalizar_completado(estado: Grafo1Estado) -> dict:  # type: ignore[type-arg]
    """Nodo final: emite el evento de completado y cierra el stream SSE."""
    feature_id = estado["feature_id"]
    gi_artefacto_id = estado.get("gi_artefacto_id", "")
    ronda = estado.get("ronda_actual", 1)
    sesion_id = estado.get("sesion_id", "")
    items_cerrados = estado.get("items_cerrados", [])
    workers_activos = estado.get("workers_activos", [])

    log = logger.bind(feature_id=feature_id, nodo="señalizar_completado")
    log.info("señalizar_completado.INICIO", gi_artefacto_id=gi_artefacto_id)

    # Persistir resumen de cierre para rehidratación del historial
    if sesion_id:
        await registrar_cierre_sesion(
            sesion_id=sesion_id,
            resumen_cierre={
                "rondas_completadas": ronda,
                "items_cerrados": items_cerrados,
                "workers_activos": workers_activos,
                "analisis_final": "Elicitación completada exitosamente.",
            },
        )

    # Emitir GRAFO_COMPLETADO al portal — dispara navegación a S4
    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.GRAFO_COMPLETADO,
            feature_id=feature_id,
            payload={
                "gi_artefacto_id": gi_artefacto_id,
                "rondas_completadas": ronda,
                "mensaje": "Elicitación completada. El GI Borrador está disponible.",
            },
        ),
    )

    log.info("señalizar_completado.COMPLETADO")

    return {
        "fase_actual": "COMPLETADO",
    }
