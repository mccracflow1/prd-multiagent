"""revisar_elicitacion.py — Interrupt HITL: pausa el grafo esperando respuesta del PO.

Nodo de interrupt LangGraph. Ejecuta langgraph.types.interrupt() para pausar.
Al reanudar via Command(resume=...) recibe la respuesta del PO y la incorpora al estado.

Tipos de respuesta esperados:
  - RESPUESTA_TANDA: PO respondió preguntas del Sub Crítico → vuelve al loop
  - CONFIRMAR_CIERRE: PO confirmó cierre del GI Borrador → grafo termina
  - SOLICITAR_AJUSTES: PO pide cambios al GI Borrador → vuelve a consolidar_gi
"""
from __future__ import annotations

from typing import Any

import structlog
from langgraph.types import interrupt

from grafo_1.estado import Grafo1Estado
from grafo_1.herramientas.mcp_interrupt import marcar_procesado
from grafo_1.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_1.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def revisar_elicitacion(estado: Grafo1Estado) -> dict[str, Any]:
    """Nodo HITL: pausa el grafo y procesa la respuesta del PO al reanudar.

    LangGraph llama interrupt() para serializar el estado en PostgreSQL y pausar.
    Cuando el PO responde via POST /hitl/responder, el router llama
    LangGraph.ainvoke(Command(resume=respuesta), config) para reanudar.
    """
    feature_id = estado["feature_id"]
    interrupt_id = estado.get("interrupt_id_tanda", "")
    log = logger.bind(feature_id=feature_id, interrupt_id=interrupt_id, nodo="revisar_elicitacion")

    log.info("revisar_elicitacion.ESPERANDO_RESPUESTA_PO")

    # Pausar el grafo — LangGraph serializa el estado en PostgreSQL
    respuesta: dict[str, Any] = interrupt(
        {
            "interrupt_id": interrupt_id,
            "feature_id": feature_id,
            "tipo": "TANDA_PREGUNTAS",
        }
    )

    # --- Reanudación: la ejecución continúa aquí cuando el PO responde ---
    log.info("revisar_elicitacion.REANUDADO", tipo=respuesta.get("tipo"))

    tipo = respuesta.get("tipo", "")
    payload_resp = respuesta.get("payload", {})

    # Marcar interrupt como procesado (deduplicación FR-024)
    if interrupt_id:
        marcado = await marcar_procesado(interrupt_id)
        if not marcado:
            log.warning("revisar_elicitacion.INTERRUPT_YA_PROCESADO", interrupt_id=interrupt_id)

    if tipo == "RESPUESTA_TANDA":
        # PO respondió preguntas — el frontend envía payload.respuesta (string)
        respuesta_texto = payload_resp.get("respuesta", "") or payload_resp.get("respuestas", "")
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.RESPUESTA_PO_RECIBIDA,
                feature_id=feature_id,
                payload={"tipo": "RESPUESTA_TANDA", "resumen": str(respuesta_texto)[:120]},
            ),
        )
        return {
            "respuesta_po": respuesta,
            "interrupt_id_tanda": None,
            "tanda_id": None,
            "po_confirmo_cierre": False,
            "po_solicito_ajustes": False,
        }

    elif tipo == "CONFIRMAR_CIERRE":
        # PO confirmó cierre del GI Borrador
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.CIERRE_CONFIRMADO,
                feature_id=feature_id,
                payload={"tipo": "CONFIRMAR_CIERRE"},
            ),
        )
        return {
            "respuesta_po": respuesta,
            "interrupt_id_tanda": None,
            "po_confirmo_cierre": True,
            "po_solicito_ajustes": False,
        }

    elif tipo == "SOLICITAR_AJUSTES":
        # PO pide cambios al GI Borrador
        ajustes = payload_resp.get("ajustes", "")
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.AJUSTES_SOLICITADOS,
                feature_id=feature_id,
                payload={"tipo": "SOLICITAR_AJUSTES", "ajustes": ajustes},
            ),
        )
        return {
            "respuesta_po": respuesta,
            "interrupt_id_tanda": None,
            "po_confirmo_cierre": False,
            "po_solicito_ajustes": True,
            "ajustes_po": ajustes,
        }

    else:
        log.warning("revisar_elicitacion.TIPO_DESCONOCIDO", tipo=tipo)
        return {
            "respuesta_po": respuesta,
            "interrupt_id_tanda": None,
        }


def routing_revisar_elicitacion(estado: Grafo1Estado) -> str:
    """Arista condicional tras el interrupt HITL.

    - CONFIRMAR_CIERRE → señalizar_completado
    - SOLICITAR_AJUSTES → consolidar_gi (re-consolidar con ajustes)
    - RESPUESTA_TANDA   → ejecutar_workers_paralelo (nueva ronda con respuesta PO como contexto)
    """
    if estado.get("po_confirmo_cierre"):
        return "señalizar_completado"
    if estado.get("po_solicito_ajustes"):
        return "consolidar_gi"
    return "ejecutar_workers_paralelo"
