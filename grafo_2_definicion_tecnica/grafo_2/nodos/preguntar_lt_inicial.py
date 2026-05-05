"""preguntar_lt_inicial.py — Nodo: genera preguntas iniciales al LT antes de la ronda 1.

Este nodo corre UNA SOLA VEZ, inmediatamente después de evaluar_alcance.
Su propósito es que el LT aporte contexto crítico (stack, infra, SLAs, restricciones)
ANTES de que los workers comiencen a trabajar, maximizando la calidad de la ronda 1.

Flujo:
  evaluar_alcance → preguntar_lt_inicial → persistir_tanda → revisar_gi_final (HITL)
      → ejecutar_workers_paralelo (ronda 1 con respuesta del LT como contexto)
"""
from __future__ import annotations

import json
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_2.config import get_settings
from grafo_2.estado import Grafo2Estado
from grafo_2.prompts.agentes import PREGUNTAS_INICIALES_LT_SYSTEM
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


async def preguntar_lt_inicial(estado: Grafo2Estado) -> dict[str, Any]:
    """Nodo: genera preguntas iniciales al LT antes de la ronda 1 de workers.

    Produce una tanda de preguntas sobre decisiones técnicas clave (stack, infra, SLAs,
    restricciones de equipo, etc.) que solo el LT puede responder.
    El resultado se persiste en `aportes_ronda` como `{"sub_critico_preguntas_lt": [...]}` 
    para que `persistir_tanda` las procese normalmente.
    """
    feature_id = estado["feature_id"]
    gi_borrador = estado.get("gi_borrador") or {}
    plan_activacion = estado.get("plan_activacion", [])
    workers_activos = estado.get("workers_activos", [])
    tipo_desarrollo = estado.get("tipo_desarrollo", "GREENFIELD")
    adrs_contexto = estado.get("adrs_contexto", [])

    log = logger.bind(feature_id=feature_id, nodo="preguntar_lt_inicial")
    log.info("preguntar_lt_inicial.INICIO")

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload={
                "nodo": "preguntar_lt_inicial",
                "ronda": 0,
                "mensaje": "Preparando preguntas técnicas iniciales para el LT...",
            },
        ),
    )

    user_content = (
        f"Feature ID: {feature_id}\n"
        f"Tipo de desarrollo: {tipo_desarrollo}\n"
        f"Workers técnicos activados: {workers_activos}\n\n"
        f"Plan de activación:\n{json.dumps(plan_activacion, ensure_ascii=False, indent=2)}\n\n"
        f"GI Borrador (elicitación funcional completa del Grafo 1):\n"
        f"{json.dumps(gi_borrador, ensure_ascii=False, indent=2)}\n\n"
        + (
            f"ADRs de referencia existentes ({len(adrs_contexto)}):\n"
            f"{json.dumps(adrs_contexto[:5], ensure_ascii=False, indent=2)}\n\n"
            if adrs_contexto else ""
        )
    )

    try:
        llm = _build_llm()
        response = await llm.ainvoke([
            SystemMessage(content=PREGUNTAS_INICIALES_LT_SYSTEM),
            HumanMessage(content=user_content),
        ])
        raw = response.content if isinstance(response.content, str) else str(response.content)
        result = _parse_resultado(raw, log)

        preguntas: list[dict[str, Any]] = result.get("preguntas", [])
        resumen: str = result.get("resumen", "")

        if not preguntas:
            # Fallback: preguntas genéricas sobre decisiones técnicas comunes
            preguntas = [
                {
                    "id": "lt-init-1",
                    "area": "STACK",
                    "texto": "¿Cuál es el stack tecnológico obligatorio para esta feature (lenguaje, framework, BD)?",
                    "contexto": "Define el marco técnico en el que trabajarán todos los workers.",
                },
                {
                    "id": "lt-init-2",
                    "area": "INFRA",
                    "texto": "¿Hay restricciones de infraestructura existente que apliquen (cloud provider, Kubernetes, límite de servicios)?",
                    "contexto": "Condiciona las decisiones de deploy, escalabilidad y rollback.",
                },
                {
                    "id": "lt-init-3",
                    "area": "SLA",
                    "texto": "¿Cuál es el nivel de disponibilidad requerido (99.9%, 99.99%) y el presupuesto de latencia p95?",
                    "contexto": "Los NFRs numéricos son obligatorios para el GI Final.",
                },
            ]
            resumen = "Preguntas genéricas sobre stack, infra y SLAs (fallback por parse error)."

        log.info("preguntar_lt_inicial.COMPLETADO", n_preguntas=len(preguntas))

        # Emitir broadcast con el resumen de preguntas iniciales
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.WORKER_APORTE,
                feature_id=feature_id,
                payload={
                    "subagente": "PREGUNTAS_INICIALES_LT",
                    "ronda": 0,
                    "analisis": resumen,
                    "preguntasGeneradas": preguntas,
                    "itemsAbiertos": [],
                    "itemsCerrados": [],
                    "completitudTotal": False,
                },
            ),
        )

        # Exponer preguntas como `sub_critico_preguntas_lt` para que `persistir_tanda`
        # las procese con exactamente la misma lógica que usa en rondas normales.
        # ronda_actual = 0 → cuando ejecutar_workers_paralelo arranque hará 0+1 = ronda 1.
        return {
            "aportes_ronda": [{"sub_critico_preguntas_lt": preguntas}],
            "items_abiertos": [p["texto"] for p in preguntas],
            "ronda_actual": 0,
        }

    except Exception as exc:
        log.error("preguntar_lt_inicial.ERROR", error=str(exc), exc_info=True)
        # En caso de error, generar preguntas de fallback para no bloquear el grafo
        preguntas_fallback = [
            {
                "id": "lt-init-fallback",
                "area": "STACK",
                "texto": "¿Cuál es el stack tecnológico y las restricciones de infraestructura para esta feature?",
                "contexto": "Información base para que los workers técnicos puedan trabajar.",
            }
        ]
        return {
            "aportes_ronda": [{"sub_critico_preguntas_lt": preguntas_fallback}],
            "items_abiertos": [preguntas_fallback[0]["texto"]],
            "ronda_actual": 0,
        }


def _parse_resultado(raw: str, log: Any) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1]) if len(lines) > 2 else text
    try:
        import json
        return json.loads(text)
    except Exception as exc:
        log.warning("preguntar_lt_inicial.JSON_PARSE_ERROR", error=str(exc))
        return {"preguntas": [], "resumen": ""}
