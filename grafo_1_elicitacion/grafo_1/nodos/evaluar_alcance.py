"""evaluar_alcance.py — Evalúa el alcance de la feature y produce el plan de activación.

Nodo 3 del Grafo 1. LLM call via Azure OpenAI.
- Lee SE_DIAG + SE_COMP del estado
- Llama al LLM con el prompt EVALUAR_ALCANCE_SYSTEM
- Parsea el JSON del plan de activación
- Persiste en MCP via mcp_sesion.upsert_plan_activacion
- Emite SSE PLAN_ACTIVACION_LISTO al portal
"""
from __future__ import annotations

import json

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_1.config import get_settings
from grafo_1.estado import Grafo1Estado
from grafo_1.herramientas.mcp_sesion import upsert_plan_activacion
from grafo_1.prompts.agentes import EVALUAR_ALCANCE_SYSTEM
from grafo_1.transporte.evento_ws import TipoEventoWS, build_evento, payload_grafo_error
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


async def evaluar_alcance(estado: Grafo1Estado) -> dict:  # type: ignore[type-arg]
    """Nodo 3: evalúa el alcance y produce el plan de activación de workers."""
    feature_id = estado["feature_id"]
    log = logger.bind(feature_id=feature_id, nodo="evaluar_alcance")

    if estado.get("fase_actual") == "ERROR":
        return {}

    log.info("evaluar_alcance.INICIO")

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload={"nodo": "evaluar_alcance", "mensaje": "Evaluando alcance de la feature..."},
        ),
    )

    try:
        se_diag = estado.get("se_diag") or {}
        se_comp = estado.get("se_comp") or {}
        adrs = estado.get("adrs_contexto") or []

        user_msg = (
            f"Feature ID: {feature_id}\n\n"
            f"SE_DIAG (Diagnóstico del Grafo 0):\n{json.dumps(se_diag, ensure_ascii=False, indent=2)}\n\n"
            f"SE_COMP (Comprensión del Grafo 0):\n{json.dumps(se_comp, ensure_ascii=False, indent=2)}\n\n"
            f"ADRs contextuales ({len(adrs)} registros — solo referencia):\n"
            + (json.dumps(adrs[:5], ensure_ascii=False, indent=2) if adrs else "[]")
        )

        llm = _build_llm()
        response = await llm.ainvoke([
            SystemMessage(content=EVALUAR_ALCANCE_SYSTEM),
            HumanMessage(content=user_msg),
        ])

        raw = response.content if isinstance(response.content, str) else str(response.content)
        plan = _parse_plan(raw, feature_id, log)

        # Persistir plan en MCP para trazabilidad
        await upsert_plan_activacion(feature_id, plan.get("planActivacion", []))

        workers_activos = plan.get("workersActivos", [])
        plan_activacion = plan.get("planActivacion", [])

        log.info(
            "evaluar_alcance.COMPLETADO",
            workers_activos=workers_activos,
            n_workers_activos=len(workers_activos),
        )

        # Emitir el plan al portal
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.PLAN_ACTIVACION_LISTO,
                feature_id=feature_id,
                payload={"planActivacion": plan_activacion, "workersActivos": workers_activos},
            ),
        )

        return {
            "plan_activacion": plan_activacion,
            "workers_activos": workers_activos,
            "ronda_actual": 0,
            "fase_actual": "LOOP",
        }

    except Exception as exc:
        log.error("evaluar_alcance.ERROR", error=str(exc), exc_info=True)
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                feature_id=feature_id,
                payload=payload_grafo_error(
                    nodo="evaluar_alcance",
                    error=str(exc),
                    reintentos=3,
                ),
            ),
        )
        return {"fase_actual": "ERROR", "error_mensaje": str(exc)}


def _parse_plan(raw: str, feature_id: str, log: structlog.stdlib.BoundLogger) -> dict:  # type: ignore[type-arg]
    """Parsea el JSON del plan de activación desde la respuesta del LLM."""
    # Limpiar markdown code fences si las hay
    text = raw.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1]) if len(lines) > 2 else text

    try:
        plan = json.loads(text)
        if "featureId" not in plan:
            plan["featureId"] = feature_id
        return plan
    except json.JSONDecodeError as exc:
        log.error("evaluar_alcance.JSON_PARSE_ERROR", error=str(exc), raw_preview=raw[:200])
        # Fallback: activar todos los workers
        workers = ["SUB_FUNCIONAL", "SUB_UX", "SUB_DATOS", "SUB_IMPACTO", "SUB_LEGAL", "SUB_PO", "SUB_LT", "SUB_CONTEXTO"]
        return {
            "featureId": feature_id,
            "planActivacion": [
                {"worker": w, "estado": "ACTIVO", "justificacion": "Activado por fallback (error de parseo)"}
                for w in workers
            ],
            "workersActivos": workers,
            "ronda": 0,
        }
