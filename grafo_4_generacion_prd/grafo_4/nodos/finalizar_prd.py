"""finalizar_prd.py — Nodo final: cierra el PRD y actualiza el estado del sistema.

Acciones:
  1. Marca HUs seleccionadas como CON_PRD en MCP
  2. Persiste PRD como APROBADO en MCP
  3. Notifica al API Backend (PATCH /internal/features/{id}/prd-aprobado)
  4. Emite evento WS GRAFO_COMPLETADO
  5. Cierra conexiones WebSocket del PRD
"""
from __future__ import annotations

import structlog

from grafo_4.estado import Grafo4Estado
from grafo_4.herramientas.mcp_hu import marcar_hus_con_prd
from grafo_4.herramientas.mcp_prd import prd_actualizar
from grafo_4.observabilidad.metricas import grafo_duracion_segundos
from grafo_4.transporte.evento_ws import TipoEventoWS, build_evento, payload_grafo_completado
from grafo_4.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def finalizar_prd(estado: Grafo4Estado) -> dict:
    prd_id = estado["prd_id"]
    feature_id = estado["feature_id"]
    hu_ids = estado.get("hu_ids_seleccionadas", [])
    prd_markdown = estado.get("prd_markdown") or ""
    mapa_conflictos = estado.get("mapa_conflictos", {"detectados": [], "resueltos": []})

    log = logger.bind(prd_id=prd_id, feature_id=feature_id)
    log.info("nodo.finalizar_prd.inicio")

    # 1. Marcar HUs como CON_PRD
    try:
        await marcar_hus_con_prd(hu_ids)
        log.info("nodo.finalizar_prd.hus_marcadas", n=len(hu_ids))
    except Exception as exc:
        log.warning("nodo.finalizar_prd.hus_marcar.fallo", error=str(exc))

    # 2. Marcar PRD como APROBADO en MCP
    try:
        await prd_actualizar(
            prd_id=prd_id,
            contenido_markdown=prd_markdown,
            conflictos=mapa_conflictos,
            estado="APROBADO",
        )
        log.info("nodo.finalizar_prd.prd_aprobado_en_mcp")
    except Exception as exc:
        log.warning("nodo.finalizar_prd.prd_actualizar.fallo", error=str(exc))

    # 3. Notificar al API Backend
    try:
        from grafo_4.servicios.cliente_interno import notificar_prd_aprobado
        await notificar_prd_aprobado(feature_id=feature_id, prd_id=prd_id)
        log.info("nodo.finalizar_prd.api_notificado")
    except Exception as exc:
        log.warning("nodo.finalizar_prd.api_notificar.fallo", error=str(exc))

    # 4. Emitir GRAFO_COMPLETADO
    await ws_manager.broadcast(
        prd_id,
        build_evento(
            TipoEventoWS.GRAFO_COMPLETADO,
            prd_id,
            payload_grafo_completado(prd_id),
        ),
    )

    grafo_duracion_segundos.labels(grafo="grafo_4", resultado="exito").observe(0)

    # 5. Cerrar conexiones WebSocket
    await ws_manager.close_prd_connections(prd_id, code=1000)

    log.info("nodo.finalizar_prd.completado")
    return {"fase_actual": "COMPLETADO"}
