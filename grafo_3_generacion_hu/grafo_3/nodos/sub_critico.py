"""sub_critico.py — Sub Crítico del Grafo 3: evalúa cobertura de las HUs generadas.

Evalúa si las HUs generadas cubren suficientemente el GI Final:
  - Cobertura funcional por componente del plan
  - Criterios Gherkin mínimos por HU (3: EXITOSO + ERROR + REGLA_NEGOCIO)
  - Completitud respecto a los casos de uso del GI Borrador
"""
from __future__ import annotations

import json
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_3.config import get_settings
from grafo_3.estado import Grafo3Estado
from grafo_3.observabilidad.metricas import subcritico_items_abiertos
from grafo_3.prompts.agentes import SUB_CRITICO_SYSTEM
from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_3.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


def _build_llm() -> AzureChatOpenAI:
    settings = get_settings()
    return AzureChatOpenAI(
        azure_endpoint=settings.azure_openai_endpoint,
        api_key=settings.azure_openai_api_key,
        azure_deployment=settings.azure_openai_deployment,
        api_version=settings.openai_api_version,
        temperature=0,
        max_retries=3,
    )


async def sub_critico(estado: Grafo3Estado) -> dict[str, Any]:
    """Nodo Sub Crítico: evalúa cobertura de HUs y decide si continuar o pausar."""
    feature_id = estado["feature_id"]
    ronda = estado.get("ronda_actual", 1)
    plan_desarrollo = estado.get("plan_desarrollo") or {}
    hus_generadas = estado.get("hus_generadas", [])
    gi_final = estado.get("gi_final") or {}
    gi_borrador = estado.get("gi_borrador") or {}
    aportes_ronda = estado.get("aportes_ronda", [])
    rondas_sin_progreso = estado.get("rondas_sin_progreso", 0)
    items_abiertos_prev = estado.get("items_abiertos", [])

    log = logger.bind(feature_id=feature_id, ronda=ronda, nodo="sub_critico")
    log.info("sub_critico.INICIO")

    settings = get_settings()
    limite_alcanzado = ronda >= settings.max_rondas_total

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload={"nodo": "sub_critico", "ronda": ronda, "mensaje": "Sub Crítico evaluando cobertura de HUs..."},
        ),
    )

    user_content = (
        f"Feature ID: {feature_id}\n"
        f"Ronda: {ronda} de {settings.max_rondas_total} (máximo)\n"
        f"Ronda mínima antes de cierre: {settings.min_rondas_antes_cierre} "
        f"({'⚠️ AÚN NO PUEDES declarar completitudTotal: true' if ronda < settings.min_rondas_antes_cierre else '✅ Ronda mínima alcanzada'})\n"
        f"{'⚠️ LÍMITE DE RONDAS ALCANZADO — declarar completitudTotal: true' if limite_alcanzado else ''}\n"
        f"Rondas sin progreso: {rondas_sin_progreso}\n\n"
        f"Plan de desarrollo (componentes):\n{json.dumps(plan_desarrollo, ensure_ascii=False, indent=2)}\n\n"
        f"GI Final (especificación técnica):\n{json.dumps(gi_final, ensure_ascii=False, indent=2)}\n\n"
        f"GI Borrador (casos de uso):\n{json.dumps(gi_borrador.get('casosDeUso', []), ensure_ascii=False, indent=2)}\n\n"
        f"HUs generadas hasta ahora ({len(hus_generadas)}):\n"
        + json.dumps(
            [{"titulo": h.get("titulo", ""), "worker": h.get("worker_responsable", ""), "componente": h.get("componente_desarrollo", "")} for h in hus_generadas],
            ensure_ascii=False, indent=2
        )
        + f"\n\nÍtems abiertos de rondas previas:\n{json.dumps(items_abiertos_prev, ensure_ascii=False)}\n\n"
        f"Aportes de esta ronda:\n{json.dumps(aportes_ronda, ensure_ascii=False, indent=2)}"
    )

    try:
        llm = _build_llm()
        response = await llm.ainvoke([
            SystemMessage(content=SUB_CRITICO_SYSTEM),
            HumanMessage(content=user_content),
        ])

        raw = response.content if isinstance(response.content, str) else str(response.content)
        result = _parse_resultado(raw, log)

        items_abiertos: list[str] = result.get("itemsAbiertos", [])
        items_cerrados: list[str] = result.get("itemsCerrados", [])
        completitud: bool = result.get("completitudTotal", False)
        workers_con_items: list[str] = result.get("workersConItemsAbiertos", [])
        analisis: str = result.get("analisis", "")

        # Detectar progreso
        items_sin_cambio = set(items_abiertos) & set(items_abiertos_prev)
        hubo_progreso = len(items_sin_cambio) < len(items_abiertos_prev) or len(items_cerrados) > 0
        nuevas_rondas_sin_progreso = 0 if hubo_progreso else (rondas_sin_progreso + 1)

        subcritico_items_abiertos.labels(grafo="grafo_3").observe(len(items_abiertos))

        log.info(
            "sub_critico.COMPLETADO",
            items_abiertos=len(items_abiertos),
            items_cerrados=len(items_cerrados),
            completitud=completitud,
            rondas_sin_progreso=nuevas_rondas_sin_progreso,
        )

        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.SUB_CRITICO_EVALUACION,
                feature_id=feature_id,
                payload={
                    "ronda": ronda,
                    "analisis": analisis,
                    "itemsAbiertos": items_abiertos,
                    "itemsCerrados": items_cerrados,
                    "completitudTotal": completitud,
                    "n_hus": len(hus_generadas),
                },
            ),
        )

        return {
            "items_abiertos": items_abiertos,
            "items_cerrados": items_cerrados,
            "completitud_alcanzada": completitud,
            "workers_con_items_abiertos": workers_con_items,
            "rondas_sin_progreso": nuevas_rondas_sin_progreso,
            "aportes_ronda": [],  # reset
        }

    except Exception as exc:
        log.error("sub_critico.ERROR", error=str(exc), exc_info=True)
        return {
            "items_abiertos": [],
            "items_cerrados": [],
            "completitud_alcanzada": False,
            "workers_con_items_abiertos": [],
            "rondas_sin_progreso": rondas_sin_progreso + 1,
            "aportes_ronda": [],
        }


def _parse_resultado(raw: str, log: structlog.stdlib.BoundLogger) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1]) if len(lines) > 2 else text
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        log.warning("sub_critico.JSON_PARSE_ERROR", error=str(exc))
        return {
            "analisis": f"Error de parseo: {text[:120]}",
            "completitudTotal": False,
            "itemsAbiertos": ["Error de parseo en Sub Crítico"],
            "itemsCerrados": [],
            "workersConItemsAbiertos": [],
        }


def routing_sub_critico(estado: Grafo3Estado) -> str:
    """Arista condicional tras el Sub Crítico del Grafo 3.

    1. completitud alcanzada + ronda >= min → persistir_hus
    2. límite de rondas → persistir_hus (con lo disponible)
    3. sin completitud → ejecutar_workers_paralelo (nueva ronda)
    """
    settings = get_settings()
    ronda = estado.get("ronda_actual", 1)

    if estado.get("completitud_alcanzada") and ronda >= settings.min_rondas_antes_cierre:
        return "persistir_hus"

    if ronda >= settings.max_rondas_total:
        return "persistir_hus"

    return "ejecutar_workers_paralelo"
