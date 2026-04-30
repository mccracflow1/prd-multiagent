"""persistir_contexto_tecnico.py — Nodo: acumula contexto de la ronda y lo persiste en MCP."""
from __future__ import annotations

import json
from typing import Any

import structlog

from grafo_2.estado import Grafo2Estado
from grafo_2.herramientas.mcp_contexto import upsert_contexto_tecnico

logger = structlog.get_logger(__name__)


async def persistir_contexto_tecnico(estado: Grafo2Estado) -> dict[str, Any]:
    """Nodo: fusiona los aportes de la ronda en el contexto acumulado y lo persiste."""
    feature_id = estado["feature_id"]
    ronda = estado.get("ronda_actual", 1)
    aportes_ronda = estado.get("aportes_ronda", [])
    contexto_previo = estado.get("contexto_acumulado", {})
    respuesta_lt = estado.get("respuesta_lt")

    log = logger.bind(feature_id=feature_id, ronda=ronda, nodo="persistir_contexto_tecnico")

    # Fusionar aportes de la ronda en el contexto acumulado
    nuevo_contexto = dict(contexto_previo)
    nuevo_contexto[f"ronda_{ronda}"] = {
        "aportes": aportes_ronda,
        "timestamp": _iso_now(),
    }

    # Si el LT respondió en la ronda anterior, incorporar su respuesta al contexto
    if respuesta_lt:
        payload_lt = respuesta_lt.get("payload", {})
        respuesta_texto = payload_lt.get("respuesta", "") or payload_lt.get("respuestas", "")
        preguntas_tanda = payload_lt.get("preguntas_tanda", [])
        items_confirmados = payload_lt.get("items_abiertos", [])

        if respuesta_texto or preguntas_tanda:
            nuevo_contexto[f"respuesta_lt_ronda_{ronda}"] = {
                "preguntas": preguntas_tanda,
                "respuesta": respuesta_texto,
                "itemsConfirmadosPorLT": items_confirmados,
            }
            # Lista de ítems confirmados — el Sub Crítico los cierra
            nuevo_contexto["itemsConfirmadosPorLT"] = items_confirmados

    log.info("persistir_contexto_tecnico.COMPLETADO", ronda=ronda, n_aportes=len(aportes_ronda))

    # Persistir en MCP (fallo graceful — no bloquea el loop)
    await upsert_contexto_tecnico(feature_id, nuevo_contexto)

    return {
        "contexto_acumulado": nuevo_contexto,
        "respuesta_lt": None,  # Reset — ya fue consumida
    }


def _iso_now() -> str:
    from datetime import UTC, datetime
    return datetime.now(tz=UTC).isoformat()
