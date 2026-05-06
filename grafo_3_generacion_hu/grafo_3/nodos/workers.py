"""workers.py — Workers especializados del Grafo 3: Generación de HU.

Workers:
  SUB_BACKEND      → HUs de lógica de negocio, APIs REST/GraphQL
  SUB_FRONTEND     → HUs de interfaz de usuario, componentes UX
  SUB_DATOS        → HUs de migraciones, esquemas, queries
  SUB_INTEGRACIONES → HUs de integraciones externas, contratos API
  SUB_DEVOPS       → HUs de infraestructura, CI/CD, observabilidad
  SUB_SEGURIDAD    → HUs de autenticación, autorización, compliance
"""
from __future__ import annotations

import asyncio
import json
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_3.config import get_settings
from grafo_3.estado import Grafo3Estado
from grafo_3.herramientas.mcp_hu import crear_hus_batch, limpiar_hus_plan
from grafo_3.observabilidad.metricas import generacion_workers_ejecutados_total, hus_generadas_total
from grafo_3.prompts.agentes import (
    SUB_BACKEND_SYSTEM,
    SUB_DATOS_SYSTEM,
    SUB_DEVOPS_SYSTEM,
    SUB_FRONTEND_SYSTEM,
    SUB_INTEGRACIONES_SYSTEM,
    SUB_SEGURIDAD_SYSTEM,
)
from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_3.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

_WORKER_PROMPTS: dict[str, str] = {
    "SUB_BACKEND": SUB_BACKEND_SYSTEM,
    "SUB_FRONTEND": SUB_FRONTEND_SYSTEM,
    "SUB_DATOS": SUB_DATOS_SYSTEM,
    "SUB_INTEGRACIONES": SUB_INTEGRACIONES_SYSTEM,
    "SUB_DEVOPS": SUB_DEVOPS_SYSTEM,
    "SUB_SEGURIDAD": SUB_SEGURIDAD_SYSTEM,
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


async def ejecutar_worker(
    worker_name: str,
    feature_id: str,
    plan_id: str,
    ronda: int,
    componente: dict[str, Any],
    gi_final: dict[str, Any],
    gi_borrador: dict[str, Any],
    adrs: list[dict[str, Any]],
    hus_previas: list[dict[str, Any]],
    hus_en_iteracion: list[str],
    comentarios_po: dict[str, str],
) -> dict[str, Any]:
    """Ejecuta un worker de generación de HU individual y retorna sus HUs."""
    log = logger.bind(feature_id=feature_id, worker=worker_name, ronda=ronda)

    componente_nombre = componente.get("nombre", worker_name)
    componente_descripcion = componente.get("descripcion", "")
    hus_estimadas = componente.get("hus_estimadas", 3)

    # Adaptar el system prompt con datos del componente
    system_template = _WORKER_PROMPTS.get(worker_name, "")
    if not system_template:
        log.error("ejecutar_worker.SISTEMA_PROMPT_NO_ENCONTRADO")
        return {"worker": worker_name, "ronda": ronda, "error": "Sistema prompt no encontrado", "historias": []}

    system_prompt = (
        system_template
        .replace("{componente_nombre}", componente_nombre)
        .replace("{componente_descripcion}", componente_descripcion)
    )

    log.info("ejecutar_worker.INICIO", componente=componente_nombre)

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload={
                "nodo": worker_name.lower(),
                "ronda": ronda,
                "mensaje": f"Generando HUs para {componente_nombre}...",
            },
        ),
    )

    # Construir contexto de usuario
    user_content = (
        f"Feature ID: {feature_id}\n"
        f"Ronda: {ronda}\n"
        f"Componente asignado: {componente_nombre} — {componente_descripcion}\n"
        f"HUs estimadas para este componente: {hus_estimadas}\n\n"
        f"GI Final (especificación técnica):\n{json.dumps(gi_final, ensure_ascii=False, indent=2)}\n\n"
    )

    if gi_borrador:
        reglas = gi_borrador.get("reglasNegocio", [])
        casos = gi_borrador.get("casosDeUso", [])
        if reglas:
            user_content += f"Reglas de negocio:\n{json.dumps(reglas, ensure_ascii=False, indent=2)}\n\n"
        if casos:
            user_content += f"Casos de uso:\n{json.dumps(casos, ensure_ascii=False, indent=2)}\n\n"

    if adrs:
        user_content += f"ADRs de referencia ({len(adrs)}):\n{json.dumps(adrs[:6], ensure_ascii=False, indent=2)}\n\n"

    if hus_previas:
        user_content += (
            f"HUs ya generadas en rondas previas (NO repetir):\n"
            + json.dumps([h.get("titulo", "") for h in hus_previas], ensure_ascii=False)
            + "\n\n"
        )

    if hus_en_iteracion and comentarios_po:
        user_content += "HUs en iteración por feedback del PO (MEJORAR):\n"
        for hu_id in hus_en_iteracion:
            comentario = comentarios_po.get(hu_id, "")
            if comentario:
                user_content += f"  - HU {hu_id}: {comentario}\n"
        user_content += "\n"

    user_content += f"Genera exactamente {hus_estimadas} HUs para el componente '{componente_nombre}'."

    try:
        llm = _build_llm()
        response = await llm.ainvoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_content),
        ])
        raw = response.content if isinstance(response.content, str) else str(response.content)
        resultado = _parse_resultado(raw, worker_name, ronda, log)

        historias_raw = resultado.get("historias", [])

        # Persistir HUs en MCP si hay plan_id
        hus_creadas: list[dict[str, Any]] = []
        if plan_id and historias_raw:
            try:
                # Enriquecer cada historia con worker, componente y orden fallback
                historias_enriquecidas = [
                    {
                        **h,
                        "worker_responsable": worker_name,
                        "componente_desarrollo": componente_nombre,
                        "orden": h.get("orden") or (i + 1),  # fallback posicional si el LLM omite el campo
                    }
                    for i, h in enumerate(historias_raw)
                ]
                hus_creadas = await crear_hus_batch(
                    plan_desarrollo_id=plan_id,
                    historias=historias_enriquecidas,
                )
                log.info("ejecutar_worker.HUS_PERSISTIDAS", n_hus=len(hus_creadas))
            except Exception as exc_mcp:
                log.warning("ejecutar_worker.HUS_PERSIST_ERROR", error=str(exc_mcp))
                hus_creadas = []

        for hu in hus_creadas:
            await ws_manager.broadcast(
                feature_id,
                build_evento(
                    tipo=TipoEventoWS.HU_GENERADA,
                    feature_id=feature_id,
                    payload={
                        "hu_id": hu.get("id", ""),
                        "titulo": hu.get("titulo", ""),
                        "worker": worker_name,
                        "componente": componente_nombre,
                    },
                ),
            )

        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.WORKER_COMPLETADO,
                feature_id=feature_id,
                payload={
                    "subagente": worker_name,
                    "ronda": ronda,
                    "componente": componente_nombre,
                    "n_hus": len(hus_creadas),
                    "analisis": resultado.get("analisis", ""),
                },
            ),
        )

        generacion_workers_ejecutados_total.labels(grafo="grafo_3", worker=worker_name.lower()).inc()
        hus_generadas_total.labels(grafo="grafo_3").inc(len(hus_creadas))

        return {
            "worker": worker_name,
            "componente": componente_nombre,
            "ronda": ronda,
            "hus": hus_creadas,
            "analisis": resultado.get("analisis", ""),
        }

    except Exception as exc:
        log.error("ejecutar_worker.ERROR", error=str(exc), exc_info=True)
        return {"worker": worker_name, "ronda": ronda, "error": str(exc), "hus": []}


def _parse_resultado(raw: str, worker_name: str, ronda: int, log: Any) -> dict[str, Any]:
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
            "historias": [],
            "analisis": f"Error de parseo: {raw[:100]}",
        }


# ---------------------------------------------------------------------------
# Nodo LangGraph
# ---------------------------------------------------------------------------

async def ejecutar_workers_paralelo(estado: Grafo3Estado) -> dict[str, Any]:
    """Nodo LangGraph: ejecuta los workers de HU en paralelo por componente."""
    feature_id = estado["feature_id"]
    ronda = estado.get("ronda_actual", 0) + 1
    plan_id = estado.get("plan_id") or ""
    plan_desarrollo = estado.get("plan_desarrollo") or {}
    componentes = plan_desarrollo.get("componentes", [])
    workers_activos = estado.get("workers_activos", [])
    workers_con_items = estado.get("workers_con_items_abiertos", [])
    gi_final = estado.get("gi_final") or {}
    gi_borrador = estado.get("gi_borrador") or {}
    adrs = estado.get("adrs_contexto", [])
    hus_previas = estado.get("hus_generadas", [])
    hus_en_iteracion = estado.get("hus_en_iteracion", [])
    comentarios_po = estado.get("comentarios_po") or {}

    log = logger.bind(feature_id=feature_id, ronda=ronda, nodo="ejecutar_workers_paralelo")
    log.info("ejecutar_workers_paralelo.INICIO")

    # Limpieza MANDATORIA antes de generar: si falla tras los 3 reintentos de tenacity,
    # la excepción propaga y los workers NO corren, evitando HUs duplicadas en DB.
    if not plan_id:
        raise ValueError("ejecutar_workers_paralelo: plan_id vacío, no se puede garantizar limpieza previa")
    eliminadas = await limpiar_hus_plan(plan_id)
    log.info("ejecutar_workers_paralelo.PLAN_LIMPIADO", eliminadas=eliminadas, ronda=ronda)

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.RONDA_INICIADA,
            feature_id=feature_id,
            payload={"ronda": ronda, "workersActivos": workers_activos},
        ),
    )

    # Ronda 1: todos los workers activos; rondas siguientes: solo los con items abiertos
    if ronda == 1:
        componentes_a_ejecutar = componentes
    else:
        componentes_a_ejecutar = [
            c for c in componentes
            if c.get("worker") in workers_con_items
        ] or componentes

    log.info("ejecutar_workers_paralelo.COMPONENTES", n=len(componentes_a_ejecutar))

    tasks = [
        ejecutar_worker(
            worker_name=c.get("worker", "SUB_BACKEND"),
            feature_id=feature_id,
            plan_id=plan_id,
            ronda=ronda,
            componente=c,
            gi_final=gi_final,
            gi_borrador=gi_borrador,
            adrs=adrs,
            hus_previas=hus_previas,
            hus_en_iteracion=hus_en_iteracion,
            comentarios_po=comentarios_po,
        )
        for c in componentes_a_ejecutar
    ]

    aportes = list(await asyncio.gather(*tasks, return_exceptions=False))

    # Recolectar todas las HUs generadas en esta ronda
    hus_ronda: list[dict[str, Any]] = []
    for aporte in aportes:
        if isinstance(aporte, dict):
            hus_ronda.extend(aporte.get("hus", []))

    from grafo_3.observabilidad.metricas import generacion_rondas_total
    generacion_rondas_total.labels(grafo="grafo_3").inc()

    # Siempre usar solo hus_ronda: la DB fue limpiada antes de generar,
    # así que hus_previas en estado es obsoleto.
    hus_acumuladas = hus_ronda

    return {
        "ronda_actual": ronda,
        "aportes_ronda": aportes,
        "hus_generadas": hus_acumuladas,
        "hus_en_iteracion": [],      # Reset
        "comentarios_po": {},        # Reset
        "po_solicito_iteracion": False,
        "fase_actual": "GENERANDO",
    }
