"""Nodo: revisar_comprension — HITL interrupt esperando respuesta del PO (Fase 1).

Spec: T038

Comportamiento:
- Llama interrupt() con el interrupt_id de la comprensión
- Lee la respuesta del PO al reanudar el grafo
- APROBACION → comprension_aprobada = True → grafo avanza a señalizar_elicitando
- CORRECCION  → correcciones_comp poblado → grafo vuelve a aplicar_corr_comp
- ABANDONO    → fase_actual = "TERMINADO_SIN_ARTEFACTOS"
- Otros tipos → ignorados con evento de recordatorio (FR-014)

La arista condicional que enruta post-nodo está en grafo.py (T042).
"""
from __future__ import annotations

from typing import Any

import structlog
from langgraph.types import interrupt

from grafo_0.estado import Grafo0Estado
from grafo_0.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_0.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

# Tipos de respuesta reconocidos en Fase 1
_TIPOS_VALIDOS = {"CORRECCION", "APROBACION", "ABANDONO"}


async def revisar_comprension(estado: Grafo0Estado) -> dict[str, Any]:
    """Nodo LangGraph: HITL interrupt — espera respuesta del PO a la comprensión."""
    feature_id = estado["feature_id"]
    interrupt_id = estado.get("interrupt_id_comp", "")

    log = logger.bind(
        feature_id=feature_id,
        grafo="grafo_0",
        nodo="revisar_comprension",
        fase="FASE_1",
        interrupt_id=interrupt_id,
    )
    log.info("revisar_comprension.INICIADO")

    # HITL: suspende el grafo hasta que el PO responda via POST /hitl/responder
    respuesta = interrupt({"interrupt_id": interrupt_id, "tipo": "COMPRENSION_REVISION"})

    tipo_respuesta = ""
    payload_respuesta: dict[str, Any] = {}

    if isinstance(respuesta, dict):
        tipo_respuesta = respuesta.get("tipo", "")
        payload_respuesta = respuesta.get("payload", {})

    log.info("revisar_comprension.RESPUESTA_RECIBIDA", tipo=tipo_respuesta)

    # FR-014: ignorar tipos no reconocidos con recordatorio
    if tipo_respuesta not in _TIPOS_VALIDOS:
        log.warning("revisar_comprension.tipo_no_reconocido", tipo=tipo_respuesta)
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.INTERRUPT_HITL,
                feature_id=feature_id,
                payload={
                    "interrupt_id": interrupt_id,
                    "tipo": "COMPRENSION_REVISION",
                    "recordatorio": True,
                    "mensaje": "Responde con CORRECCION, APROBACION o ABANDONO.",
                },
            ),
        )
        # Permanecer en el mismo nodo (el grafo hará loop)
        return {"comprension_aprobada": False}

    # ── ABANDONO ──────────────────────────────────────────────────────────────
    if tipo_respuesta == "ABANDONO":
        log.info("revisar_comprension.ABANDONO")
        return {"fase_actual": "TERMINADO_SIN_ARTEFACTOS", "comprension_aprobada": False}

    # ── APROBACION ────────────────────────────────────────────────────────────
    if tipo_respuesta == "APROBACION":
        log.info("revisar_comprension.APROBADO")
        return {"comprension_aprobada": True}

    # ── CORRECCION ────────────────────────────────────────────────────────────
    correcciones = payload_respuesta.get("correcciones", "")
    log.info("revisar_comprension.CORRECCION_RECIBIDA", tiene_correcciones=bool(correcciones))
    return {
        "correcciones_comp": correcciones,
        "comprension_aprobada": False,
    }


def routing_revisar_comprension(estado: Grafo0Estado) -> str:
    """Arista condicional post-revisar_comprension.

    - APROBACION → señalizar_elicitando
    - ABANDONO   → terminar_sin_artefactos
    - CORRECCION → aplicar_corr_comp
    """
    if estado.get("comprension_aprobada", False):
        return "señalizar_elicitando"

    if estado.get("fase_actual") == "TERMINADO_SIN_ARTEFACTOS":
        return "terminar_sin_artefactos"

    return "aplicar_corr_comp"
