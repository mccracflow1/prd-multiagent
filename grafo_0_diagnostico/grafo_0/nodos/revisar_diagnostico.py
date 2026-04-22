"""Nodo: revisar_diagnostico — HITL interrupt esperando respuesta del PO (Fase 0).

Spec: T028 (implementación completa)
     T024 (stub inicial — este archivo cumple ambos)

Comportamiento:
- Llama interrupt() con el interrupt_id del diagnóstico
- Lee la respuesta del PO al reanudar el grafo
- CONFIRMACION → diagnostico_confirmado = True → grafo avanza a Fase 1
- CORRECCION   → correcciones_diag poblado; si PO ajustó título/desc,
                 se actualiza titulo_idea_actualizado / descripcion_idea_actualizada
                 (FR-020) → grafo vuelve a aplicar_corr_diag
- ABANDONO     → fase_actual = "TERMINADO_SIN_ARTEFACTOS"
- Otros tipos  → ignorados con evento de recordatorio (FR-014)

La arista condicional que enruta post-nodo está en grafo.py (T032).
"""
from __future__ import annotations

from typing import Any

import structlog
from langgraph.types import interrupt

from grafo_0.estado import Grafo0Estado
from grafo_0.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_0.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

# Tipos de respuesta reconocidos
_TIPOS_VALIDOS = {"CORRECCION", "CONFIRMACION", "ABANDONO"}


async def revisar_diagnostico(estado: Grafo0Estado) -> dict[str, Any]:
    """Nodo LangGraph: HITL interrupt — espera respuesta del PO al diagnóstico."""
    feature_id = estado["feature_id"]
    interrupt_id = estado.get("interrupt_id_diag", "")

    log = logger.bind(
        feature_id=feature_id,
        grafo="grafo_0",
        nodo="revisar_diagnostico",
        fase="FASE_0",
        interrupt_id=interrupt_id,
    )
    log.info("revisar_diagnostico.INICIADO")

    # HITL: suspende el grafo hasta que el PO responda via POST /hitl/responder
    respuesta = interrupt({"interrupt_id": interrupt_id, "tipo": "DIAGNOSTICO_REVISION"})

    tipo_respuesta = ""
    payload_respuesta: dict[str, Any] = {}

    if isinstance(respuesta, dict):
        tipo_respuesta = respuesta.get("tipo", "")
        payload_respuesta = respuesta.get("payload", {})

    log.info("revisar_diagnostico.RESPUESTA_RECIBIDA", tipo=tipo_respuesta)

    # FR-014: ignorar mensajes no esperados con recordatorio
    if tipo_respuesta not in _TIPOS_VALIDOS:
        log.warning("revisar_diagnostico.tipo_no_reconocido", tipo=tipo_respuesta)
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.INTERRUPT_HITL,
                feature_id=feature_id,
                payload={
                    "interrupt_id": interrupt_id,
                    "tipo": "DIAGNOSTICO_REVISION",
                    "recordatorio": True,
                    "mensaje": "Responde con CORRECCION, CONFIRMACION o ABANDONO.",
                },
            ),
        )
        # Permanecer en el mismo nodo (el grafo hará loop)
        return {"diagnostico_confirmado": False}

    # ── ABANDONO ──────────────────────────────────────────────────────────────
    if tipo_respuesta == "ABANDONO":
        log.info("revisar_diagnostico.ABANDONO")
        return {"fase_actual": "TERMINADO_SIN_ARTEFACTOS", "diagnostico_confirmado": False}

    # ── CONFIRMACION ──────────────────────────────────────────────────────────
    if tipo_respuesta == "CONFIRMACION":
        log.info("revisar_diagnostico.CONFIRMADO")
        return {"diagnostico_confirmado": True}

    # ── CORRECCION ────────────────────────────────────────────────────────────
    correcciones = payload_respuesta.get("correcciones", "")
    titulo_nuevo: str | None = payload_respuesta.get("titulo_idea")
    desc_nueva: str | None = payload_respuesta.get("descripcion_idea")

    result: dict[str, Any] = {
        "correcciones_diag": correcciones,
        "diagnostico_confirmado": False,
    }

    # FR-020: si el PO corrigió los campos de la idea, propagarlos
    if titulo_nuevo:
        result["titulo_idea_actualizado"] = titulo_nuevo
    if desc_nueva:
        result["descripcion_idea_actualizada"] = desc_nueva

    log.info("revisar_diagnostico.CORRECCION_RECIBIDA", tiene_correcciones=bool(correcciones))
    return result


def routing_revisar_diagnostico(estado: Grafo0Estado) -> str:
    """Arista condicional post-revisar_diagnostico.

    - CONFIRMACION → elaborar_comprension (Fase 1)
    - ABANDONO     → terminar_sin_artefactos
    - CORRECCION   → aplicar_corr_diag
    """
    if estado.get("diagnostico_confirmado", False):
        return "elaborar_comprension"

    if estado.get("fase_actual") == "TERMINADO_SIN_ARTEFACTOS":
        return "terminar_sin_artefactos"

    return "aplicar_corr_diag"
