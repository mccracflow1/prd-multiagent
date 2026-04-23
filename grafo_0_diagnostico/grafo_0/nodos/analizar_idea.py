"""Nodo: analizar_idea — genera SE_DIAG via LLM con output estructurado.

Spec: T020
- LLM call con SYSTEM_PROMPT + payload TOON (título + descripción + ADRs)
- Output validado por SeDiag (Pydantic v2) antes de retornar al grafo
- RetryPolicy(max_attempts=3) configurado en grafo.py (no aquí)
- Emite tokens ANALIZANDO via WebSocket (streaming)
"""
from __future__ import annotations

import json
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_0.config import get_settings
from grafo_0.estado import Grafo0Estado
from grafo_0.prompts.orquestador import SYSTEM_PROMPT_FASE_0, proyectar_adrs
from grafo_0.schemas import SeDiag
from grafo_0.transporte.evento_ws import TipoEventoWS, build_evento, payload_analizando
from grafo_0.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def analizar_idea(estado: Grafo0Estado) -> dict[str, Any]:
    """Nodo LangGraph: genera SE_DIAG via LLM.

    Flujo:
    1. Construye prompt con título, descripción y ADRs del contexto
    2. Invoca LLM con output estructurado SeDiag
    3. Fuerza feature_id correcto en el resultado
    4. Retorna dict con se_diag (serializado) y fase_actual="FASE_0"

    Si el LLM falla, la excepción se propaga al RetryPolicy del grafo.
    Después de 3 intentos fallidos el grafo lanza y el lanzador emite GRAFO_ERROR.
    """
    feature_id = estado["feature_id"]
    titulo = estado.get("titulo_idea", "")
    descripcion = estado.get("descripcion_idea", "")
    adrs_contexto = estado.get("adrs_contexto", [])
    reintentos = estado.get("reintentos_llm", 0)

    log = logger.bind(feature_id=feature_id, grafo="grafo_0", nodo="analizar_idea", fase="FASE_0")
    log.info("analizar_idea.INICIADO")

    # Emitir ANALIZANDO (inicio de llamada LLM)
    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload=payload_analizando(nodo="analizar_idea", token=""),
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
    structured_llm = llm.with_structured_output(SeDiag)

    adrs_text = (
        json.dumps(proyectar_adrs(adrs_contexto), ensure_ascii=False, separators=(",", ":"))
        if adrs_contexto
        else "Sin ADRs registrados para este proyecto."
    )

    correcciones = estado.get("correcciones_diag")
    correcciones_section = ""
    if correcciones:
        correcciones_section = (
            f"\n\n## Correcciones del PO (incorporar obligatoriamente)\n{correcciones}"
        )

    human_content = (
        f"Analiza la siguiente idea de feature y produce el diagnóstico SE_DIAG.\n\n"
        f"**Título**: {titulo}\n"
        f"**Descripción**: {descripcion}\n\n"
        f"**ADRs vigentes del proyecto**:\n{adrs_text}"
        f"{correcciones_section}\n\n"
        f"El campo `feature_id` en tu respuesta debe ser exactamente: `{feature_id}`"
    )

    messages = [
        SystemMessage(content=SYSTEM_PROMPT_FASE_0),
        HumanMessage(content=human_content),
    ]

    # LLM call — si falla, la excepción sube al RetryPolicy del grafo
    # T053: OTel span wrapping LLM call
    import time

    from grafo_0.observabilidad.metricas import grafo_tokens_total
    from grafo_0.observabilidad.trazas import get_tracer

    tracer = get_tracer()
    with tracer.start_as_current_span("llm.analizar_idea") as llm_span:
        llm_span.set_attribute("llm.model", settings.azure_openai_deployment)
        t_llm = time.monotonic()
        se_diag: SeDiag = await structured_llm.ainvoke(messages)  # type: ignore[assignment]
        llm_duration_ms = round((time.monotonic() - t_llm) * 1000, 2)
        llm_span.set_attribute("llm.duration_ms", llm_duration_ms)
        # tokens_used not available from with_structured_output (returns Pydantic model directly)
        llm_span.set_attribute("llm.tokens_used", 0)

    grafo_tokens_total.labels(grafo="grafo_0", nodo="analizar_idea").inc(1)  # count invocations

    # Garantizar feature_id correcto (el LLM puede equivocarse)
    se_diag = se_diag.model_copy(update={"feature_id": feature_id})

    log.info("analizar_idea.COMPLETADO")

    return {
        "se_diag": se_diag.model_dump(),
        "fase_actual": "FASE_0",
        "reintentos_llm": reintentos,
    }
