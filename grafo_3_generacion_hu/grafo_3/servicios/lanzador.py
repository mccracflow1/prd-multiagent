"""servicios/lanzador.py — Lanzador del Grafo 3 (patrón idéntico al Grafo 2)."""
from __future__ import annotations

import asyncio
import time
from typing import Any

import structlog

from grafo_3.estado import estado_inicial
from grafo_3.observabilidad.metricas import grafo_duracion_segundos
from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento, payload_grafo_error
from grafo_3.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

_compiled_graph: Any = None


def set_graph(compiled_graph: Any) -> None:
    global _compiled_graph
    _compiled_graph = compiled_graph


def get_graph() -> Any:
    if _compiled_graph is None:
        raise RuntimeError(
            "Grafo 3 no inicializado. Llama a set_graph() desde el lifespan de la app."
        )
    return _compiled_graph


async def _ejecutar_grafo(feature_id: str, proyecto_id: str = "") -> None:
    """Corre el grafo via astream_events y emite EventoWS por cada evento relevante."""
    graph = get_graph()
    initial_state = estado_inicial(feature_id=feature_id, proyecto_id=proyecto_id)
    config = {"configurable": {"thread_id": feature_id}}

    log = logger.bind(feature_id=feature_id, grafo="grafo_3")
    start_time = time.monotonic()
    log.info("lanzador.INICIADO")

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.GRAFO_INICIADO,
            feature_id=feature_id,
            payload={"grafo": "GRAFO_3", "mensaje": "Iniciando generación de Historias de Usuario..."},
        ),
    )

    try:
        async for event in graph.astream_events(initial_state, config, version="v2"):
            await _procesar_evento_langgraph(feature_id, event)

        total_s = time.monotonic() - start_time
        grafo_duracion_segundos.labels(grafo="grafo_3", resultado="completado").observe(total_s)
        log.info("lanzador.COMPLETADO", total_elapsed_ms=round(total_s * 1000, 2))

    except Exception as exc:
        total_s = time.monotonic() - start_time
        grafo_duracion_segundos.labels(grafo="grafo_3", resultado="error").observe(total_s)
        log.error("lanzador.ERROR_NO_CONTROLADO", error=str(exc), exc_info=True)
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                feature_id=feature_id,
                payload=payload_grafo_error(
                    nodo="lanzador",
                    error=str(exc),
                    reintentos=0,
                ),
            ),
        )


async def _procesar_evento_langgraph(feature_id: str, event: dict[str, Any]) -> None:
    """Emite tokens ANALIZANDO para on_chat_model_stream (streaming visual)."""
    event_name: str = event.get("event", "")
    metadata: dict[str, Any] = event.get("metadata", {})
    nodo: str = metadata.get("langgraph_node", "")

    if event_name == "on_chat_model_stream":
        chunk = event.get("data", {}).get("chunk")
        if chunk is None:
            return
        token = ""
        if hasattr(chunk, "content") and isinstance(chunk.content, str):
            token = chunk.content
        elif isinstance(chunk, str):
            token = chunk

        if token:
            await ws_manager.broadcast(
                feature_id,
                build_evento(
                    tipo=TipoEventoWS.ANALIZANDO,
                    feature_id=feature_id,
                    payload={"nodo": nodo, "token": token},
                ),
            )


def lanzar_grafo_3(feature_id: str, proyecto_id: str = "") -> asyncio.Task:  # type: ignore[type-arg]
    """Lanza el Grafo 3 como tarea asyncio no bloqueante."""
    return asyncio.create_task(
        _ejecutar_grafo(feature_id=feature_id, proyecto_id=proyecto_id),
        name=f"grafo_3_{feature_id}",
    )


async def _continuar_desde_checkpoint(feature_id: str) -> None:
    """Reanuda el Grafo 3 desde el último checkpoint guardado (sin Command).

    Útil para reintentar la ejecución tras un error en un nodo, sin resetear
    el estado ni requerir un Command de HITL.
    """
    graph = get_graph()
    config = {"configurable": {"thread_id": feature_id}}

    log = logger.bind(feature_id=feature_id, grafo="grafo_3")
    start_time = time.monotonic()
    log.info("lanzador.CONTINUANDO_DESDE_CHECKPOINT")

    try:
        async for event in graph.astream_events(None, config, version="v2"):
            await _procesar_evento_langgraph(feature_id, event)

        total_s = time.monotonic() - start_time
        grafo_duracion_segundos.labels(grafo="grafo_3", resultado="continuado").observe(total_s)
        log.info("lanzador.CONTINUADO_COMPLETADO", total_elapsed_ms=round(total_s * 1000, 2))

    except Exception as exc:
        total_s = time.monotonic() - start_time
        grafo_duracion_segundos.labels(grafo="grafo_3", resultado="continuado_error").observe(total_s)
        log.error("lanzador.CONTINUADO_ERROR", error=str(exc), exc_info=True)
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                feature_id=feature_id,
                payload=payload_grafo_error(
                    nodo="lanzador.continuar",
                    error=str(exc),
                    reintentos=0,
                ),
            ),
        )


def continuar_grafo_3(feature_id: str) -> asyncio.Task:  # type: ignore[type-arg]
    """Retoma el Grafo 3 desde el último checkpoint guardado, como tarea no bloqueante."""
    return asyncio.create_task(
        _continuar_desde_checkpoint(feature_id=feature_id),
        name=f"grafo_3_continuar_{feature_id}",
    )


async def reanudar_grafo_3(
    feature_id: str,
    interrupt_id: str,
    respuesta: dict[str, Any],
) -> None:
    """Reanuda el Grafo 3 tras una respuesta HITL del PO."""
    from langgraph.types import Command

    graph = get_graph()
    config = {"configurable": {"thread_id": feature_id}}

    log = logger.bind(feature_id=feature_id, interrupt_id=interrupt_id, grafo="grafo_3")
    start_time = time.monotonic()
    log.info("lanzador.REANUDANDO", tipo_respuesta=respuesta.get("tipo"))

    try:
        async for event in graph.astream_events(
            Command(resume=respuesta),
            config,
            version="v2",
        ):
            await _procesar_evento_langgraph(feature_id, event)

        total_s = time.monotonic() - start_time
        grafo_duracion_segundos.labels(grafo="grafo_3", resultado="reanudado").observe(total_s)
        log.info("lanzador.REANUDADO_COMPLETADO", total_elapsed_ms=round(total_s * 1000, 2))

    except Exception as exc:
        total_s = time.monotonic() - start_time
        grafo_duracion_segundos.labels(grafo="grafo_3", resultado="reanudado_error").observe(total_s)
        log.error("lanzador.REANUDADO_ERROR", error=str(exc), exc_info=True)
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                feature_id=feature_id,
                payload=payload_grafo_error(
                    nodo="lanzador.reanudar",
                    error=str(exc),
                    reintentos=0,
                ),
            ),
        )
