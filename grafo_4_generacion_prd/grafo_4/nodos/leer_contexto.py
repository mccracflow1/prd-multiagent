"""leer_contexto.py — Nodo inicial: carga todo el contexto necesario para la generación del PRD.

Acciones:
  1. Crear entrada PRD en MCP (estado GENERANDO)
  2. Leer HUs seleccionadas + todas las HUs del feature
  3. Leer GI Borrador (Grafo 1 — contexto de negocio original)
  4. Leer GI Final (Grafo 2 — arquitectura técnica aprobada)
  5. Leer Plan de Desarrollo (Grafo 3 — componentes + HU breakdown)
  6. Leer ADRs (GLOBAL + PROYECTO + FEATURE)
  7. Leer PRDs existentes del feature (para Sub Consistencia)
  8. Emitir evento WS LEYENDO_CONTEXTO
"""
from __future__ import annotations

import asyncio

import structlog

from grafo_4.estado import Grafo4Estado
from grafo_4.herramientas.mcp_adr import leer_adrs
from grafo_4.herramientas.mcp_gi import leer_gi_borrador, leer_gi_final
from grafo_4.herramientas.mcp_hu import leer_hus_por_feature, leer_hus_por_ids
from grafo_4.herramientas.mcp_plan import leer_plan
from grafo_4.herramientas.mcp_prd import prd_crear, prd_leer_por_feature
from grafo_4.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_4.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def leer_contexto(estado: Grafo4Estado) -> dict:
    prd_id = estado["prd_id"]
    feature_id = estado["feature_id"]
    proyecto_id = estado["proyecto_id"]
    hu_ids = estado["hu_ids_seleccionadas"]

    log = logger.bind(prd_id=prd_id, feature_id=feature_id)
    log.info("nodo.leer_contexto.inicio")

    # Emitir evento WS
    await ws_manager.broadcast(
        prd_id,
        build_evento(
            TipoEventoWS.LEYENDO_CONTEXTO,
            prd_id,
            {"mensaje": "Cargando contexto del feature..."},
        ),
    )

    # 1. Crear PRD en MCP
    try:
        titulo = f"PRD — Feature {feature_id[:8]}"
        await prd_crear(
            prd_id=prd_id,
            feature_id=feature_id,
            hu_ids=hu_ids,
            titulo=titulo,
        )
        log.info("nodo.leer_contexto.prd_creado_en_mcp")
    except Exception as exc:
        log.warning("nodo.leer_contexto.prd_crear.fallo", error=str(exc))

    # 2-7. Carga paralela de todo el contexto
    (
        hus_sel,
        hus_todas,
        gi_borrador,
        gi_final,
        plan,
        adrs,
        prds_existentes,
    ) = await asyncio.gather(
        leer_hus_por_ids(hu_ids),
        leer_hus_por_feature(feature_id),
        leer_gi_borrador(feature_id),
        leer_gi_final(feature_id),
        leer_plan(feature_id),
        leer_adrs(proyecto_id, feature_id),
        prd_leer_por_feature(feature_id),
        return_exceptions=False,
    )

    log.info(
        "nodo.leer_contexto.contexto_cargado",
        n_hus_sel=len(hus_sel),
        n_hus_todas=len(hus_todas),
        gi_borrador_presente=gi_borrador is not None,
        gi_final_presente=gi_final is not None,
        plan_presente=plan is not None,
        n_adrs=len(adrs),
        n_prds_existentes=len(prds_existentes),
    )

    return {
        "fase_actual": "GENERANDO",
        "hus_seleccionadas": hus_sel,
        "hus_todas": hus_todas,
        "gi_borrador": gi_borrador,
        "gi_final": gi_final,
        "plan_desarrollo": plan,
        "adrs_contexto": adrs,
        "prds_existentes": prds_existentes,
        "secciones_prd": {},
        "mapa_conflictos": {"detectados": [], "resueltos": []},
        "ronda_generacion": 0,
        "workers_afectados": [],
        "implementable": False,
        "secciones_problematicas": [],
        "conflictos_sin_resolver": [],
        "lt_aprobo_prd": False,
        "lt_solicito_revision_puntual": False,
        "lt_solicito_reconstruir": False,
        "comentarios_lt": {},
        "notas_reconstruir": None,
        "interrupt_id_prd": None,
        "prd_markdown": None,
        "error_mensaje": None,
    }
