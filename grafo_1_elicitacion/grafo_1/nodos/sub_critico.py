"""sub_critico.py — Sub Crítico: evalúa completitud del contexto acumulado.

Nodo que se ejecuta después de cada ronda de workers.
- Lee el contexto acumulado TOTAL
- Evalúa los criterios de completitud de workers ACTIVOS
- Produce: itemsAbiertos, itemsCerrados, workersConItemsAbiertos, completitudTotal, preguntas
- Si hay ítems abiertos y no hay progreso en MAX_RONDAS_SIN_PROGRESO: escala
"""
from __future__ import annotations

import json
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_1.config import get_settings
from grafo_1.estado import Grafo1Estado
from grafo_1.observabilidad.metricas import subcritico_items_abiertos
from grafo_1.prompts.agentes import SUB_CRITICO_SYSTEM
from grafo_1.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_1.transporte.ws_manager import ws_manager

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


async def sub_critico(estado: Grafo1Estado) -> dict[str, Any]:
    """Nodo Sub Crítico: evalúa completitud y decide si continuar o pausar."""
    feature_id = estado["feature_id"]
    ronda = estado.get("ronda_actual", 1)
    workers_activos = estado.get("workers_activos", [])
    plan_activacion = estado.get("plan_activacion", [])
    contexto_acumulado = estado.get("contexto_acumulado", {})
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
            payload={"nodo": "sub_critico", "ronda": ronda, "mensaje": "Sub Crítico evaluando completitud..."},
        ),
    )

    user_content = (
        f"Feature ID: {feature_id}\n"
        f"Ronda: {ronda} de {settings.max_rondas_total} (máximo permitido)\n"
        f"Ronda mínima antes de cierre: {settings.min_rondas_antes_cierre} "
        f"({'⚠️ AÚN NO PUEDES DECLARAR completitudTotal: true — ronda mínima no alcanzada' if ronda < settings.min_rondas_antes_cierre else '✅ Ronda mínima alcanzada — puedes declarar completitudTotal: true si el contexto lo justifica'})\n"
        f"{'⚠️ LÍMITE DE RONDAS ALCANZADO — declarar completitudTotal: true con ítems restantes como ESCALADO.' if limite_alcanzado else ''}\n"
        f"Rondas sin progreso: {rondas_sin_progreso} (máximo: {settings.max_rondas_sin_progreso})\n\n"
        f"Workers activos: {workers_activos}\n\n"
        f"Plan de activación:\n{json.dumps(plan_activacion, ensure_ascii=False, indent=2)}\n\n"
        f"Ítems abiertos de rondas previas (debes evaluar cuáles quedan aún sin respuesta):\n"
        + json.dumps(items_abiertos_prev, ensure_ascii=False)
        + f"\n\n⚠️ INSTRUCCIÓN CRÍTICA PARA CIERRE DE ÍTEMS:\n"
        f"El contexto acumulado contiene un campo `itemsConfirmadosPorPO` con la lista exacta\n"
        f"de ítems que la respuesta del PO resolvió en la ronda anterior.\n"
        f"DEBES mover TODOS los ítems que aparezcan en `itemsConfirmadosPorPO` de `itemsAbiertos`\n"
        f"a `itemsCerrados`. No los mantengas abiertos aunque no estén 100% especificados —\n"
        f"si el PO los confirmó parcialmente, se cierran y se genera una pregunta de detalle si queda algo.\n\n"
        f"Contexto acumulado completo (incluye itemsConfirmadosPorPO si el PO respondió):\n"
        + json.dumps(contexto_acumulado, ensure_ascii=False, indent=2)
        + f"\n\nAportes de esta ronda:\n"
        + json.dumps(aportes_ronda, ensure_ascii=False, indent=2)
    )

    try:
        llm = _build_llm()
        response = await llm.ainvoke([
            SystemMessage(content=SUB_CRITICO_SYSTEM),
            HumanMessage(content=user_content),
        ])

        raw = response.content if isinstance(response.content, str) else str(response.content)
        result = _parse_resultado(raw, log)

        items_abiertos = result.get("itemsAbiertos", [])
        items_cerrados = result.get("itemsCerrados", [])
        completitud = result.get("completitudTotal", False)
        workers_con_items = result.get("workersConItemsAbiertos", [])
        preguntas_po = result.get("preguntasPO", [])
        respuestas_internas = result.get("respuestasInternas", [])
        preguntas_para_workers: dict = result.get("preguntasParaWorkers", {})
        # Normalizar: filtrar workers sin preguntas
        preguntas_para_workers = {
            w: qs for w, qs in preguntas_para_workers.items() if qs
        }
        analisis = result.get("analisis", "")

        # Detectar falta de progreso (mismos ítems que la ronda anterior)
        items_sin_cambio = set(items_abiertos) & set(items_abiertos_prev)
        hubo_progreso = len(items_sin_cambio) < len(items_abiertos_prev) or len(items_cerrados) > 0
        nuevas_rondas_sin_progreso = 0 if hubo_progreso else (rondas_sin_progreso + 1)

        subcritico_items_abiertos.labels(grafo="grafo_1").observe(len(items_abiertos))

        log.info(
            "sub_critico.COMPLETADO",
            items_abiertos=len(items_abiertos),
            items_cerrados=len(items_cerrados),
            completitud=completitud,
            preguntas_po=len(preguntas_po),
            respuestas_internas=len(respuestas_internas),
            preguntas_para_workers={w: len(qs) for w, qs in preguntas_para_workers.items()},
            rondas_sin_progreso=nuevas_rondas_sin_progreso,
        )

        # Emitir aporte del Sub Crítico al portal (igual que los workers)
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.WORKER_APORTE,
                feature_id=feature_id,
                payload={
                    "subagente": "SUB_CRITICO",
                    "ronda": ronda,
                    "analisis": analisis,
                    "preguntasGeneradas": preguntas_po,
                    "respuestasInternas": respuestas_internas,
                    "preguntasParaWorkers": preguntas_para_workers,
                    "itemsAbiertos": items_abiertos,
                    "itemsCerrados": items_cerrados,
                    "completitudTotal": completitud,
                },
            ),
        )

        # Emitir también el evento de evaluación estructurado (compatibilidad)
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
                    "workersConItemsAbiertos": workers_con_items,
                    "preguntasPO": len(preguntas_po),
                    "respuestasInternas": len(respuestas_internas),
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
            "aportes_ronda": [{"sub_critico_preguntas": preguntas_po, "respuestas_internas": respuestas_internas}],
        }

    except Exception as exc:
        log.error("sub_critico.ERROR", error=str(exc), exc_info=True)
        # En error, no bloquear el loop — marcar items abiertos como vacíos y declarar completitud parcial
        return {
            "items_abiertos": [],
            "items_cerrados": [],
            "completitud_alcanzada": False,
            "workers_con_items_abiertos": [],
            "rondas_sin_progreso": rondas_sin_progreso + 1,
        }


def _parse_resultado(raw: str, log: structlog.stdlib.BoundLogger) -> dict[str, Any]:
    """Parsea el JSON de evaluación del Sub Crítico."""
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
            "itemsAbiertos": ["Error de parseo en Sub Crítico — se requiere revisión manual"],
            "itemsCerrados": [],
            "workersConItemsAbiertos": [],
            "preguntas": [{"id": "err-0", "worker": "TODOS", "itemAbierto": "Error de parseo", "texto": "¿Puede proporcionar más contexto sobre el estado actual de la feature?"}],
        }


def routing_sub_critico(estado: Grafo1Estado) -> str:
    """Arista condicional tras el Sub Crítico.

    - completitud_alcanzada Y ronda >= min_rondas_antes_cierre → consolidar_gi
    - ronda >= max_rondas_total → consolidar_gi (forzado — se consolida con lo disponible)
    - items_abiertos + preguntasPO > 0 → persistir_tanda (interrupt al PO)
    - items_abiertos + preguntasPO == 0 → ejecutar_workers_paralelo
      (el Sub Crítico respondió internamente; continuar sin pausa)

    NOTA: completitud_alcanzada sola NO es suficiente para consolidar.
    El loop debe haber ejecutado al menos min_rondas_antes_cierre rondas completas
    para garantizar que el PO tuvo oportunidad de responder múltiples preguntas.
    """
    from grafo_1.config import get_settings
    settings = get_settings()
    ronda = estado.get("ronda_actual", 1)

    # Límite de rondas — forzar consolidación aunque queden ítems abiertos
    if ronda >= settings.max_rondas_total:
        return "consolidar_gi"

    # completitud_alcanzada solo cierra el loop si se alcanzó la ronda mínima
    if estado.get("completitud_alcanzada") and ronda >= settings.min_rondas_antes_cierre:
        return "consolidar_gi"

    # Leer preguntasPO del aporte del Sub Crítico
    aportes = estado.get("aportes_ronda", [])
    preguntas_po: list = []
    for aporte in aportes:
        if isinstance(aporte, dict) and "sub_critico_preguntas" in aporte:
            preguntas_po = aporte["sub_critico_preguntas"] or []
            break

    if preguntas_po:
        return "persistir_tanda"

    # Sin preguntas para el PO — continuar loop con respuestas internas
    return "ejecutar_workers_paralelo"
