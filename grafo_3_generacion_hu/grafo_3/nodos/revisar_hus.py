"""revisar_hus.py — Interrupt HITL del Grafo 3: pausa esperando revisión del PO sobre las HUs.

El PO puede:
  - APROBAR_HUS         → señalizar_hu_aprobadas → END
  - SOLICITAR_ITERACION → ejecutar_workers_paralelo (nueva ronda con HUs marcadas EN_ITERACION)
"""
from __future__ import annotations

from typing import Any

import structlog
from langgraph.types import interrupt

from grafo_3.estado import Grafo3Estado
from grafo_3.herramientas.mcp_interrupt import marcar_procesado
from grafo_3.herramientas.mcp_hu import actualizar_hu
from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_3.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def revisar_hus(estado: Grafo3Estado) -> dict[str, Any]:
    """Nodo HITL: pausa el grafo esperando respuesta del PO sobre las HUs."""
    feature_id = estado["feature_id"]
    interrupt_id = estado.get("interrupt_id_hus") or ""
    log = logger.bind(feature_id=feature_id, interrupt_id=interrupt_id, nodo="revisar_hus")
    log.info("revisar_hus.ESPERANDO_RESPUESTA_PO")

    # Pausar el grafo
    respuesta: dict[str, Any] = interrupt(
        {
            "interrupt_id": interrupt_id,
            "feature_id": feature_id,
            "tipo": "HU_REVISION",
        }
    )

    # --- Reanudación ---
    log.info("revisar_hus.REANUDADO", tipo=respuesta.get("tipo"))

    tipo = respuesta.get("tipo", "")
    payload_resp = respuesta.get("payload", {})

    # Marcar interrupt como procesado (deduplicación FR-024)
    if interrupt_id:
        marcado = await marcar_procesado(interrupt_id)
        if not marcado:
            log.warning("revisar_hus.INTERRUPT_YA_PROCESADO", interrupt_id=interrupt_id)
            await ws_manager.broadcast(
                feature_id,
                build_evento(
                    tipo=TipoEventoWS.RESPUESTA_DUPLICADA_IGNORADA,
                    feature_id=feature_id,
                    payload={"interrupt_id": interrupt_id},
                ),
            )

    if tipo == "APROBAR_HUS":
        # PO aprobó todas las HUs
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.HU_APROBADAS,
                feature_id=feature_id,
                payload={"tipo": "APROBAR_HUS"},
            ),
        )
        return {
            "po_aprobo_hus": True,
            "po_solicito_iteracion": False,
            "interrupt_id_hus": None,
            "hus_en_iteracion": [],
            "comentarios_po": {},
        }

    elif tipo == "SOLICITAR_ITERACION":
        # PO marcó algunas HUs para iterar
        hus_iteracion: list[str] = payload_resp.get("hu_ids", [])
        comentarios: dict[str, str] = payload_resp.get("comentarios", {})

        # Marcar HUs como EN_ITERACION en MCP
        for hu_id in hus_iteracion:
            try:
                comentario = comentarios.get(hu_id, "")
                await actualizar_hu(
                    hu_id=hu_id,
                    estado="EN_ITERACION",
                    comentario_po=comentario if comentario else None,
                )
            except Exception as exc:
                log.warning("revisar_hus.MARCAR_EN_ITERACION_ERROR", hu_id=hu_id, error=str(exc))

        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.HU_EN_ITERACION,
                feature_id=feature_id,
                payload={
                    "hu_ids": hus_iteracion,
                    "n_hus_en_iteracion": len(hus_iteracion),
                },
            ),
        )
        return {
            "po_aprobo_hus": False,
            "po_solicito_iteracion": True,
            "interrupt_id_hus": None,
            "hus_en_iteracion": hus_iteracion,
            "comentarios_po": comentarios,
        }

    else:
        log.warning("revisar_hus.TIPO_DESCONOCIDO", tipo=tipo)
        return {
            "po_aprobo_hus": True,  # default: aprobar para no bloquear
            "po_solicito_iteracion": False,
            "interrupt_id_hus": None,
            "hus_en_iteracion": [],
            "comentarios_po": {},
        }


def routing_revisar_hus(estado: Grafo3Estado) -> str:
    """Arista condicional tras el interrupt HU_REVISION.

    - APROBAR_HUS         → señalizar_hu_aprobadas
    - SOLICITAR_ITERACION → ejecutar_workers_paralelo (nueva ronda)
    """
    if estado.get("po_solicito_iteracion"):
        return "ejecutar_workers_paralelo"
    return "señalizar_hu_aprobadas"
