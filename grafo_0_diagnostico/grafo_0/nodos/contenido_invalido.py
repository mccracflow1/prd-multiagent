"""Nodo 4: contenido_invalido — interrupt cuando el contenido no es una idea de software.

Incrementa intentos_contenido_invalido. La arista condicional maneja:
- Respuesta ABANDONO → terminar sin artefactos
- 3 intentos consecutivos → terminar sin artefactos
- CORRECCION → volver a validar_contenido
"""
from __future__ import annotations

from typing import Any

import structlog
from langgraph.types import interrupt

from grafo_0.estado import Grafo0Estado
from grafo_0.herramientas.mcp_interrupt import crear_interrupt
from grafo_0.transporte.evento_ws import (
    TipoEventoWS,
    build_evento,
    payload_contenido_invalido,
)
from grafo_0.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

_MAX_INTENTOS = 3


async def contenido_invalido(estado: Grafo0Estado) -> dict[str, Any]:
    """Nodo LangGraph: interrupt CONTENIDO_INVALIDO.

    Incrementa el contador de intentos e interrumpe esperando respuesta del PO.
    La arista condicional post-nodo evalúa la respuesta.
    """
    feature_id = estado["feature_id"]
    intentos = estado.get("intentos_contenido_invalido", 0) + 1

    log = logger.bind(
        feature_id=feature_id,
        grafo="grafo_0",
        nodo="contenido_invalido",
        fase="PRE_VALIDACION",
        intento=intentos,
    )
    log.info("contenido_invalido.INICIADO")

    motivo = (
        "El contenido ingresado no corresponde a una idea de desarrollo de software. "
        "Por favor, describe una funcionalidad, módulo o mejora que quieras construir."
    )
    ejemplo_esperado = (
        "Portal de autogestión de facturas — permitir al cliente descargar, "
        "disputar y pagar facturas desde la web."
    )
    intentos_restantes = max(0, _MAX_INTENTOS - intentos)

    # Crear interrupt en MCP
    try:
        interrupt_id = await crear_interrupt(
            feature_id=feature_id,
            tipo="CONTENIDO_INVALIDO",
            payload={
                "motivo": motivo,
                "ejemplo_esperado": ejemplo_esperado,
                "intento": intentos,
                "intentos_restantes": intentos_restantes,
            },
        )
    except Exception:
        interrupt_id = f"local-{feature_id}-{intentos}"

    # Emitir evento WebSocket
    evento = build_evento(
        tipo=TipoEventoWS.CONTENIDO_INVALIDO,
        feature_id=feature_id,
        payload=payload_contenido_invalido(
            interrupt_id=interrupt_id,
            motivo=motivo,
            ejemplo_esperado=ejemplo_esperado,
            intento=intentos,
            intentos_restantes=intentos_restantes,
        ),
    )
    await ws_manager.broadcast(feature_id, evento)

    log.info("contenido_invalido.COMPLETADO", interrupt_id=interrupt_id)

    # HITL interrupt — suspende el grafo hasta que llegue respuesta
    respuesta = interrupt({"tipo": "CONTENIDO_INVALIDO", "interrupt_id": interrupt_id})

    # La respuesta del PO llega aquí al reanudar
    return {
        "intentos_contenido_invalido": intentos,
        "_respuesta_contenido_invalido": respuesta,
    }


def routing_contenido_invalido(estado: Grafo0Estado) -> str:
    """Arista condicional post-contenido_invalido.

    Evalúa la respuesta del PO y el contador de intentos.
    """
    intentos = estado.get("intentos_contenido_invalido", 0)
    respuesta = estado.get("_respuesta_contenido_invalido", {})

    if not isinstance(respuesta, dict):
        respuesta = {}

    tipo_respuesta = respuesta.get("tipo", "")

    # Abandono explícito → terminar
    if tipo_respuesta == "ABANDONO":
        return "terminar_sin_artefactos"

    # Límite de intentos → terminar automáticamente
    if intentos >= _MAX_INTENTOS:
        return "terminar_sin_artefactos"

    # PO quiere reformular → volver a validar
    return "validar_contenido"
