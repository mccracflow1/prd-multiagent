"""señalizar_gi_final_pendiente.py — Nodo final del Grafo 2.

Señaliza al API Backend que el GI Final fue aprobado por el LT.
El API transiciona la feature a GI_FINAL_PENDIENTE para que el LT
complete el DSR checklist antes de avanzar a REQ_TECNICOS_APROBADOS.
"""
from __future__ import annotations

from typing import Any

import structlog

from grafo_2.estado import Grafo2Estado
from grafo_2.herramientas.mcp_sesion import registrar_cierre_sesion
from grafo_2.servicios.cliente_interno import señalizar_gi_final_pendiente as _señalizar
from grafo_2.transporte.evento_ws import TipoEventoWS, build_evento, payload_grafo_completado
from grafo_2.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def señalizar_gi_final_pendiente(estado: Grafo2Estado) -> dict[str, Any]:
    """Nodo final: señaliza GI_FINAL_PENDIENTE al API Backend y cierra las conexiones WS."""
    feature_id = estado["feature_id"]
    gi_final_artefacto_id = estado.get("gi_final_artefacto_id", "")
    sesion_id = estado.get("sesion_id", "") or ""
    ronda = estado.get("ronda_actual", 1)
    items_cerrados = estado.get("items_cerrados", [])
    workers_activos = estado.get("workers_activos", [])

    log = logger.bind(feature_id=feature_id, nodo="señalizar_gi_final_pendiente")
    log.info("señalizar_gi_final_pendiente.INICIO")

    # Persistir resumen de cierre para rehidratación del historial
    if sesion_id:
        await registrar_cierre_sesion(
            sesion_id=sesion_id,
            resumen_cierre={
                "rondas_completadas": ronda,
                "items_cerrados": items_cerrados,
                "workers_activos": workers_activos,
                "analisis_final": "Definición técnica completada exitosamente.",
            },
        )

    try:
        await _señalizar(feature_id, gi_final_artefacto_id)
        log.info("señalizar_gi_final_pendiente.COMPLETADO")
    except Exception as exc:
        log.error("señalizar_gi_final_pendiente.ERROR", error=str(exc), exc_info=True)
        # No bloqueamos — el grafo terminó correctamente; la señalización puede reintentarse

    # Emitir GRAFO_COMPLETADO al portal
    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.GRAFO_COMPLETADO,
            feature_id=feature_id,
            payload=payload_grafo_completado(),
        ),
    )

    # Cerrar conexiones WS de esta feature
    await ws_manager.close_feature_connections(feature_id, code=1000)

    return {
        "gi_final_pendiente": True,
        "fase_actual": "COMPLETADO",
    }
