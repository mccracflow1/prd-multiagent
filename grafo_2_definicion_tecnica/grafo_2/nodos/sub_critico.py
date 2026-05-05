"""sub_critico.py — Sub Crítico: evalúa completitud de la definición técnica acumulada.

Nodo que se ejecuta después de cada ronda de workers.
- Lee el contexto acumulado TOTAL
- Evalúa los criterios de completitud técnica (NFRs, ADRs, componentes, TBDs, etc.)
- Produce: itemsAbiertos, itemsCerrados, workersConItemsAbiertos, completitudTotal, preguntasLT
- Si hay ítems abiertos y no hay progreso en max_rondas_sin_progreso: escala al LT
"""
from __future__ import annotations

import json
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_2.config import get_settings
from grafo_2.estado import Grafo2Estado
from grafo_2.herramientas.mcp_sesion import actualizar_aportes_tanda
from grafo_2.observabilidad.metricas import subcritico_items_abiertos
from grafo_2.prompts.agentes import SUB_CRITICO_SYSTEM
from grafo_2.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_2.transporte.ws_manager import ws_manager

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


async def sub_critico(estado: Grafo2Estado) -> dict[str, Any]:
    """Nodo Sub Crítico: evalúa completitud técnica y decide si continuar o pausar."""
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
    respuesta_lt = estado.get("respuesta_lt")
    repo_context: dict[str, Any] | None = estado.get("repo_context")

    # Ítems ya confirmados por el LT en rondas previas — cerrados irreversiblemente
    items_confirmados_lt: list[str] = estado.get("items_confirmados_lt", [])

    log = logger.bind(feature_id=feature_id, ronda=ronda, nodo="sub_critico")
    log.info("sub_critico.INICIO")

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

    # Señal explícita de escalado obligatorio al LT
    escalado_obligatorio = rondas_sin_progreso >= 2 and bool(items_abiertos_prev)
    escalado_msg = (
        f"\n🚨 ESCALADO OBLIGATORIO AL LT: llevas {rondas_sin_progreso} rondas sin progreso "
        f"con {len(items_abiertos_prev)} ítems abiertos. DEBES generar al menos 1 pregunta en "
        f"`preguntasLT` en esta evaluación. Los workers no pueden resolverlos solos.\n"
        if escalado_obligatorio else ""
    )

    user_content = (
        f"Feature ID: {feature_id}\n"
        f"Tipo de desarrollo: {estado.get('tipo_desarrollo', 'GREENFIELD')}\n"
        f"Ronda: {ronda} de {settings.max_rondas_total} (máximo)\n"
        f"Ronda mínima antes de cierre: {settings.min_rondas_antes_cierre} "
        f"({'⚠️ AÚN NO PUEDES DECLARAR completitudTotal: true' if ronda < settings.min_rondas_antes_cierre else '✅ Ronda mínima alcanzada'})\n"
        f"{'⚠️ LÍMITE DE RONDAS ALCANZADO — declarar completitudTotal: true' if limite_alcanzado else ''}\n"
        f"Rondas sin progreso consecutivas: {rondas_sin_progreso} de {settings.max_rondas_sin_progreso} "
        f"{'🚨 ESCALAR AL LT OBLIGATORIO' if escalado_obligatorio else '(0=progreso normal)'}\n"
        f"{escalado_msg}"
        f"Workers activos: {workers_activos}\n\n"
        f"Plan de activación:\n{json.dumps(plan_activacion, ensure_ascii=False, indent=2)}\n\n"
        f"GI Borrador (base de definición):\n{json.dumps(gi_borrador, ensure_ascii=False, indent=2)}\n\n"
        f"ADRs escritos en esta sesión ({len(adrs_escritos)}):\n{json.dumps(adrs_escritos[:5], ensure_ascii=False, indent=2)}\n\n"
        f"Ítems técnicos abiertos de rondas previas ({len(items_abiertos_prev)} ítems):\n{json.dumps(items_abiertos_prev, ensure_ascii=False)}\n\n"
        f"Ítems CONFIRMADOS por el LT (cerrados irreversiblemente — NUNCA los pongas en itemsAbiertos ni en preguntasLT):\n{json.dumps(items_confirmados_lt, ensure_ascii=False)}\n\n"
        f"Contexto técnico acumulado:\n{json.dumps(contexto_acumulado, ensure_ascii=False, indent=2)}\n\n"
        f"Aportes de esta ronda:\n{json.dumps(aportes_ronda, ensure_ascii=False, indent=2)}"
    )

    # Incluir contexto del repositorio si existe (BROWNFIELD)
    if repo_context:
        tree_lines = repo_context.get("tree", [])
        manifests = repo_context.get("manifests", {})
        if tree_lines:
            user_content += f"\n\n## Repositorio existente (árbol de directorios)\n```\n" + "\n".join(tree_lines[:80]) + "\n```"
        if manifests:
            user_content += f"\n\n## Manifiestos del repositorio: {', '.join(manifests.keys())}"

    # Incluir respuesta del LT directamente si está en el estado
    if respuesta_lt:
        payload_lt = respuesta_lt.get("payload", {})
        respuesta_texto = payload_lt.get("respuesta", "")
        preguntas_tanda = payload_lt.get("preguntas_tanda", [])
        if respuesta_texto:
            user_content += (
                "\n\n⚠️ RESPUESTA DEL LT EN ESTA RONDA (INCORPORAR COMO CONTEXTO RESUELTO):\n"
                "Las siguientes preguntas ya fueron respondidas por el LT. Si los ítems correspondientes "
                "quedan satisfechos con esta respuesta, DEBES moverlos a `itemsCerrados` y NO repetirlos "
                "en `itemsAbiertos` ni en `preguntasLT`.\n"
            )
            if preguntas_tanda:
                user_content += "Preguntas que se hicieron al LT:\n"
                user_content += "\n".join(f"- {p.get('texto', '')}" for p in preguntas_tanda) + "\n"
            user_content += f"Respuesta del LT:\n{respuesta_texto}\n"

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
        preguntas_lt: list[dict] = result.get("preguntasLT", [])  # type: ignore[type-arg]
        preguntas_para_workers: dict[str, list] = result.get("preguntasParaWorkers", {})  # type: ignore[type-arg]
        preguntas_para_workers = {w: qs for w, qs in preguntas_para_workers.items() if qs}
        analisis: str = result.get("analisis", "")

        # Detectar falta de progreso
        items_sin_cambio = set(items_abiertos) & set(items_abiertos_prev)
        hubo_progreso = len(items_sin_cambio) < len(items_abiertos_prev) or len(items_cerrados) > 0
        nuevas_rondas_sin_progreso = 0 if hubo_progreso else (rondas_sin_progreso + 1)

        subcritico_items_abiertos.labels(grafo="grafo_2").observe(len(items_abiertos))

        log.info(
            "sub_critico.COMPLETADO",
            items_abiertos=len(items_abiertos),
            items_cerrados=len(items_cerrados),
            completitud=completitud,
            preguntas_lt=len(preguntas_lt),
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
                    "preguntasGeneradas": preguntas_lt,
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
                    "analisis": analisis,
                    "itemsAbiertos": items_abiertos,
                    "itemsCerrados": items_cerrados,
                    "completitudTotal": completitud,
                    "preguntasLT": len(preguntas_lt),
                },
            ),
        )

        # Persistir evaluación del Sub Crítico en la tanda actual (para rehidratación)
        tanda_id = estado.get("tanda_id", "")
        if tanda_id:
            await actualizar_aportes_tanda(
                tanda_id=tanda_id,
                aportes_workers={
                    "sub_critico": {
                        "analisis": analisis,
                        "itemsAbiertos": items_abiertos,
                        "itemsCerrados": items_cerrados,
                        "completitudTotal": completitud,
                        "preguntasGeneradas": preguntas_lt,
                        "preguntasParaWorkers": preguntas_para_workers,
                    }
                },
            )

        return {
            "items_abiertos": items_abiertos,
            "items_cerrados": items_cerrados,
            "completitud_alcanzada": completitud,
            "workers_con_items_abiertos": workers_con_items,
            "rondas_sin_progreso": nuevas_rondas_sin_progreso,
            "preguntas_delegadas": preguntas_para_workers,
            "aportes_ronda": [{"sub_critico_preguntas_lt": preguntas_lt}],
            "items_confirmados_lt": items_confirmados_lt,  # propagar sin cambios
        }

    except Exception as exc:
        log.error("sub_critico.ERROR", error=str(exc), exc_info=True)
        # IMPORTANTE: resetear aportes_ronda para evitar que routing_sub_critico
        # use datos de la ronda anterior y encamine erróneamente a persistir_tanda.
        return {
            "items_abiertos": [],
            "items_cerrados": [],
            "completitud_alcanzada": False,
            "workers_con_items_abiertos": [],
            "rondas_sin_progreso": rondas_sin_progreso + 1,
            "aportes_ronda": [],  # reset explícito para evitar rutas fantasma
            "items_confirmados_lt": items_confirmados_lt,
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
            "analisis": f"Error de parseo en respuesta del Sub Crítico. Fragmento: {text[:120]}",
            "completitudTotal": False,
            "itemsAbiertos": ["Error de parseo en Sub Crítico — revisión manual requerida"],
            "itemsCerrados": [],
            "workersConItemsAbiertos": [],
            "preguntasLT": [],
        }


def routing_sub_critico(estado: Grafo2Estado) -> str:
    """Arista condicional tras el Sub Crítico del Grafo 2.

    Orden de prioridad:
    1. completitud alcanzada + ronda >= min_rondas → consolidar_gi_final
    2. preguntas para el LT (incluso en ronda limite-1) → persistir_tanda
    3. límite de rondas alcanzado (hard cap) → consolidar_gi_final
    4. sin preguntas, hay ítems → ejecutar_workers_paralelo
    """
    settings = get_settings()
    ronda = estado.get("ronda_actual", 1)

    # 1. Completitud declarada por el Sub Crítico — cierre limpio
    if estado.get("completitud_alcanzada") and ronda >= settings.min_rondas_antes_cierre:
        return "consolidar_gi_final"

    # 2. Leer preguntas LT del aporte del Sub Crítico
    aportes = estado.get("aportes_ronda", [])
    preguntas_lt: list = []
    for aporte in aportes:
        if isinstance(aporte, dict) and "sub_critico_preguntas_lt" in aporte:
            preguntas_lt = aporte["sub_critico_preguntas_lt"] or []
            break

    # Hay preguntas al LT y aún hay al menos 1 ronda disponible después del interrupt
    if preguntas_lt and ronda < settings.max_rondas_total:
        return "persistir_tanda"

    # 3. Hard cap: consolidar con lo que hay
    if ronda >= settings.max_rondas_total:
        return "consolidar_gi_final"

    return "ejecutar_workers_paralelo"
