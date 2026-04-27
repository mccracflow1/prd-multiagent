"""leer_contexto_inicial.py — Lee SE_DIAG, SE_COMP desde MCP y crea sesión de elicitación.

Nodo 1 del Grafo 1. Se ejecuta una sola vez al inicio.
- Lee SE_DIAG + SE_COMP desde MCP (producidos por Grafo 0)
- Crea la sesión de elicitación en MCP
- Si SE_DIAG o SE_COMP no existen, emite SSE de error y termina
"""
from __future__ import annotations

import structlog

from grafo_1.estado import Grafo1Estado
from grafo_1.herramientas.mcp_contexto import leer_se_comp, leer_se_diag
from grafo_1.herramientas.mcp_sesion import crear_sesion_elicitacion
from grafo_1.transporte.evento_ws import TipoEventoWS, build_evento, payload_grafo_error
from grafo_1.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def leer_contexto_inicial(estado: Grafo1Estado) -> dict:  # type: ignore[type-arg]
    """Nodo 1: carga el contexto base del Grafo 0 y abre la sesión de elicitación."""
    feature_id = estado.get("feature_id") or ""  # type: ignore[union-attr]
    if not feature_id:
        logger.error("leer_contexto_inicial.FEATURE_ID_FALTANTE", estado_keys=list(estado.keys()))
        return {"fase_actual": "ERROR", "error_mensaje": "feature_id no encontrado en el estado del grafo."}
    log = logger.bind(feature_id=feature_id, nodo="leer_contexto_inicial")
    log.info("leer_contexto_inicial.INICIO")

    # Emitir ANALIZANDO al portal
    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload={"nodo": "leer_contexto_inicial", "mensaje": "Cargando contexto del diagnóstico..."},
        ),
    )

    try:
        # Leer SE_DIAG y SE_COMP del Grafo 0
        se_diag, se_comp = await _leer_artefactos_grafo0(feature_id, log)

        if se_diag is None or se_comp is None:
            missing = "SE_DIAG" if se_diag is None else "SE_COMP"
            log.error("leer_contexto_inicial.ARTEFACTO_FALTANTE", faltante=missing)
            await ws_manager.broadcast(
                feature_id,
                build_evento(
                    tipo=TipoEventoWS.GRAFO_ERROR,
                    feature_id=feature_id,
                    payload=payload_grafo_error(
                        nodo="leer_contexto_inicial",
                        error=f"Artefacto {missing} no encontrado en MCP. El Grafo 0 debe completarse primero.",
                        reintentos=0,
                    ),
                ),
            )
            return {
                "se_diag": se_diag,
                "se_comp": se_comp,
                "fase_actual": "ERROR",
                "error_mensaje": f"Artefacto {missing} no encontrado en MCP.",
            }

        # Crear sesión de elicitación en MCP
        sesion_id = await crear_sesion_elicitacion(feature_id)

        log.info(
            "leer_contexto_inicial.COMPLETADO",
            sesion_id=sesion_id,
            tiene_se_diag=se_diag is not None,
            tiene_se_comp=se_comp is not None,
        )

        return {
            "se_diag": se_diag,
            "se_comp": se_comp,
            "sesion_id": sesion_id,
            "fase_actual": "INICIANDO",
        }

    except Exception as exc:
        log.error("leer_contexto_inicial.ERROR", error=str(exc), exc_info=True)
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                feature_id=feature_id,
                payload=payload_grafo_error(
                    nodo="leer_contexto_inicial",
                    error=str(exc),
                    reintentos=3,
                ),
            ),
        )
        return {
            "fase_actual": "ERROR",
            "error_mensaje": str(exc),
        }


async def _leer_artefactos_grafo0(feature_id: str, log: structlog.stdlib.BoundLogger) -> tuple:  # type: ignore[type-arg]
    """Lee SE_DIAG y SE_COMP en paralelo desde MCP."""
    import asyncio

    se_diag_task = asyncio.create_task(leer_se_diag(feature_id))
    se_comp_task = asyncio.create_task(leer_se_comp(feature_id))

    se_diag = await se_diag_task
    se_comp = await se_comp_task

    return se_diag, se_comp
