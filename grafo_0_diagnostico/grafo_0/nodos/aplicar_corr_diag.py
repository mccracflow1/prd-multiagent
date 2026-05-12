"""Nodo: aplicar_corr_diag — actualiza SE_DIAG incorporando correcciones del PO (Fase 0).

Spec: T029
- LLM call que toma el SE_DIAG existente, las correcciones del PO y el contexto del proyecto
- Actualiza correccionesPO e incrementa version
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
from grafo_0.prompts.orquestador import SYSTEM_PROMPT_FASE_0, cuerpo_artefacto, proyectar_adrs
from grafo_0.schemas import SeDiag
from grafo_0.transporte.evento_ws import TipoEventoWS, build_evento, payload_analizando
from grafo_0.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

_FEATURE_CAMPOS_CONTEXTO = {"titulo_idea", "descripcion_idea", "estado_flujo_feature"}
_COMPONENTE_CAMPOS_CONTEXTO = {"nombre", "responsabilidad", "feature_titulo"}


async def aplicar_corr_diag(estado: Grafo0Estado) -> dict[str, Any]:
    """Nodo LangGraph: actualiza SE_DIAG incorporando correcciones del PO.

    Flujo:
    1. Lee se_diag existente, correcciones_diag y contexto del proyecto del estado
    2. Invoca LLM con output estructurado SeDiag incorporando las correcciones
    3. Fuerza feature_id, correccionesPO e incrementa version
    4. Retorna dict con se_diag actualizado

    Si el LLM falla, la excepción se propaga al RetryPolicy del grafo.
    Después de 3 intentos fallidos el grafo lanza y el lanzador emite GRAFO_ERROR.
    """
    feature_id = estado["feature_id"]
    se_diag_actual = estado.get("se_diag") or {}
    correcciones = estado.get("correcciones_diag") or ""
    adrs_contexto = estado.get("adrs_contexto", [])
    features_existentes = estado.get("features_existentes", [])
    componentes_proyecto = estado.get("componentes_proyecto", [])
    reintentos = estado.get("reintentos_llm", 0)

    # FR-020: usar título/descripción corregidos si el PO los actualizó
    titulo = estado.get("titulo_idea_actualizado") or estado.get("titulo_idea", "")
    descripcion = (
        estado.get("descripcion_idea_actualizada") or estado.get("descripcion_idea", "")
    )

    log = logger.bind(
        feature_id=feature_id,
        grafo="grafo_0",
        nodo="aplicar_corr_diag",
        fase="FASE_0",
    )
    log.info("aplicar_corr_diag.INICIADO")

    # Emitir ANALIZANDO (inicio de llamada LLM)
    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload=payload_analizando(nodo="aplicar_corr_diag", token=""),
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

    se_diag_json = json.dumps(cuerpo_artefacto(se_diag_actual), ensure_ascii=False, separators=(",", ":"))

    adrs_text = (
        json.dumps(proyectar_adrs(adrs_contexto), ensure_ascii=False, separators=(",", ":"))
        if adrs_contexto
        else "Sin ADRs registrados para este proyecto."
    )

    features_text = (
        json.dumps(
            [{k: v for k, v in f.items() if k in _FEATURE_CAMPOS_CONTEXTO} for f in features_existentes],
            ensure_ascii=False,
            separators=(",", ":"),
        )
        if features_existentes
        else "No hay otras features registradas en el proyecto."
    )

    componentes_text = (
        json.dumps(
            [{k: v for k, v in c.items() if k in _COMPONENTE_CAMPOS_CONTEXTO} for c in componentes_proyecto],
            ensure_ascii=False,
            separators=(",", ":"),
        )
        if componentes_proyecto
        else "No hay componentes técnicos definidos en el proyecto aún."
    )

    human_content = (
        f"Tienes el siguiente diagnóstico SE_DIAG generado previamente:\n\n"
        f"```json\n{se_diag_json}\n```\n\n"
        f"**Correcciones del PO** (incorporar obligatoriamente):\n{correcciones}\n\n"
        f"Contexto actualizado:\n"
        f"- Título: {titulo}\n"
        f"- Descripción: {descripcion}\n\n"
        f"**ADRs vigentes del proyecto**:\n{adrs_text}\n\n"
        f"**Otras features del proyecto (backlog)**:\n{features_text}\n\n"
        f"**Componentes técnicos definidos en el proyecto**:\n{componentes_text}\n\n"
        f"Genera un SE_DIAG actualizado que incorpore fielmente las correcciones."
    )

    messages = [
        SystemMessage(content=SYSTEM_PROMPT_FASE_0),
        HumanMessage(content=human_content),
    ]

    # LLM call — si falla, la excepción sube al RetryPolicy del grafo
    import time

    from grafo_0.observabilidad.metricas import grafo_tokens_total
    from grafo_0.observabilidad.trazas import get_tracer

    tracer = get_tracer()
    with tracer.start_as_current_span("llm.aplicar_corr_diag") as llm_span:
        llm_span.set_attribute("llm.model", settings.azure_openai_deployment)
        t_llm = time.monotonic()
        se_diag_nuevo: SeDiag = await structured_llm.ainvoke(messages)  # type: ignore[assignment]
        llm_duration_ms = round((time.monotonic() - t_llm) * 1000, 2)
        llm_span.set_attribute("llm.duration_ms", llm_duration_ms)
        llm_span.set_attribute("llm.tokens_used", 0)

    grafo_tokens_total.labels(grafo="grafo_0", nodo="aplicar_corr_diag").inc(1)

    # Garantizar campos correctos y versión incrementada
    version_actual = se_diag_actual.get("version", 1)
    se_diag_nuevo = se_diag_nuevo.model_copy(
        update={
            "feature_id": feature_id,
            "correccionesPO": correcciones,
            "version": version_actual + 1,
        }
    )

    log.info("aplicar_corr_diag.COMPLETADO", version=se_diag_nuevo.version)

    return {
        "se_diag": se_diag_nuevo.model_dump(),
        "reintentos_llm": reintentos,
    }
