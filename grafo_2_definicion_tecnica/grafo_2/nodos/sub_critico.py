"""sub_critico.py — Sub Crítico técnico del Grafo 2.

Evalúa la completitud de la definición técnica después de cada ronda:
- ¿Están cubiertos todos los componentes técnicos?
- ¿Los NFRs tienen valores numéricos?
- ¿Los ADRs FORMALES tienen mínimo 2 alternativas con tradeoffs?
- ¿Hay TBDs sin owner y deadline?
- Puede delegar preguntas al LT (interrupt TANDA_PREGUNTAS) si faltan datos técnicos críticos.
"""
from __future__ import annotations

import json
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_2.config import get_settings
from grafo_2.estado import Grafo2Estado
from grafo_2.observabilidad.metricas import subcritico_items_abiertos
from grafo_2.prompts.agentes import SUB_CRITICO_SYSTEM
from grafo_2.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_2.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


def _build_llm() -> AzureChatOpenAI:
    s = get_settings()
    return AzureChatOpenAI(
        azure_endpoint=s.azure_openai_endpoint,
        api_key=s.azure_openai_api_key,
        azure_deployment=s.azure_openai_deployment,
        api_version=s.openai_api_version,
        temperature=0,
        max_retries=3,
    )


async def sub_critico(estado: Grafo2Estado) -> dict[str, Any]:
    """Nodo Sub Crítico: evalúa completitud técnica y decide si pausar para el LT."""
    feature_id = estado["feature_id"]
    ronda = estado.get("ronda_actual", 1)
    workers_activos = estado.get("workers_activos", [])
    plan_activacion = estado.get("plan_activacion", [])
    contexto_acumulado = estado.get("contexto_acumulado", {})
    aportes_ronda = estado.get("aportes_ronda", [])
    rondas_sin_progreso = estado.get("rondas_sin_progreso", 0)
    items_abiertos_prev = estado.get("items_abiertos", [])
    adrs_escritos = estado.get("adrs_escritos", [])
    gi_borrador = estado.get("gi_borrador") or {}

    log = logger.bind(feature_id=feature_id, ronda=ronda, nodo="sub_critico")
    settings = get_settings()
    limite_alcanzado = ronda >= settings.max_rondas_total

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload={"nodo": "sub_critico", "ronda": ronda, "mensaje": "Sub Crítico evaluando completitud técnica..."},
        ),
    )

    user_content = (
        f"Feature ID: {feature_id}\n"
        f"Ronda: {ronda} de {settings.max_rondas_total} (máximo)\n"
        f"Ronda mínima antes de cierre: {settings.min_rondas_antes_cierre} "
        f"({'⚠️ AÚN NO PUEDES DECLARAR completitudTotal: true' if ronda < settings.min_rondas_antes_cierre else '✅ Ronda mínima alcanzada'})\n"
        f"{'⚠️ LÍMITE DE RONDAS ALCANZADO — declarar completitudTotal: true' if limite_alcanzado else ''}\n"
        f"Rondas sin progreso: {rondas_sin_progreso} (máx: {settings.max_rondas_sin_progreso})\n\n"
        f"Workers activos: {workers_activos}\n\n"
        f"Plan de activación:\n{json.dumps(plan_activacion, ensure_ascii=False, indent=2)}\n\n"
        f"GI Borrador (base de definición):\n{json.dumps(gi_borrador, ensure_ascii=False, indent=2)}\n\n"
        f"ADRs escritos en esta sesión ({len(adrs_escritos)}):\n{json.dumps(adrs_escritos[:5], ensure_ascii=False, indent=2)}\n\n"
        f"Ítems técnicos abiertos de rondas previas:\n{json.dumps(items_abiertos_prev, ensure_ascii=False)}\n\n"
        f"Contexto técnico acumulado:\n{json.dumps(contexto_acumulado, ensure_ascii=False, indent=2)}\n\n"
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
        preguntas_lt: list[dict] = result.get("preguntasLT", [])
        preguntas_para_workers: dict[str, list] = result.get("preguntasParaWorkers", {})
        preguntas_para_workers = {w: qs for w, qs in preguntas_para_workers.items() if qs}
        analisis: str = result.get("analisis", "")

        items_sin_cambio = set(items_abiertos) & set(items_abiertos_prev)
        hubo_progreso = len(items_sin_cambio) < len(items_abiertos_prev) or len(items_cerrados) > 0
        nuevas_rondas_sin_progreso = 0 if hubo_progreso else (rondas_sin_progreso + 1)

        subcritico_items_abiertos.labels(grafo="grafo_2").observe(len(items_abiertos))

        log.info(
            "sub_critico.COMPLETADO",
            items_abiertos=len(items_abiertos),
            completitud=completitud,
            preguntas_lt=len(preguntas_lt),
        )

        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.WORKER_APORTE,
                feature_id=feature_id,
                payload={
                    "subagente": "SUB_CRITICO",
                    "ronda": ronda,
                    "analisis": analisis,
                    "preguntasGeneradas": preguntas_lt,
                    "preguntasParaWorkers": preguntas_para_workers,
                    "itemsAbiertos": items_abiertos,
                    "itemsCerrados": items_cerrados,
                    "completitudTotal": completitud,
                },
            ),
        )

        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.SUB_CRITICO_EVALUACION,
                feature_id=feature_id,
                payload={
                    "ronda": ronda,
                    "itemsAbiertos": items_abiertos,
                    "itemsCerrados": items_cerrados,
                    "completitudTotal": completitud,
                    "preguntasLT": len(preguntas_lt),
                },
            ),
        )

        return {
            "items_abiertos": items_abiertos,
            "items_cerrados": items_cerrados,
            "completitud_alcanzada": completitud,
            "workers_con_items_abiertos": workers_con_items,
            "rondas_sin_progreso": nuevas_rondas_sin_progreso,
            "preguntas_delegadas": preguntas_para_workers,
            "aportes_ronda": [{"sub_critico_preguntas_lt": preguntas_lt}],
        }

    except Exception as exc:
        log.error("sub_critico.ERROR", error=str(exc), exc_info=True)
        return {
            "items_abiertos": [],
            "items_cerrados": [],
            "completitud_alcanzada": False,
            "workers_con_items_abiertos": [],
            "rondas_sin_progreso": rondas_sin_progreso + 1,
        }


def _parse_resultado(raw: str, log: Any) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1]) if len(lines) > 2 else text
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        log.warning("sub_critico.JSON_PARSE_ERROR", error=str(exc))
        return {
            "completitudTotal": False,
            "itemsAbiertos": ["Error de parseo en Sub Crítico — revisión manual requerida"],
            "itemsCerrados": [],
            "workersConItemsAbiertos": [],
            "preguntasLT": [],
        }


def routing_sub_critico(estado: Grafo2Estado) -> str:
    """Arista condicional tras el Sub Crítico del Grafo 2.

    - límite de rondas alcanzado                     → consolidar_gi_final (forzado)
    - completitud + ronda >= min_rondas              → consolidar_gi_final
    - preguntas para el LT                           → persistir_tanda (interrupt LT)
    - sin preguntas para LT, hay ítems abiertos      → ejecutar_workers_paralelo
    - sin preguntas, sin ítems (Sub Crítico resolvió) → ejecutar_workers_paralelo
    """
    settings = get_settings()
    ronda = estado.get("ronda_actual", 1)

    if ronda >= settings.max_rondas_total:
        return "consolidar_gi_final"

    if estado.get("completitud_alcanzada") and ronda >= settings.min_rondas_antes_cierre:
        return "consolidar_gi_final"

    # Leer preguntas LT del aporte del Sub Crítico
    aportes = estado.get("aportes_ronda", [])
    preguntas_lt: list = []
    for aporte in aportes:
        if isinstance(aporte, dict) and "sub_critico_preguntas_lt" in aporte:
            preguntas_lt = aporte["sub_critico_preguntas_lt"] or []
            break

    if preguntas_lt:
        return "persistir_tanda"

    return "ejecutar_workers_paralelo"
