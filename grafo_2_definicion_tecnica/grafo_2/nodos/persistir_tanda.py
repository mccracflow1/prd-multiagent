"""persistir_tanda.py — Nodo: persiste la tanda de preguntas técnicas y crea el interrupt al LT."""
from __future__ import annotations

from typing import Any

import structlog

from grafo_2.estado import Grafo2Estado
from grafo_2.herramientas.mcp_interrupt import crear_interrupt
from grafo_2.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_2.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def persistir_tanda(estado: Grafo2Estado) -> dict[str, Any]:
    """Nodo: crea el InterruptHITL TANDA_PREGUNTAS para el LT."""
    feature_id = estado["feature_id"]
    ronda = estado.get("ronda_actual", 1)
    items_abiertos = estado.get("items_abiertos", [])

    # Extraer preguntas del aporte del Sub Crítico
    aportes = estado.get("aportes_ronda", [])
    preguntas_lt: list[dict[str, Any]] = []
    for aporte in aportes:
        if isinstance(aporte, dict) and "sub_critico_preguntas_lt" in aporte:
            preguntas_lt = aporte.get("sub_critico_preguntas_lt") or []
            break

    log = logger.bind(feature_id=feature_id, ronda=ronda, nodo="persistir_tanda")
    log.info("persistir_tanda.INICIO", n_preguntas=len(preguntas_lt))

    interrupt_payload = {
        "ronda": ronda,
        "preguntas": preguntas_lt,
        "items_abiertos": items_abiertos,
        "tipo": "TANDA_PREGUNTAS",
        "mensaje_al_lt": (
            f"El Sub Crítico técnico requiere aclaraciones técnicas (ronda {ronda}). "
            "Por favor responda las preguntas para continuar la definición técnica."
        ),
    }

    interrupt_id = await crear_interrupt(
        feature_id=feature_id,
        tipo="TANDA_PREGUNTAS",
        payload=interrupt_payload,
    )

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.INTERRUPT_HITL,
            feature_id=feature_id,
            payload={
                "interrupt_id": interrupt_id,
                "tipo": "TANDA_PREGUNTAS",
                "ronda": ronda,
                "preguntas": preguntas_lt,
                "items_abiertos": items_abiertos,
            },
        ),
    )

    log.info("persistir_tanda.COMPLETADO", interrupt_id=interrupt_id)

    return {
        "interrupt_id_tanda": interrupt_id,
        "tanda_id": interrupt_id,
    }
