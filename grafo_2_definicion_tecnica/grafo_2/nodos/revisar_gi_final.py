"""revisar_gi_final.py — Interrupt HITL del Grafo 2: pausa esperando respuesta del LT.

El LT puede:
  - CONFIRMAR_CIERRE    → señalizar_gi_final_pendiente → END
  - SOLICITAR_AJUSTES   → consolidar_gi_final (re-consolidar con ajustes del LT)
  - RESPUESTA_TANDA     → ejecutar_workers_paralelo (reanuda loop con respuesta técnica del LT)

Este nodo maneja AMBOS tipos de interrupt:
  - TANDA_PREGUNTAS : durante el loop
  - GI_REVISION     : revisión del GI Final
"""
from __future__ import annotations

from typing import Any

import structlog
from langgraph.types import interrupt

from grafo_2.estado import Grafo2Estado
from grafo_2.herramientas.mcp_interrupt import marcar_procesado
from grafo_2.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_2.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def revisar_gi_final(estado: Grafo2Estado) -> dict[str, Any]:
    """Nodo HITL: pausa el grafo esperando respuesta del LT.

    Maneja dos flujos:
      1. Interrupt de TANDA_PREGUNTAS (durante el loop de definición técnica)
      2. Interrupt de GI_REVISION (revisión del GI Final consolidado)
    """
    feature_id = estado["feature_id"]
    # El interrupt activo puede ser de tanda o de revisión GI
    interrupt_id = estado.get("interrupt_id_revision") or estado.get("interrupt_id_tanda") or ""
    log = logger.bind(feature_id=feature_id, interrupt_id=interrupt_id, nodo="revisar_gi_final")
    log.info("revisar_gi_final.ESPERANDO_RESPUESTA_LT")

    # Pausar el grafo — LangGraph serializa el estado en PostgreSQL
    respuesta: dict[str, Any] = interrupt(
        {
            "interrupt_id": interrupt_id,
            "feature_id": feature_id,
            "tipo": "GI_REVISION" if estado.get("interrupt_id_revision") else "TANDA_PREGUNTAS",
        }
    )

    # --- Reanudación ---
    log.info("revisar_gi_final.REANUDADO", tipo=respuesta.get("tipo"))

    tipo = respuesta.get("tipo", "")
    payload_resp = respuesta.get("payload", {})

    # Marcar interrupt como procesado (deduplicación FR-024)
    if interrupt_id:
        marcado = await marcar_procesado(interrupt_id)
        if not marcado:
            log.warning("revisar_gi_final.INTERRUPT_YA_PROCESADO", interrupt_id=interrupt_id)

            await ws_manager.broadcast(
                feature_id,
                build_evento(
                    tipo=TipoEventoWS.RESPUESTA_DUPLICADA_IGNORADA,
                    feature_id=feature_id,
                    payload={"interrupt_id": interrupt_id},
                ),
            )

    if tipo == "RESPUESTA_TANDA":
        # LT respondió preguntas técnicas → continuar loop con su respuesta como contexto
        respuesta_texto = payload_resp.get("respuesta", "") or payload_resp.get("respuestas", "")
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.RESPUESTA_LT_RECIBIDA,
                feature_id=feature_id,
                payload={"tipo": "RESPUESTA_TANDA", "resumen": str(respuesta_texto)[:200]},
            ),
        )
        return {
            "respuesta_lt": respuesta,
            "interrupt_id_tanda": None,
            "interrupt_id_revision": None,
            "tanda_id": None,
            "lt_conforme": False,
            "lt_solicito_ajustes": False,
        }

    elif tipo == "CONFIRMAR_CIERRE":
        # LT confirmó el GI Final → señalizar GI_FINAL_PENDIENTE al API
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.CIERRE_CONFIRMADO,
                feature_id=feature_id,
                payload={"tipo": "CONFIRMAR_CIERRE"},
            ),
        )
        return {
            "respuesta_lt": respuesta,
            "interrupt_id_revision": None,
            "interrupt_id_tanda": None,
            "lt_conforme": True,
            "lt_solicito_ajustes": False,
        }

    elif tipo == "SOLICITAR_AJUSTES":
        # LT pide cambios al GI Final → re-consolidar con ajustes
        ajustes = payload_resp.get("ajustes", "")
        secciones = payload_resp.get("secciones", [])
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.AJUSTES_SOLICITADOS,
                feature_id=feature_id,
                payload={"ajustes": ajustes, "secciones": secciones},
            ),
        )
        return {
            "respuesta_lt": respuesta,
            "interrupt_id_revision": None,
            "interrupt_id_tanda": None,
            "lt_conforme": False,
            "lt_solicito_ajustes": True,
            "ajustes_lt": ajustes,
            "secciones_ajustadas": secciones,
        }

    else:
        log.warning("revisar_gi_final.TIPO_DESCONOCIDO", tipo=tipo)
        return {
            "respuesta_lt": respuesta,
            "interrupt_id_tanda": None,
            "interrupt_id_revision": None,
        }


def routing_revisar_gi_final(estado: Grafo2Estado) -> str:
    """Arista condicional tras el interrupt HITL del Grafo 2.

    - CONFIRMAR_CIERRE  → señalizar_gi_final_pendiente
    - SOLICITAR_AJUSTES → consolidar_gi_final (re-consolidar)
    - RESPUESTA_TANDA   → ejecutar_workers_paralelo (nueva ronda con respuesta LT)
    """
    if estado.get("lt_conforme"):
        return "señalizar_gi_final_pendiente"
    if estado.get("lt_solicito_ajustes"):
        return "consolidar_gi_final"
    return "ejecutar_workers_paralelo"
