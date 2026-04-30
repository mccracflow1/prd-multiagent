"""evaluar_alcance.py — Nodo 3 del Grafo 2.

El Orquestador analiza el GI Borrador + SE_DIAG + SE_COMP para:
1. Clasificar el tipo de desarrollo (GREENFIELD | BROWNFIELD | BROWNFIELD_PROBABLE)
2. Producir el plan de activación de workers (cuáles de los 8 corren)
"""
from __future__ import annotations

import json
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_2.config import get_settings
from grafo_2.estado import Grafo2Estado
from grafo_2.prompts.agentes import ORQUESTADOR_SYSTEM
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


async def evaluar_alcance(estado: Grafo2Estado) -> dict[str, Any]:
    """Nodo: clasifica el tipo de desarrollo y activa los workers necesarios."""
    feature_id = estado["feature_id"]
    gi_borrador = estado.get("gi_borrador") or {}
    se_diag = estado.get("se_diag") or {}
    se_comp = estado.get("se_comp") or {}
    adrs = estado.get("adrs_contexto", [])
    log = logger.bind(feature_id=feature_id, nodo="evaluar_alcance")

    log.info("evaluar_alcance.INICIO")
    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload={"nodo": "evaluar_alcance", "mensaje": "Evaluando alcance técnico y activando workers..."},
        ),
    )

    user_content = (
        f"Feature ID: {feature_id}\n\n"
        f"GI Borrador (producido por Grafo 1):\n{json.dumps(gi_borrador, ensure_ascii=False, indent=2)}\n\n"
        f"SE_DIAG (referencia):\n{json.dumps(se_diag, ensure_ascii=False, indent=2)}\n\n"
        f"SE_COMP (referencia):\n{json.dumps(se_comp, ensure_ascii=False, indent=2)}\n\n"
        f"ADRs de contexto ({len(adrs)} registros):\n{json.dumps(adrs[:10], ensure_ascii=False, indent=2)}\n\n"
        "Produce el JSON de plan de activación de workers técnicos."
    )

    try:
        llm = _build_llm()
        response = await llm.ainvoke([
            SystemMessage(content=ORQUESTADOR_SYSTEM),
            HumanMessage(content=user_content),
        ])
        raw = response.content if isinstance(response.content, str) else str(response.content)
        plan = _parse_plan(raw, feature_id, log)

        workers_activos = plan.get("workersActivos", [
            "SUB_ARQUITECTO", "SUB_FUNCIONAL", "SUB_DATOS",
            "SUB_INTEGRACIONES", "SUB_PERFORMANCE", "SUB_DEVOPS",
            "SUB_RIESGOS", "SUB_DEUDA",
        ])
        tipo_desarrollo = plan.get("tipoDesarrollo", "GREENFIELD")

        log.info(
            "evaluar_alcance.COMPLETADO",
            workers_activos=len(workers_activos),
            tipo_desarrollo=tipo_desarrollo,
        )

        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.PLAN_ACTIVACION_LISTO,
                feature_id=feature_id,
                payload={
                    "tipoDesarrollo": tipo_desarrollo,
                    "workersActivos": workers_activos,
                    "planActivacion": plan.get("planActivacion", []),
                },
            ),
        )

        return {
            "plan_activacion": plan.get("planActivacion", []),
            "workers_activos": workers_activos,
            "tipo_desarrollo": tipo_desarrollo,
            "fase_actual": "LOOP",
        }

    except Exception as exc:
        log.error("evaluar_alcance.ERROR", error=str(exc), exc_info=True)
        # Fallback: activar todos los workers
        workers_default = [
            "SUB_ARQUITECTO", "SUB_FUNCIONAL", "SUB_DATOS",
            "SUB_INTEGRACIONES", "SUB_PERFORMANCE", "SUB_DEVOPS",
            "SUB_RIESGOS", "SUB_DEUDA",
        ]
        return {
            "plan_activacion": [],
            "workers_activos": workers_default,
            "tipo_desarrollo": "GREENFIELD",
            "fase_actual": "LOOP",
        }


def _parse_plan(raw: str, feature_id: str, log: Any) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1]) if len(lines) > 2 else text
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        log.warning("evaluar_alcance.JSON_PARSE_ERROR")
        return {
            "featureId": feature_id,
            "tipoDesarrollo": "GREENFIELD",
            "planActivacion": [],
            "workersActivos": [
                "SUB_ARQUITECTO", "SUB_FUNCIONAL", "SUB_DATOS",
                "SUB_INTEGRACIONES", "SUB_PERFORMANCE", "SUB_DEVOPS",
                "SUB_RIESGOS", "SUB_DEUDA",
            ],
        }
