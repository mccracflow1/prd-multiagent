"""servicios/lanzador.py — Lanzador del Grafo 2."""
from __future__ import annotations

import asyncio
import time
from typing import Any

import structlog

from grafo_2.estado import estado_inicial
from grafo_2.observabilidad.metricas import grafo_duracion_segundos
from grafo_2.transporte.evento_ws import TipoEventoWS, build_evento, payload_grafo_error
from grafo_2.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

_compiled_graph: Any = None
_broadcast_buffer: dict[str, list[str]] = {}
_buffer_lock = asyncio.Lock()
_LAST_BROADCAST_TIME: dict[str, float] = {}
_MIN_BROADCAST_INTERVAL_MS = 150


def set_graph(compiled_graph: Any) -> None:
    global _compiled_graph
    _compiled_graph = compiled_graph


def get_graph() -> Any:
    if _compiled_graph is None:
        raise RuntimeError("Grafo 2 no inicializado. Llama a set_graph() desde el lifespan.")
    return _compiled_graph


async def _flush_buffer(feature_id: str) -> None:
    global _broadcast_buffer, _LAST_BROADCAST_TIME
    async with _buffer_lock:
        tokens = _broadcast_buffer.pop(feature_id, [])
        if tokens:
            combined_token = "".join(tokens)
            await ws_manager.broadcast(
                feature_id,
                build_evento(
                    tipo=TipoEventoWS.ANALIZANDO,
                    feature_id=feature_id,
                    payload={"token": combined_token, "count": len(tokens)},
                ),
            )
            _LAST_BROADCAST_TIME[feature_id] = time.monotonic()


async def _procesar_evento_langgraph(feature_id: str, event: dict[str, Any]) -> None:
    global _broadcast_buffer, _LAST_BROADCAST_TIME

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
            async with _buffer_lock:
                if feature_id not in _broadcast_buffer:
                    _broadcast_buffer[feature_id] = []
                _broadcast_buffer[feature_id].append(token)

            now = time.monotonic()
            last = _LAST_BROADCAST_TIME.get(feature_id, 0)
            elapsed_ms = (now - last) * 1000

            if elapsed_ms >= _MIN_BROADCAST_INTERVAL_MS:
                await _flush_buffer(feature_id)

    elif event_name in ("on_chain_end", "on_chain_start"):
        await _flush_buffer(feature_id)


async def _ejecutar_grafo(feature_id: str, proyecto_id: str = "") -> None:
    graph = get_graph()
    initial_state = estado_inicial(feature_id=feature_id, proyecto_id=proyecto_id)
    config = {"configurable": {"thread_id": feature_id}}

    log = logger.bind(feature_id=feature_id, grafo="grafo_2")
    start_time = time.monotonic()
    log.info("lanzador.INICIADO")

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.GRAFO_INICIADO,
            feature_id=feature_id,
            payload={"grafo": "GRAFO_2", "mensaje": "Iniciando definición técnica..."},
        ),
    )

    try:
        async for event in graph.astream_events(initial_state, config, version="v2"):
            await _procesar_evento_langgraph(feature_id, event)

        await _flush_buffer(feature_id)

        total_s = time.monotonic() - start_time
        grafo_duracion_segundos.labels(grafo="grafo_2", resultado="completado").observe(total_s)
        log.info("lanzador.COMPLETADO", elapsed_ms=round(total_s * 1000, 2))

    except Exception as exc:
        total_s = time.monotonic() - start_time
        grafo_duracion_segundos.labels(grafo="grafo_2", resultado="error").observe(total_s)
        log.error("lanzador.ERROR_NO_CONTROLADO", error=str(exc), exc_info=True)
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                feature_id=feature_id,
                payload=payload_grafo_error("lanzador", str(exc), 0),
            ),
        )


def lanzar_grafo_2(feature_id: str, proyecto_id: str = "") -> None:
    import threading
    logger.info("lanzador.HILO_INICIANDO", feature_id=feature_id)

    def _run():
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(_ejecutar_grafo(feature_id=feature_id, proyecto_id=proyecto_id))
        except Exception as exc:
            logger.error("lanzador.HILO_ERROR", feature_id=feature_id, error=str(exc), exc_info=True)

    t = threading.Thread(target=_run, daemon=False, name=f"grafo_2_{feature_id}")
    t.start()
    logger.info("lanzador.HILO_ARRANCADO", feature_id=feature_id)


async def reanudar_grafo_2(
    feature_id: str,
    interrupt_id: str,
    respuesta: dict[str, Any],
) -> None:
    """Reanuda el Grafo 2 tras una respuesta HITL del LT."""
    from langgraph.types import Command

    graph = get_graph()
    config = {"configurable": {"thread_id": feature_id}}

    log = logger.bind(feature_id=feature_id, interrupt_id=interrupt_id, grafo="grafo_2")
    start_time = time.monotonic()
    log.info("lanzador.REANUDANDO", tipo_respuesta=respuesta.get("tipo"))

    try:
        async for event in graph.astream_events(Command(resume=respuesta), config, version="v2"):
            await _procesar_evento_langgraph(feature_id, event)

        total_s = time.monotonic() - start_time
        grafo_duracion_segundos.labels(grafo="grafo_2", resultado="reanudado").observe(total_s)
        log.info("lanzador.REANUDADO_COMPLETADO", elapsed_ms=round(total_s * 1000, 2))

    except Exception as exc:
        total_s = time.monotonic() - start_time
        grafo_duracion_segundos.labels(grafo="grafo_2", resultado="reanudado_error").observe(total_s)
        log.error("lanzador.REANUDADO_ERROR", error=str(exc), exc_info=True)
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                feature_id=feature_id,
                payload=payload_grafo_error("lanzador.reanudar", str(exc), 0),
            ),
        )
