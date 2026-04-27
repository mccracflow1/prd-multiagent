"""workers.py — Nodos de los 8 workers especializados del Grafo 1.

Todos los workers siguen el mismo patrón:
- Reciben el estado con contexto acumulado
- Hacen una llamada al LLM con su system prompt exclusivo
- Retornan sus aportes en formato JSON
- Se ejecutan en paralelo via asyncio.gather en orquestador_rondas.py

Los workers NO persisten nada directamente — el Orquestador gestiona toda la persistencia.
"""
from __future__ import annotations

import json
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_1.config import get_settings
from grafo_1.estado import Grafo1Estado
from grafo_1.prompts.agentes import (
    SUB_CONTEXTO_SYSTEM,
    SUB_DATOS_SYSTEM,
    SUB_FUNCIONAL_SYSTEM,
    SUB_IMPACTO_SYSTEM,
    SUB_LEGAL_SYSTEM,
    SUB_LT_SYSTEM,
    SUB_PO_SYSTEM,
    SUB_UX_SYSTEM,
)
from grafo_1.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_1.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

# Mapeo worker → system prompt
_WORKER_PROMPTS: dict[str, str] = {
    "SUB_FUNCIONAL": SUB_FUNCIONAL_SYSTEM,
    "SUB_UX": SUB_UX_SYSTEM,
    "SUB_DATOS": SUB_DATOS_SYSTEM,
    "SUB_IMPACTO": SUB_IMPACTO_SYSTEM,
    "SUB_LEGAL": SUB_LEGAL_SYSTEM,
    "SUB_PO": SUB_PO_SYSTEM,
    "SUB_LT": SUB_LT_SYSTEM,
    "SUB_CONTEXTO": SUB_CONTEXTO_SYSTEM,
}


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


async def ejecutar_worker(
    worker_name: str,
    feature_id: str,
    ronda: int,
    contexto_acumulado: dict[str, Any],
    items_abiertos_del_worker: list[str],
    adrs: list[dict[str, Any]],
    se_diag: dict[str, Any] | None = None,
    se_comp: dict[str, Any] | None = None,
    respuesta_po: dict[str, Any] | None = None,
    preguntas_delegadas: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Ejecuta un worker individual y retorna sus aportes.

    Args:
        worker_name: Nombre del worker (ej. "SUB_FUNCIONAL").
        feature_id: UUID de la feature.
        ronda: Número de ronda actual.
        contexto_acumulado: Contexto acumulado de todas las rondas previas.
        items_abiertos_del_worker: Ítems abiertos asignados a este worker (vacío en ronda 1).
        adrs: ADRs cargados al inicio del grafo (solo referencia).

    Returns:
        dict con aportes del worker o dict de error.
    """
    log = logger.bind(feature_id=feature_id, worker=worker_name, ronda=ronda)
    system_prompt = _WORKER_PROMPTS.get(worker_name, "")

    if not system_prompt:
        log.error("ejecutar_worker.SISTEMA_PROMPT_NO_ENCONTRADO", worker=worker_name)
        return {"worker": worker_name, "ronda": ronda, "error": "Sistema prompt no encontrado"}

    log.info("ejecutar_worker.INICIO")

    # Emitir ANALIZANDO al portal
    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload={"nodo": worker_name.lower(), "ronda": ronda, "mensaje": f"Analizando desde perspectiva {worker_name}..."},
        ),
    )

    user_content = (
        f"Feature ID: {feature_id}\n"
        f"Ronda: {ronda}\n\n"
    )

    # SE_DIAG y SE_COMP siempre se incluyen directamente para que el LLM
    # tenga el diagnóstico y comprensión del Grafo 0 como contexto base.
    if se_diag:
        user_content += f"Diagnóstico (SE_DIAG):\n{json.dumps(se_diag, ensure_ascii=False, indent=2)}\n\n"
    if se_comp:
        user_content += f"Comprensión (SE_COMP):\n{json.dumps(se_comp, ensure_ascii=False, indent=2)}\n\n"

    if contexto_acumulado:
        user_content += f"Contexto acumulado de rondas previas:\n{json.dumps(contexto_acumulado, ensure_ascii=False, indent=2)}\n\n"

    if items_abiertos_del_worker:
        user_content += (
            f"Ítems abiertos asignados a tu worker para esta ronda:\n"
            + "\n".join(f"- {item}" for item in items_abiertos_del_worker)
            + "\n\n"
        )

    # Si el PO respondió preguntas en la ronda anterior, incluir esas respuestas
    # como contexto confirmado para que el worker no repita las mismas preguntas.
    if respuesta_po:
        preguntas_tanda = respuesta_po.get("payload", {}).get("preguntas_tanda", [])
        respuesta_texto = respuesta_po.get("payload", {}).get("respuesta", "")
        if preguntas_tanda:
            user_content += (
                f"Preguntas que ya se le hicieron al PO (NO repetir):\n"
                + "\n".join(f"- {p.get('texto', '')}" for p in preguntas_tanda)
                + "\n\n"
            )
        if respuesta_texto:
            user_content += (
                f"Respuesta del PO a esas preguntas (incorporar como contexto confirmado):\n"
                f"{respuesta_texto}\n\n"
            )

    if adrs:
        user_content += (
            f"ADRs de referencia ({len(adrs)} registros — solo lectura):\n"
            + json.dumps(adrs[:5], ensure_ascii=False, indent=2)
        )

    # Preguntas delegadas por el Sub Crítico — este worker debe responderlas
    if preguntas_delegadas:
        user_content += (
            f"\n## PREGUNTAS DELEGADAS POR EL SUB CRÍTICO\n"
            f"El Sub Crítico detectó que estas preguntas son de tu dominio y requieren "
            f"tu análisis especializado. DEBES responderlas explícitamente en tu aporte "
            f"de esta ronda:\n"
            + "\n".join(
                f"- [{p.get('de', '?')} → {worker_name}] {p.get('texto', '')} "
                f"(ítem: {p.get('itemAbierto', '')})"
                for p in preguntas_delegadas
            )
            + "\n"
        )

    try:
        llm = _build_llm()
        response = await llm.ainvoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_content),
        ])

        raw = response.content if isinstance(response.content, str) else str(response.content)
        aporte = _parse_aporte(raw, worker_name, ronda, log)

        items_nuevos = aporte.get("itemsNuevos", [])
        log.info("ejecutar_worker.COMPLETADO", items_nuevos=len(items_nuevos))

        # Emitir aporte completo al portal para que el chat lo muestre
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.WORKER_APORTE,
                feature_id=feature_id,
                payload={
                    "subagente": worker_name,
                    "ronda": ronda,
                    "analisis": aporte.get("analisis") or aporte.get("razonamiento") or "",
                    "preguntasGeneradas": aporte.get("preguntasGeneradas") or aporte.get("preguntas") or [],
                    "itemsNuevos": items_nuevos,
                    "itemsCerrados": aporte.get("itemsCerrados", []),
                },
            ),
        )

        return aporte

    except Exception as exc:
        log.error("ejecutar_worker.ERROR", error=str(exc), exc_info=True)
        return {
            "worker": worker_name,
            "ronda": ronda,
            "error": str(exc),
            "aportes": {},
            "itemsNuevos": [],
            "itemsCerrados": [],
        }


def _parse_aporte(raw: str, worker_name: str, ronda: int, log: structlog.stdlib.BoundLogger) -> dict[str, Any]:  # type: ignore[return]
    """Parsea el JSON de aportes de un worker."""
    text = raw.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1]) if len(lines) > 2 else text

    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        log.warning("worker.JSON_PARSE_ERROR", worker=worker_name, error=str(exc))
        return {
            "worker": worker_name,
            "ronda": ronda,
            "aportes": {},
            "itemsNuevos": [f"ERROR DE PARSEO — respuesta no es JSON válido: {raw[:100]}"],
            "itemsCerrados": [],
        }


# ---------------------------------------------------------------------------
# Nodo LangGraph — orquestador de workers en paralelo
# ---------------------------------------------------------------------------

async def ejecutar_workers_paralelo(estado: Grafo1Estado) -> dict:  # type: ignore[type-arg]
    """Nodo LangGraph: ejecuta todos los workers activos en paralelo.

    En la primera ronda (ronda_actual == 0) ejecuta TODOS los workers activos.
    En rondas subsiguientes ejecuta solo workers con ítems abiertos.

    Acumula los aportes en estado.aportes_ronda e incrementa ronda_actual.
    """
    import asyncio

    feature_id = estado["feature_id"]
    ronda = estado.get("ronda_actual", 0) + 1
    workers_activos = estado.get("workers_activos", [])
    workers_con_items = estado.get("workers_con_items_abiertos", [])
    items_abiertos = estado.get("items_abiertos", [])
    contexto_acumulado = estado.get("contexto_acumulado", {})
    adrs = estado.get("adrs_contexto", [])
    se_diag = estado.get("se_diag")
    se_comp = estado.get("se_comp")
    respuesta_po = estado.get("respuesta_po")
    preguntas_delegadas_map: dict[str, list] = estado.get("preguntas_delegadas") or {}

    log = logger.bind(feature_id=feature_id, ronda=ronda, nodo="ejecutar_workers_paralelo")
    log.info("ejecutar_workers_paralelo.INICIO")

    # En ronda 1 todos los activos; en rondas siguientes: workers con ítems abiertos
    # + workers que tienen preguntas delegadas (aunque no tengan ítems propios abiertos)
    workers_con_delegadas = list(preguntas_delegadas_map.keys())
    if ronda == 1:
        workers_a_ejecutar = workers_activos
    else:
        workers_a_ejecutar = list(set(
            [w for w in workers_activos if w in workers_con_items] + workers_con_delegadas
        ))

    if not workers_a_ejecutar:
        workers_a_ejecutar = workers_activos

    log.info("ejecutar_workers_paralelo.WORKERS", workers=workers_a_ejecutar)

    tasks = [
        ejecutar_worker(
            worker_name=w,
            feature_id=feature_id,
            ronda=ronda,
            contexto_acumulado=contexto_acumulado,
            items_abiertos_del_worker=[i for i in items_abiertos if w.lower().replace("sub_", "") in i.lower()],
            adrs=adrs,
            se_diag=se_diag,
            se_comp=se_comp,
            respuesta_po=respuesta_po,
            preguntas_delegadas=preguntas_delegadas_map.get(w) or [],
        )
        for w in workers_a_ejecutar
    ]

    aportes = list(await asyncio.gather(*tasks, return_exceptions=False))

    log.info("ejecutar_workers_paralelo.COMPLETADO", n_aportes=len(aportes))

    from grafo_1.observabilidad.metricas import elicitacion_rondas_total, elicitacion_workers_ejecutados_total

    elicitacion_rondas_total.labels(grafo="grafo_1").inc()
    for w in workers_a_ejecutar:
        elicitacion_workers_ejecutados_total.labels(grafo="grafo_1", worker=w.lower()).inc()

    return {
        "ronda_actual": ronda,
        "aportes_ronda": aportes,
        "preguntas_delegadas": {},  # Reset — ya fueron consumidas por los workers
    }
