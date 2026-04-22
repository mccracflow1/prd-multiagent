"""Nodo: señalizar_elicitando — señaliza al API Backend que el grafo completó (Fase 1).

Spec: T041

Comportamiento:
1. Si titulo_idea_actualizado o descripcion_idea_actualizada son no-nulos (FR-020),
   llama cliente_interno.actualizar_idea_feature() PRIMERO.
2. Llama cliente_interno.señalizar_estado_elicitando().
3. Emite GRAFO_COMPLETADO via ws_manager.
4. Cierra conexiones WS de la feature.

En caso de error persistente del cliente interno, el error emite GRAFO_ERROR
(manejado dentro de cliente_interno) y re-lanza.
"""
from __future__ import annotations

from typing import Any

import structlog

from grafo_0.estado import Grafo0Estado
from grafo_0.servicios import cliente_interno
from grafo_0.transporte.evento_ws import (
    TipoEventoWS,
    build_evento,
    payload_grafo_completado,
)
from grafo_0.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def señalizar_elicitando(estado: Grafo0Estado) -> dict[str, Any]:
    """Nodo LangGraph: señaliza ELICITANDO al API Backend y cierra el grafo."""
    feature_id = estado["feature_id"]

    log = logger.bind(
        feature_id=feature_id,
        grafo="grafo_0",
        nodo="señalizar_elicitando",
        fase="FASE_1",
    )
    log.info("señalizar_elicitando.INICIADO")

    # FR-020: si el PO actualizó título o descripción, propagar antes de señalizar
    titulo_actualizado = estado.get("titulo_idea_actualizado")
    descripcion_actualizada = estado.get("descripcion_idea_actualizada")

    if titulo_actualizado or descripcion_actualizada:
        titulo = titulo_actualizado or estado.get("titulo_idea", "")
        descripcion = descripcion_actualizada or estado.get("descripcion_idea", "")
        log.info("señalizar_elicitando.ACTUALIZANDO_IDEA")
        await cliente_interno.actualizar_idea_feature(feature_id, titulo, descripcion)

    # Señalizar ELICITANDO al API Backend
    await cliente_interno.señalizar_estado_elicitando(feature_id)

    # Emitir GRAFO_COMPLETADO via WebSocket
    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.GRAFO_COMPLETADO,
            feature_id=feature_id,
            payload=payload_grafo_completado(estado_siguiente="ELICITANDO"),
        ),
    )

    # Cerrar conexiones WS de la feature (grafo terminado)
    await ws_manager.close_feature_connections(feature_id)

    log.info("señalizar_elicitando.COMPLETADO")

    return {"fase_actual": "COMPLETADO"}
