"""Nodo: elaborar_comprension — genera SE_COMP via LLM con output estructurado (Fase 1).

Spec: T035
- LLM call usando SE_DIAG confirmado + SYSTEM_PROMPT → produce SE_COMP (5 dimensiones)
- Output validado por SeComp Pydantic schema (SC-010: 4 campos obligatorios no vacíos)
- RetryPolicy(max_attempts=3) configurado en grafo.py (no aquí)
- Emite ANALIZANDO via WebSocket
"""
from __future__ import annotations

import json
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_0.config import get_settings
from grafo_0.estado import Grafo0Estado
from grafo_0.prompts.orquestador import SYSTEM_PROMPT
from grafo_0.schemas import SeComp
from grafo_0.transporte.evento_ws import TipoEventoWS, build_evento, payload_analizando
from grafo_0.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def elaborar_comprension(estado: Grafo0Estado) -> dict[str, Any]:
    """Nodo LangGraph: genera SE_COMP via LLM a partir del SE_DIAG confirmado.

    Flujo:
    1. Lee SE_DIAG confirmado y contexto de la idea del estado
    2. Invoca LLM con output estructurado SeComp (SC-010: 4 campos no vacíos)
    3. Fuerza feature_id correcto
    4. Retorna dict con se_comp (serializado) y fase_actual="FASE_1"

    Si el LLM falla, la excepción se propaga al RetryPolicy del grafo.
    """
    feature_id = estado["feature_id"]
    # FR-020: preferir título/descripción actualizados si el PO los corrigió
    titulo = estado.get("titulo_idea_actualizado") or estado.get("titulo_idea", "")
    descripcion = (
        estado.get("descripcion_idea_actualizada") or estado.get("descripcion_idea", "")
    )
    se_diag = estado.get("se_diag") or {}
    reintentos = estado.get("reintentos_llm", 0)

    log = logger.bind(
        feature_id=feature_id,
        grafo="grafo_0",
        nodo="elaborar_comprension",
        fase="FASE_1",
    )
    log.info("elaborar_comprension.INICIADO")

    # Emitir ANALIZANDO
    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload=payload_analizando(nodo="elaborar_comprension", token=""),
        ),
    )

    settings = get_settings()
    llm = AzureChatOpenAI(
        azure_deployment=settings.azure_openai_deployment,
        azure_endpoint=settings.azure_openai_endpoint,
        api_key=settings.azure_openai_api_key,  # type: ignore[arg-type]
        api_version=settings.openai_api_version,
        temperature=0.2,
    )
    structured_llm = llm.with_structured_output(SeComp)

    se_diag_json = json.dumps(se_diag, ensure_ascii=False, indent=2)

    human_content = (
        f"Basándote en el diagnóstico SE_DIAG confirmado por el PO, elabora una "
        f"comprensión completa SE_COMP.\n\n"
        f"**Feature ID**: {feature_id}\n"
        f"**Título**: {titulo}\n"
        f"**Descripción**: {descripcion}\n\n"
        f"**Diagnóstico aprobado (SE_DIAG)**:\n```json\n{se_diag_json}\n```\n\n"
        f"Genera un SE_COMP con los 5 campos obligatorios completos y no vacíos:\n"
        f"- queSeVaAConstruir (mínimo 20 caracteres)\n"
        f"- objetivoNegocio (mínimo 20 caracteres)\n"
        f"- valorEntregado (mínimo 10 caracteres)\n"
        f"- alcance (mínimo 10 caracteres)\n"
        f"- fueraDeAlcance (opcional)\n\n"
        f"El campo `feature_id` debe ser exactamente: `{feature_id}`\n"
        f"NINGUNO de los 4 campos obligatorios puede estar vacío."
    )

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=human_content),
    ]

    # LLM call — si falla, la excepción sube al RetryPolicy del grafo
    # T053: OTel span wrapping LLM call
    import time

    from grafo_0.observabilidad.metricas import grafo_tokens_total
    from grafo_0.observabilidad.trazas import get_tracer

    tracer = get_tracer()
    with tracer.start_as_current_span("llm.elaborar_comprension") as llm_span:
        llm_span.set_attribute("llm.model", settings.azure_openai_deployment)
        t_llm = time.monotonic()
        se_comp: SeComp = await structured_llm.ainvoke(messages)  # type: ignore[assignment]
        llm_duration_ms = round((time.monotonic() - t_llm) * 1000, 2)
        llm_span.set_attribute("llm.duration_ms", llm_duration_ms)
        llm_span.set_attribute("llm.tokens_used", 0)

    grafo_tokens_total.labels(grafo="grafo_0", nodo="elaborar_comprension").inc(1)

    # Garantizar feature_id correcto
    se_comp = se_comp.model_copy(update={"feature_id": feature_id})

    log.info("elaborar_comprension.COMPLETADO")

    return {
        "se_comp": se_comp.model_dump(),
        "fase_actual": "FASE_1",
        "reintentos_llm": reintentos,
    }
