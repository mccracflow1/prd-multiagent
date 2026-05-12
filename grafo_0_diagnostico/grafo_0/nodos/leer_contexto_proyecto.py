"""Nodo: leer_contexto_proyecto — carga contexto del proyecto y artefactos previos.

Cargado una sola vez después de leer_adrs, antes de validar_contenido.
Popula en estado:
  - features_existentes:   otras features del proyecto (para detectar solapamiento)
  - se_diag_previo:        SE_DIAG previo si la feature ya fue diagnosticada
  - se_comp_previo:        SE_COMP previo si la feature ya fue comprendida
  - gi_previo:             GI_BORRADOR o GI_FINAL si la feature avanzó más allá del Grafo 0
  - componentes_proyecto:  componentes técnicos de features con arquitectura definida

Fallo graceful por sección: si una tool MCP falla, esa sección queda vacía/None
y el grafo continúa. El LLM recibe lo que esté disponible.
"""
from __future__ import annotations

import asyncio
from typing import Any

import structlog

from grafo_0.estado import Grafo0Estado
from grafo_0.herramientas.mcp_componentes import leer_componentes_proyecto
from grafo_0.herramientas.mcp_diagnostico import (
    leer_comprension_previa,
    leer_diagnostico_previo,
)
from grafo_0.herramientas.mcp_features import listar_features_proyecto
from grafo_0.herramientas.mcp_gi import leer_gi_disponible

logger = structlog.get_logger(__name__)


async def leer_contexto_proyecto(estado: Grafo0Estado) -> dict[str, Any]:
    """Nodo LangGraph: carga contexto completo del proyecto en estado.

    Ejecuta en paralelo:
      1. feature_listar_por_proyecto  → features_existentes
      2. diagnostico_leer             → se_diag_previo
      3. comprension_leer             → se_comp_previo
      4. gi_leer (FINAL/BORRADOR)     → gi_previo

    Luego, con la lista de features obtenida, resuelve:
      5. componente_leer (por feature con arquitectura) → componentes_proyecto

    Fallo graceful por sección.
    """
    feature_id = estado["feature_id"]
    proyecto_id = estado.get("proyecto_id", "")

    log = logger.bind(
        feature_id=feature_id,
        proyecto_id=proyecto_id,
        grafo="grafo_0",
        nodo="leer_contexto_proyecto",
        fase="PRE_VALIDACION",
    )
    log.info("leer_contexto_proyecto.INICIADO")

    # ── 1-4: en paralelo ──────────────────────────────────────────────────────
    async def _safe_features() -> list[dict[str, Any]]:
        try:
            return await listar_features_proyecto(proyecto_id, feature_id)
        except Exception as exc:
            log.warning("leer_contexto_proyecto.features_fallidas", error=str(exc))
            return []

    async def _safe_se_diag() -> dict[str, Any] | None:
        try:
            return await leer_diagnostico_previo(feature_id)
        except Exception as exc:
            log.warning("leer_contexto_proyecto.se_diag_fallido", error=str(exc))
            return None

    async def _safe_se_comp() -> dict[str, Any] | None:
        try:
            return await leer_comprension_previa(feature_id)
        except Exception as exc:
            log.warning("leer_contexto_proyecto.se_comp_fallido", error=str(exc))
            return None

    async def _safe_gi() -> dict[str, Any] | None:
        try:
            return await leer_gi_disponible(feature_id)
        except Exception as exc:
            log.warning("leer_contexto_proyecto.gi_fallido", error=str(exc))
            return None

    features_existentes, se_diag_previo, se_comp_previo, gi_previo = await asyncio.gather(
        _safe_features(),
        _safe_se_diag(),
        _safe_se_comp(),
        _safe_gi(),
    )

    # ── 5: componentes (depende de features_existentes) ───────────────────────
    try:
        componentes_proyecto = await leer_componentes_proyecto(features_existentes)
    except Exception as exc:
        log.warning("leer_contexto_proyecto.componentes_fallidos", error=str(exc))
        componentes_proyecto = []

    log.info(
        "leer_contexto_proyecto.COMPLETADO",
        features=len(features_existentes),
        tiene_se_diag_previo=se_diag_previo is not None,
        tiene_se_comp_previo=se_comp_previo is not None,
        tiene_gi_previo=gi_previo is not None,
        componentes=len(componentes_proyecto),
    )

    return {
        "features_existentes": features_existentes,
        "se_diag_previo": se_diag_previo,
        "se_comp_previo": se_comp_previo,
        "gi_previo": gi_previo,
        "componentes_proyecto": componentes_proyecto,
    }
