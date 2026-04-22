"""Nodo de terminación sin artefactos — cuando PO abandona o agota 3 intentos."""
from __future__ import annotations

from typing import Any

import structlog

from grafo_0.estado import Grafo0Estado
from grafo_0.transporte.evento_ws import (
    TipoEventoWS,
    build_evento,
    payload_grafo_terminado_sin_artefactos,
)
from grafo_0.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def terminar_sin_artefactos(estado: Grafo0Estado) -> dict[str, Any]:
    """Nodo: termina el grafo sin escribir artefactos.

    Emite GRAFO_TERMINADO_SIN_ARTEFACTOS y cierra las conexiones WS.
    """
    feature_id = estado["feature_id"]
    intentos = estado.get("intentos_contenido_invalido", 0)
    respuesta = estado.get("_respuesta_contenido_invalido", {})

    if isinstance(respuesta, dict) and respuesta.get("tipo") == "ABANDONO":
        motivo = "ABANDONO_PO"
    else:
        motivo = "LIMITE_REFORMULACIONES"

    log = logger.bind(feature_id=feature_id, grafo="grafo_0", nodo="terminar_sin_artefactos")
    log.info("terminar_sin_artefactos.INICIADO", motivo=motivo, intentos=intentos)

    evento = build_evento(
        tipo=TipoEventoWS.GRAFO_TERMINADO_SIN_ARTEFACTOS,
        feature_id=feature_id,
        payload=payload_grafo_terminado_sin_artefactos(motivo=motivo),
    )
    await ws_manager.broadcast(feature_id, evento)
    await ws_manager.close_feature_connections(feature_id, code=1000)

    log.info("terminar_sin_artefactos.COMPLETADO", motivo=motivo)
    return {"fase_actual": "TERMINADO_SIN_ARTEFACTOS"}
