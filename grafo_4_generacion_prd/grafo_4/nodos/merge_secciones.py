"""merge_secciones.py — Fusiona las secciones nuevas en el estado secciones_prd.

Toma los campos temporales _secciones_nuevas y _mapa_conflictos_crudo
y los integra en el estado permanente.
"""
from __future__ import annotations

import structlog

from grafo_4.estado import Grafo4Estado
from grafo_4.transporte.evento_ws import TipoEventoWS, build_evento, payload_conflictos
from grafo_4.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def merge_secciones(estado: Grafo4Estado) -> dict:
    prd_id = estado["prd_id"]
    secciones_actuales = dict(estado.get("secciones_prd", {}))
    secciones_nuevas: dict[str, str] = estado.get("_secciones_nuevas", {})  # type: ignore[assignment]
    mapa_crudo: dict = estado.get("_mapa_conflictos_crudo", {"detectados": [], "resueltos": []})  # type: ignore[assignment]

    log = logger.bind(prd_id=prd_id)

    # Fusionar: las secciones nuevas sobreescriben las existentes del mismo worker
    secciones_actuales.update(secciones_nuevas)

    # Fusionar mapa de conflictos:
    # - Preservar resueltos anteriores
    # - Añadir detectados nuevos (evitar duplicados por ID)
    mapa_anterior = estado.get("mapa_conflictos", {"detectados": [], "resueltos": []})
    resueltos_anteriores = mapa_anterior.get("resueltos", [])
    detectados_anteriores = mapa_anterior.get("detectados", [])
    detectados_anteriores_ids = {c.get("id") for c in detectados_anteriores}

    detectados_nuevos = [
        c for c in mapa_crudo.get("detectados", [])
        if c.get("id") not in detectados_anteriores_ids
    ]
    detectados_fusionados = detectados_anteriores + detectados_nuevos
    mapa_fusionado = {"detectados": detectados_fusionados, "resueltos": resueltos_anteriores}

    # Emitir evento si hay conflictos nuevos
    if detectados_nuevos:
        await ws_manager.broadcast(
            prd_id,
            build_evento(
                TipoEventoWS.CONFLICTOS_DETECTADOS,
                prd_id,
                payload_conflictos(
                    detectados_fusionados,
                    resueltos_anteriores,
                ),
            ),
        )

    log.info(
        "nodo.merge_secciones.completado",
        n_secciones=len(secciones_actuales),
        n_conflictos_total=len(detectados_fusionados),
        n_conflictos_nuevos=len(detectados_nuevos),
    )

    return {
        "secciones_prd": secciones_actuales,
        "mapa_conflictos": mapa_fusionado,
        # Limpiar campos temporales
        "_secciones_nuevas": {},
        "_mapa_conflictos_crudo": {},
    }
