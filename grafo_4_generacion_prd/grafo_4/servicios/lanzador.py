"""servicios/lanzador.py — Lanzador del Grafo 4 (patrón idéntico al Grafo 3)."""
from __future__ import annotations

import asyncio
import time
import uuid
from typing import Any

import structlog

from grafo_4.estado import estado_inicial
from grafo_4.observabilidad.metricas import grafo_duracion_segundos
from grafo_4.transporte.evento_ws import TipoEventoWS, build_evento, payload_grafo_error
from grafo_4.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

_compiled_graph: Any = None


def set_graph(compiled_graph: Any) -> None:
    global _compiled_graph
    _compiled_graph = compiled_graph


def get_graph() -> Any:
    if _compiled_graph is None:
        raise RuntimeError(
            "Grafo 4 no inicializado. Llama a set_graph() desde el lifespan de la app."
        )
    return _compiled_graph


# ─────────────────────────────────────────────────────────────────────────────
# Ejecución principal
# ─────────────────────────────────────────────────────────────────────────────

async def _ejecutar_grafo(
    prd_id: str,
    feature_id: str,
    hu_ids: list[str],
    proyecto_id: str = "",
) -> None:
    """Corre el grafo via astream_events y emite EventoWS por cada evento relevante."""
    graph = get_graph()
    initial_state = estado_inicial(
        prd_id=prd_id,
        feature_id=feature_id,
        hu_ids=hu_ids,
        proyecto_id=proyecto_id,
    )
    config = {"configurable": {"thread_id": prd_id}}

    log = logger.bind(prd_id=prd_id, feature_id=feature_id, grafo="grafo_4")
    start_time = time.monotonic()
    log.info("lanzador.INICIADO")

    await ws_manager.broadcast(
        prd_id,
        build_evento(
            tipo=TipoEventoWS.GRAFO_INICIADO,
            prd_id=prd_id,
            payload={
                "grafo": "GRAFO_4",
                "mensaje": "Iniciando generación de PRD...",
                "feature_id": feature_id,
            },
        ),
    )

    try:
        async for event in graph.astream_events(initial_state, config, version="v2"):
            await _procesar_evento_langgraph(prd_id, event)

        total_s = time.monotonic() - start_time
        grafo_duracion_segundos.labels(grafo="grafo_4", resultado="completado").observe(total_s)
        log.info("lanzador.COMPLETADO", total_elapsed_ms=round(total_s * 1000, 2))

    except Exception as exc:
        total_s = time.monotonic() - start_time
        grafo_duracion_segundos.labels(grafo="grafo_4", resultado="error").observe(total_s)
        log.error("lanzador.ERROR_NO_CONTROLADO", error=str(exc), exc_info=True)
        await ws_manager.broadcast(
            prd_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                prd_id=prd_id,
                payload=payload_grafo_error(
                    nodo="lanzador",
                    error=str(exc),
                ),
            ),
        )


async def _procesar_evento_langgraph(prd_id: str, event: dict[str, Any]) -> None:
    """No-op: token streaming no se usa en Grafo 4 (workers no exponen tokens por WS)."""
    pass


def lanzar_prd(
    feature_id: str,
    hu_ids: list[str],
    proyecto_id: str = "",
    prd_id: str | None = None,
) -> tuple[str, asyncio.Task]:  # type: ignore[type-arg]
    """Genera un prd_id único y lanza el Grafo 4 como tarea asyncio no bloqueante.

    Returns:
        (prd_id, task) — el caller usa prd_id para la respuesta 202.
    """
    resolved_prd_id = prd_id or str(uuid.uuid4())
    task = asyncio.create_task(
        _ejecutar_grafo(
            prd_id=resolved_prd_id,
            feature_id=feature_id,
            hu_ids=hu_ids,
            proyecto_id=proyecto_id,
        ),
        name=f"grafo_4_{resolved_prd_id}",
    )
    return resolved_prd_id, task


# ─────────────────────────────────────────────────────────────────────────────
# Continuar desde checkpoint (sin Command — reintento tras error de nodo)
# ─────────────────────────────────────────────────────────────────────────────

async def _continuar_desde_checkpoint(prd_id: str) -> None:
    graph = get_graph()
    config = {"configurable": {"thread_id": prd_id}}

    log = logger.bind(prd_id=prd_id, grafo="grafo_4")
    start_time = time.monotonic()
    log.info("lanzador.CONTINUANDO_DESDE_CHECKPOINT")

    try:
        async for event in graph.astream_events(None, config, version="v2"):
            await _procesar_evento_langgraph(prd_id, event)

        total_s = time.monotonic() - start_time
        grafo_duracion_segundos.labels(grafo="grafo_4", resultado="continuado").observe(total_s)
        log.info("lanzador.CONTINUADO_COMPLETADO", total_elapsed_ms=round(total_s * 1000, 2))

    except Exception as exc:
        total_s = time.monotonic() - start_time
        grafo_duracion_segundos.labels(grafo="grafo_4", resultado="continuado_error").observe(total_s)
        log.error("lanzador.CONTINUADO_ERROR", error=str(exc), exc_info=True)
        await ws_manager.broadcast(
            prd_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                prd_id=prd_id,
                payload=payload_grafo_error("lanzador.continuar", str(exc)),
            ),
        )


def continuar_prd(prd_id: str) -> asyncio.Task:  # type: ignore[type-arg]
    """Retoma el Grafo 4 desde el último checkpoint, sin resetear el estado."""
    return asyncio.create_task(
        _continuar_desde_checkpoint(prd_id=prd_id),
        name=f"grafo_4_continuar_{prd_id}",
    )


# ─────────────────────────────────────────────────────────────────────────────
# Reanudar tras HITL
# ─────────────────────────────────────────────────────────────────────────────

async def reanudar_prd(
    prd_id: str,
    interrupt_id: str,
    respuesta: dict[str, Any],
) -> None:
    """Reanuda el Grafo 4 tras una respuesta HITL del LT."""
    from langgraph.types import Command

    graph = get_graph()
    config = {"configurable": {"thread_id": prd_id}}

    log = logger.bind(prd_id=prd_id, interrupt_id=interrupt_id, grafo="grafo_4")
    start_time = time.monotonic()
    log.info("lanzador.REANUDANDO", tipo_respuesta=respuesta.get("tipo"))

    try:
        async for event in graph.astream_events(
            Command(resume=respuesta),
            config,
            version="v2",
        ):
            await _procesar_evento_langgraph(prd_id, event)

        total_s = time.monotonic() - start_time
        grafo_duracion_segundos.labels(grafo="grafo_4", resultado="reanudado").observe(total_s)
        log.info("lanzador.REANUDADO_COMPLETADO", total_elapsed_ms=round(total_s * 1000, 2))

    except Exception as exc:
        total_s = time.monotonic() - start_time
        grafo_duracion_segundos.labels(grafo="grafo_4", resultado="reanudado_error").observe(total_s)
        log.error("lanzador.REANUDADO_ERROR", error=str(exc), exc_info=True)
        await ws_manager.broadcast(
            prd_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                prd_id=prd_id,
                payload=payload_grafo_error("lanzador.reanudar", str(exc)),
            ),
        )
