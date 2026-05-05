"""señalizar_hu_aprobadas.py — Nodo final del Grafo 3.

Señaliza al API Backend que las HUs fueron aprobadas por el PO.
El API transiciona la feature a HU_APROBADAS.
"""
from __future__ import annotations

from typing import Any

import structlog

from grafo_3.estado import Grafo3Estado
from grafo_3.servicios.cliente_interno import señalizar_hu_aprobadas as _señalizar
from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento, payload_grafo_completado
from grafo_3.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def señalizar_hu_aprobadas(estado: Grafo3Estado) -> dict[str, Any]:
    """Nodo final: señaliza HU_APROBADAS al API Backend y cierra conexiones WS."""
    feature_id = estado["feature_id"]
    ronda = estado.get("ronda_actual", 1)
    hus_generadas = estado.get("hus_generadas", [])
    plan_id = estado.get("plan_id") or ""

    log = logger.bind(feature_id=feature_id, nodo="señalizar_hu_aprobadas")
    log.info("señalizar_hu_aprobadas.INICIO", n_hus=len(hus_generadas))

    try:
        await _señalizar(feature_id)
        log.info("señalizar_hu_aprobadas.COMPLETADO")
    except Exception as exc:
        log.error("señalizar_hu_aprobadas.ERROR", error=str(exc), exc_info=True)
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
        "hu_aprobadas_pendiente": True,
        "fase_actual": "COMPLETADO",
    }
