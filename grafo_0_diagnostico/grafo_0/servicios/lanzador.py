"""Lanzador del Grafo 0 — ejecuta el grafo en background y emite eventos WS.

Spec: T023
- lanzar_grafo_0(feature_id): crea asyncio.Task no bloqueante
- _ejecutar_grafo: corre graph.astream_events(version="v2")
- Mapea LangGraph events a EventoWS y emite via ws_manager.broadcast
- Captura excepciones globales y emite GRAFO_ERROR

T048: SC-004 latency logging
- Registra start_time al inicio de _ejecutar_grafo
- Logs elapsed_ms por cada broadcast de evento (debe ser < 2000ms)
- Logs total_elapsed_ms al completar

Singleton del grafo compilado gestionado aquí (set_graph / get_graph).
El lifespan de app.py llama set_graph() al arrancar.
"""
from __future__ import annotations

import asyncio
import time
from typing import Any

import structlog

from grafo_0.estado import estado_inicial
from grafo_0.observabilidad.metricas import grafo_duracion_segundos
from grafo_0.transporte.evento_ws import (
    TipoEventoWS,
    build_evento,
    payload_analizando,
    payload_grafo_error,
    payload_grafo_iniciado,
)
from grafo_0.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

# ---------------------------------------------------------------------------
# Singleton del grafo compilado
# ---------------------------------------------------------------------------

_compiled_graph: Any = None


def set_graph(compiled_graph: Any) -> None:
    """Registra el grafo compilado. Llamado por el lifespan de app.py."""
    global _compiled_graph
    _compiled_graph = compiled_graph


def get_graph() -> Any:
    """Retorna el grafo compilado o lanza RuntimeError si no fue inicializado."""
    if _compiled_graph is None:
        raise RuntimeError(
            "Grafo no inicializado. Llama a set_graph() desde el lifespan de la app."
        )
    return _compiled_graph


# ---------------------------------------------------------------------------
# Ejecución en background
# ---------------------------------------------------------------------------


async def _ejecutar_grafo(
    feature_id: str,
    titulo_idea: str = "",
    descripcion_idea: str = "",
    proyecto_id: str = "",
    lt_responsable_id: str = "",
) -> None:
    """Corre el grafo via astream_events y emite EventoWS por cada evento relevante.

    Captura cualquier excepción no controlada y emite GRAFO_ERROR.
    Registra latencia de emisión de eventos (SC-004: < 2s).
    """
    graph = get_graph()
    initial_state = estado_inicial(
        feature_id=feature_id,
        titulo_idea=titulo_idea,
        descripcion_idea=descripcion_idea,
        proyecto_id=proyecto_id,
        lt_responsable_id=lt_responsable_id,
    )
    config = {"configurable": {"thread_id": feature_id}}

    log = logger.bind(feature_id=feature_id, grafo="grafo_0")
    start_time = time.monotonic()
    log.info("lanzador.INICIADO")

    # Emitir GRAFO_INICIADO antes de arrancar el stream
    t0 = time.monotonic()
    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.GRAFO_INICIADO,
            feature_id=feature_id,
            payload=payload_grafo_iniciado(fase="PRE_VALIDACION"),
        ),
    )
    log.debug("lanzador.evento_emitido", tipo="GRAFO_INICIADO", elapsed_ms=round((time.monotonic() - t0) * 1000, 2))

    try:
        async for event in graph.astream_events(initial_state, config, version="v2"):
            await _procesar_evento_langgraph(feature_id, event, start_time)

        total_s = time.monotonic() - start_time
        total_ms = round(total_s * 1000, 2)
        grafo_duracion_segundos.labels(grafo="grafo_0", resultado="completado").observe(total_s)
        log.info("lanzador.COMPLETADO", total_elapsed_ms=total_ms)

    except Exception as exc:
        total_s = time.monotonic() - start_time
        total_ms = round(total_s * 1000, 2)
        grafo_duracion_segundos.labels(grafo="grafo_0", resultado="error").observe(total_s)
        log.error("lanzador.ERROR_NO_CONTROLADO", error=str(exc), total_elapsed_ms=total_ms, exc_info=True)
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


async def _procesar_evento_langgraph(feature_id: str, event: dict[str, Any], start_time: float | None = None) -> None:
    """Mapea un evento LangGraph (astream_events v2) a un EventoWS."""
    event_name: str = event.get("event", "")
    metadata: dict[str, Any] = event.get("metadata", {})
    nodo: str = metadata.get("langgraph_node", "")

    # Tokens LLM en streaming → ANALIZANDO
    if event_name == "on_chat_model_stream":
        chunk = event.get("data", {}).get("chunk")
        if chunk is not None:
            token = ""
            # langchain_core AIMessageChunk
            if hasattr(chunk, "content") and isinstance(chunk.content, str):
                token = chunk.content
            elif isinstance(chunk, str):
                token = chunk

            if token:
                t0 = time.monotonic()
                await ws_manager.broadcast(
                    feature_id,
                    build_evento(
                        tipo=TipoEventoWS.ANALIZANDO,
                        feature_id=feature_id,
                        payload=payload_analizando(nodo=nodo, token=token),
                    ),
                )
                elapsed_ms = round((time.monotonic() - t0) * 1000, 2)
                # SC-004: WS latency from event emission to broadcast completion < 2000ms
                if elapsed_ms > 2000:
                    logger.warning(
                        "lanzador.SC004_LATENCIA_EXCEDIDA",
                        feature_id=feature_id,
                        tipo="ANALIZANDO",
                        elapsed_ms=elapsed_ms,
                    )
                else:
                    logger.debug(
                        "lanzador.evento_emitido",
                        feature_id=feature_id,
                        tipo="ANALIZANDO",
                        elapsed_ms=elapsed_ms,
                        run_elapsed_ms=round((time.monotonic() - start_time) * 1000, 2) if start_time else None,
                    )


def lanzar_grafo_0(
    feature_id: str,
    titulo_idea: str = "",
    descripcion_idea: str = "",
    proyecto_id: str = "",
    lt_responsable_id: str = "",
) -> asyncio.Task:  # type: ignore[type-arg]
    """Lanza la ejecución del Grafo 0 como tarea asyncio no bloqueante.

    Args:
        feature_id: UUID de la feature (también es el thread_id del checkpointer).
        titulo_idea: Título de la idea de software ingresada por el PO.
        descripcion_idea: Descripción de la idea de software.
        proyecto_id: UUID del proyecto al que pertenece la feature.
        lt_responsable_id: UUID del Líder Técnico responsable.

    Returns:
        asyncio.Task en ejecución.
    """
    return asyncio.create_task(
        _ejecutar_grafo(
            feature_id=feature_id,
            titulo_idea=titulo_idea,
            descripcion_idea=descripcion_idea,
            proyecto_id=proyecto_id,
            lt_responsable_id=lt_responsable_id,
        ),
        name=f"grafo_0_{feature_id}",
    )


async def reanudar_grafo_0(
    feature_id: str,
    interrupt_id: str,
    respuesta: dict[str, Any],
) -> None:
    """Reanuda el grafo tras una respuesta HITL del PO.

    Llamado por el router HITL (T031) después de marcar el interrupt como procesado.

    Args:
        feature_id: UUID de la feature (= thread_id del checkpointer).
        interrupt_id: UUID del interrupt que se está respondiendo.
        respuesta: dict con {tipo, payload} proveniente de RespuestaHITLRequest.
    """
    from langgraph.types import Command

    graph = get_graph()
    config = {"configurable": {"thread_id": feature_id}}

    log = logger.bind(
        feature_id=feature_id,
        interrupt_id=interrupt_id,
        grafo="grafo_0",
    )
    start_time = time.monotonic()
    log.info("lanzador.REANUDANDO", tipo_respuesta=respuesta.get("tipo"))

    try:
        async for event in graph.astream_events(
            Command(resume=respuesta),
            config,
            version="v2",
        ):
            await _procesar_evento_langgraph(feature_id, event, start_time)

        total_s = time.monotonic() - start_time
        total_ms = round(total_s * 1000, 2)
        grafo_duracion_segundos.labels(grafo="grafo_0", resultado="reanudado").observe(total_s)
        log.info("lanzador.REANUDADO_COMPLETADO", total_elapsed_ms=total_ms)

    except Exception as exc:
        total_s = time.monotonic() - start_time
        total_ms = round(total_s * 1000, 2)
        grafo_duracion_segundos.labels(grafo="grafo_0", resultado="reanudado_error").observe(total_s)
        log.error("lanzador.REANUDADO_ERROR", error=str(exc), total_elapsed_ms=total_ms, exc_info=True)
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

