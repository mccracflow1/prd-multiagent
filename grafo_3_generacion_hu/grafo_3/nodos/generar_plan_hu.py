"""generar_plan_hu.py — Nodo 3 del Grafo 3: Sub Planificador genera el plan de HUs.

Analiza el GI Final y el GI Borrador para producir un plan de desarrollo
organizado por componentes, con workers responsables asignados.
"""
from __future__ import annotations

import json
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_3.config import get_settings
from grafo_3.estado import Grafo3Estado
from grafo_3.prompts.agentes import SUB_PLANIFICADOR_SYSTEM
from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_3.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

_WORKERS_VALIDOS = {
    "SUB_BACKEND", "SUB_FRONTEND", "SUB_DATOS",
    "SUB_INTEGRACIONES", "SUB_DEVOPS", "SUB_SEGURIDAD",
}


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


async def generar_plan_hu(estado: Grafo3Estado) -> dict[str, Any]:
    """Nodo: el Sub Planificador analiza el GI Final y genera el plan de HUs."""
    feature_id = estado["feature_id"]
    gi_final = estado.get("gi_final") or {}
    gi_borrador = estado.get("gi_borrador") or {}
    adrs = estado.get("adrs_contexto", [])
    ajustes_plan_po = estado.get("ajustes_plan_po")  # Si el PO rechazó el plan anterior

    log = logger.bind(feature_id=feature_id, nodo="generar_plan_hu")
    log.info("generar_plan_hu.INICIO", tiene_ajustes=ajustes_plan_po is not None)

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload={"nodo": "generar_plan_hu", "mensaje": "Sub Planificador generando plan de HUs..."},
        ),
    )

    user_content = (
        f"Feature ID: {feature_id}\n\n"
        f"GI Final (especificación técnica completa):\n{json.dumps(gi_final, ensure_ascii=False, indent=2)}\n\n"
        f"GI Borrador (elicitación funcional):\n{json.dumps(gi_borrador, ensure_ascii=False, indent=2)}\n\n"
        f"ADRs de referencia ({len(adrs)} registros):\n{json.dumps(adrs[:6], ensure_ascii=False, indent=2)}\n\n"
        "Genera el plan de HUs para esta feature."
    )

    if ajustes_plan_po:
        user_content += (
            f"\n\nFEEDBACK DEL PO AL PLAN ANTERIOR (DEBES INCORPORARLO):\n{ajustes_plan_po}\n"
            "Ajusta el plan según el feedback. NO repitas los mismos componentes que el PO rechazó."
        )

    try:
        llm = _build_llm()
        response = await llm.ainvoke([
            SystemMessage(content=SUB_PLANIFICADOR_SYSTEM),
            HumanMessage(content=user_content),
        ])
        raw = response.content if isinstance(response.content, str) else str(response.content)
        plan = _parse_plan(raw, feature_id, log)

        componentes = plan.get("componentes", [])
        total_hus = plan.get("total_hus_estimadas", sum(c.get("hus_estimadas", 0) for c in componentes))
        workers_activos = list({c.get("worker", "") for c in componentes if c.get("worker") in _WORKERS_VALIDOS})

        log.info(
            "generar_plan_hu.COMPLETADO",
            n_componentes=len(componentes),
            total_hus=total_hus,
            workers=workers_activos,
        )

        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.PLAN_HU_LISTO,
                feature_id=feature_id,
                payload={
                    "n_componentes": len(componentes),
                    "total_hus_estimadas": total_hus,
                    "workers_activos": workers_activos,
                    "plan": plan,
                },
            ),
        )

        return {
            "plan_desarrollo": {
                "objetivos": plan.get("objetivos", []),
                "componentes": componentes,
            },
            "total_hus_estimadas": total_hus,
            "workers_activos": workers_activos,
            "ajustes_plan_po": None,  # consumido
            "po_rechazo_plan": False,
            "fase_actual": "PLANIFICANDO",
        }

    except Exception as exc:
        log.error("generar_plan_hu.ERROR", error=str(exc), exc_info=True)
        # Fallback: plan genérico con todos los workers
        return {
            "plan_desarrollo": {
                "objetivos": ["Implementar la feature según el GI Final"],
                "componentes": [
                    {"nombre": "Backend", "descripcion": "Lógica de negocio", "worker": "SUB_BACKEND", "hus_estimadas": 4, "areas_funcionales": []},
                    {"nombre": "Frontend", "descripcion": "Interfaz de usuario", "worker": "SUB_FRONTEND", "hus_estimadas": 3, "areas_funcionales": []},
                ],
            },
            "total_hus_estimadas": 7,
            "workers_activos": ["SUB_BACKEND", "SUB_FRONTEND"],
            "ajustes_plan_po": None,
            "po_rechazo_plan": False,
            "fase_actual": "PLANIFICANDO",
        }


def _parse_plan(raw: str, feature_id: str, log: Any) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1]) if len(lines) > 2 else text
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        log.warning("generar_plan_hu.JSON_PARSE_ERROR")
        return {
            "objetivos": [],
            "componentes": [],
            "total_hus_estimadas": 0,
            "justificacion": f"Error al parsear plan. Raw: {raw[:200]}",
        }
