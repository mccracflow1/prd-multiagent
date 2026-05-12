"""ejecutar_generacion_paralela.py — Corre los 7 workers de sección + Sub Consistencia en paralelo.

Flujo:
  1. Determinar qué workers correr (todos o solo workers_afectados)
  2. Construir prompt de contexto compartido
  3. Ejecutar workers en paralelo vía asyncio.gather
  4. Ejecutar Sub Consistencia en paralelo con los workers
  5. Retornar secciones nuevas + mapa de conflictos crudo
"""
from __future__ import annotations

import asyncio
import json
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_4.config import settings
from grafo_4.estado import Grafo4Estado
from grafo_4.observabilidad.metricas import generacion_rondas_total, generacion_workers_ejecutados_total
from grafo_4.prompts.agentes import (
    SYSTEM_SUB_CONSISTENCIA,
    TODOS_LOS_WORKERS,
    WORKER_PROMPTS,
)
from grafo_4.transporte.evento_ws import (
    TipoEventoWS,
    build_evento,
    payload_ronda_iniciada,
    payload_worker_completado,
)
from grafo_4.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


def _build_llm() -> AzureChatOpenAI:
    return AzureChatOpenAI(
        azure_endpoint=settings.azure_openai_endpoint,
        api_key=settings.azure_openai_api_key,
        api_version=settings.openai_api_version,
        azure_deployment=settings.azure_openai_deployment,
        temperature=0.3,
        max_retries=3,
    )


def _build_resumen_prds_existentes(prds_existentes: list[dict]) -> str:
    """Genera un resumen estructurado de los PRDs ya aprobados del feature.

    El resumen lista por PRD: las HUs cubiertas y los elementos clave definidos
    (endpoints, entidades, componentes) para que cada worker evite duplicarlos.
    """
    if not prds_existentes:
        return "No hay PRDs anteriores aprobados para este feature."

    lineas: list[str] = []
    for prd in prds_existentes:
        prd_id = prd.get("id", "?")
        titulo = prd.get("titulo", "Sin título")
        hu_ids = prd.get("hu_ids", [])
        contenido = prd.get("contenido_markdown", "") or ""

        hu_ids_text = ", ".join(hu_ids) if hu_ids else "no especificadas"
        # Truncar el contenido para no saturar el contexto (primeras 800 chars)
        contenido_preview = contenido[:800].strip()
        if len(contenido) > 800:
            contenido_preview += "\n[... contenido truncado, ver PRD completo ...]"

        lineas.append(
            f"### PRD: {titulo} (id: {prd_id})\n"
            f"**HUs cubiertas:** {hu_ids_text}\n\n"
            f"**Resumen de contenido:**\n{contenido_preview}\n"
        )

    return "\n---\n".join(lineas)


def _build_contexto_compartido(estado: Grafo4Estado) -> str:
    """Construye el bloque de contexto que reciben todos los workers."""
    hus = estado.get("hus_seleccionadas", [])
    gi_borrador = estado.get("gi_borrador") or {}
    gi_final = estado.get("gi_final") or {}
    plan = estado.get("plan_desarrollo") or {}
    adrs = estado.get("adrs_contexto", [])
    prds_existentes = estado.get("prds_existentes", [])
    comentarios_lt = estado.get("comentarios_lt", {})
    notas_reconstruir = estado.get("notas_reconstruir")

    hus_text = json.dumps(hus, ensure_ascii=False, indent=2)

    gi_borrador_text = (
        json.dumps(gi_borrador.get("contenido", gi_borrador), ensure_ascii=False, indent=2)
        if gi_borrador else "No disponible"
    )
    gi_final_text = (
        json.dumps(gi_final.get("contenido", gi_final), ensure_ascii=False, indent=2)
        if gi_final else "No disponible"
    )
    plan_text = (
        json.dumps(plan, ensure_ascii=False, indent=2)
        if plan else "No disponible"
    )
    adrs_text = json.dumps(adrs, ensure_ascii=False, indent=2) if adrs else "No hay ADRs relevantes"
    prds_text = _build_resumen_prds_existentes(prds_existentes)

    notas_text = ""
    if notas_reconstruir:
        notas_text = f"\n\n## NOTAS DE RECONSTRUCCIÓN DEL LT\n{notas_reconstruir}"

    comentarios_text = ""
    if comentarios_lt:
        comentarios_text = "\n\n## COMENTARIOS DEL LT POR SECCIÓN\n" + "\n".join(
            f"- **{seccion}**: {comentario}"
            for seccion, comentario in comentarios_lt.items()
        )

    return f"""# CONTEXTO PARA GENERACIÓN DE PRD

## Historias de Usuario del lote (alcance de este PRD)
```json
{hus_text}
```

## GI Borrador — Contexto de Negocio Original (Grafo 1)
```json
{gi_borrador_text}
```

## GI Final — Arquitectura Técnica Aprobada (Grafo 2)
```json
{gi_final_text}
```

## Plan de Desarrollo — Componentes y Breakdown de HUs (Grafo 3)
```json
{plan_text}
```

## ADRs relevantes (Architectural Decision Records)
```json
{adrs_text}
```

## PRDs ya aprobados de este feature (contexto global — NO duplicar)
> IMPORTANTE: Los elementos definidos en los PRDs anteriores (endpoints, entidades,
> componentes, flujos, reglas de negocio) YA fueron especificados. Tu sección debe
> COMPLEMENTAR, no repetir. Si necesitas referenciar algo ya definido, cítalo por
> nombre/ID sin re-especificarlo. Si hay contradicción con lo anterior, menciónala
> explícitamente con el prefijo CONTRADICCIÓN:.

{prds_text}
{notas_text}{comentarios_text}

---
Genera únicamente tu sección asignada en formato markdown.
"""


async def _ejecutar_worker_seccion(
    worker: str,
    contexto: str,
    prd_id: str,
    llm: AzureChatOpenAI,
) -> tuple[str, str]:
    """Ejecuta un worker de sección PRD. Retorna (worker_name, markdown_seccion)."""
    log = logger.bind(worker=worker, prd_id=prd_id)
    try:
        messages = [
            SystemMessage(content=WORKER_PROMPTS[worker]),
            HumanMessage(content=contexto),
        ]
        response = await llm.ainvoke(messages)
        markdown = str(response.content).strip()
        log.info("worker.completado", chars=len(markdown))

        # Emitir evento WS
        await ws_manager.broadcast(
            prd_id,
            build_evento(
                TipoEventoWS.WORKER_COMPLETADO,
                prd_id,
                payload_worker_completado(worker, 0),
            ),
        )
        generacion_workers_ejecutados_total.labels(grafo="grafo_4", worker=worker).inc()
        return worker, markdown

    except Exception as exc:
        log.error("worker.error", error=str(exc))
        return worker, f"<!-- ERROR en {worker}: {exc} -->"


async def _ejecutar_sub_consistencia(
    estado: Grafo4Estado,
    secciones_nuevas: dict[str, str],
    llm: AzureChatOpenAI,
) -> dict[str, Any]:
    """Ejecuta Sub Consistencia en paralelo con los workers de sección."""
    prd_id = estado["prd_id"]
    prds_existentes = estado.get("prds_existentes", [])
    hus_todas = estado.get("hus_todas", [])

    secciones_texto = "\n\n".join(
        f"### {worker}\n{md}" for worker, md in secciones_nuevas.items()
    )

    prds_text = json.dumps(
        [{"id": p.get("id"), "titulo": p.get("titulo"), "contenido": p.get("contenido_markdown", "")[:500]}
         for p in prds_existentes],
        ensure_ascii=False,
        indent=2,
    ) if prds_existentes else "No hay PRDs anteriores"

    hus_text = json.dumps(hus_todas, ensure_ascii=False, indent=2)

    prompt = f"""Analiza las secciones del PRD en construcción y detecta conflictos.

## Secciones del PRD actual
{secciones_texto}

## HUs del feature completo (para verificar consistencia)
```json
{hus_text}
```

## PRDs anteriores del feature (para verificar no contradicción)
```json
{prds_text}
```

Devuelve ÚNICAMENTE el JSON con el mapa de conflictos.
"""
    try:
        messages = [
            SystemMessage(content=SYSTEM_SUB_CONSISTENCIA),
            HumanMessage(content=prompt),
        ]
        response = await llm.ainvoke(messages)
        raw = str(response.content).strip()
        # Extraer JSON (puede venir con ```json ... ```)
        if "```json" in raw:
            raw = raw.split("```json")[1].split("```")[0].strip()
        elif "```" in raw:
            raw = raw.split("```")[1].split("```")[0].strip()
        mapa = json.loads(raw)
        logger.bind(prd_id=prd_id).info(
            "sub_consistencia.completado",
            n_detectados=len(mapa.get("detectados", [])),
        )
        return mapa
    except Exception as exc:
        logger.bind(prd_id=prd_id).error("sub_consistencia.error", error=str(exc))
        return {"detectados": [], "resueltos": []}


async def ejecutar_generacion_paralela(estado: Grafo4Estado) -> dict:
    prd_id = estado["prd_id"]
    ronda_actual = estado.get("ronda_generacion", 0) + 1
    workers_afectados = estado.get("workers_afectados", [])

    # Determinar qué workers correr
    workers_a_correr = workers_afectados if workers_afectados else TODOS_LOS_WORKERS

    # Validar que todos los workers existan en WORKER_PROMPTS.
    # Nombres inválidos (ej. alucinaciones del LLM) se descartan con warning
    # para evitar un KeyError en _ejecutar_worker_seccion.
    workers_invalidos = [w for w in workers_a_correr if w not in WORKER_PROMPTS]
    if workers_invalidos:
        logger.warning(
            "ejecutar_generacion_paralela.workers_invalidos_descartados",
            workers_invalidos=workers_invalidos,
        )
        workers_a_correr = [w for w in workers_a_correr if w in WORKER_PROMPTS]
    # Si tras el filtro no queda ningún worker válido, re-ejecutar todos
    if not workers_a_correr:
        logger.warning(
            "ejecutar_generacion_paralela.sin_workers_validos_usando_todos",
        )
        workers_a_correr = TODOS_LOS_WORKERS

    log = logger.bind(prd_id=prd_id, ronda=ronda_actual, workers=workers_a_correr)
    log.info("nodo.ejecutar_generacion_paralela.inicio")

    # Emitir RONDA_INICIADA
    await ws_manager.broadcast(
        prd_id,
        build_evento(
            TipoEventoWS.RONDA_INICIADA,
            prd_id,
            payload_ronda_iniciada(ronda_actual, workers_a_correr),
        ),
    )

    llm = _build_llm()
    contexto = _build_contexto_compartido(estado)

    # Ejecutar todos los workers + Sub Consistencia en paralelo
    # Sub Consistencia trabaja sobre las secciones EXISTENTES (antes de esta ronda)
    secciones_existentes = estado.get("secciones_prd", {})

    worker_tasks = [
        _ejecutar_worker_seccion(worker, contexto, prd_id, llm)
        for worker in workers_a_correr
    ]
    consistencia_task = _ejecutar_sub_consistencia(estado, secciones_existentes, llm)

    resultados = await asyncio.gather(*worker_tasks, consistencia_task, return_exceptions=True)

    # Separar resultados: últimos elementos = Sub Consistencia, el resto = workers
    mapa_conflictos_crudo = resultados[-1] if not isinstance(resultados[-1], Exception) else {"detectados": [], "resueltos": []}
    worker_resultados = resultados[:-1]

    # Construir dict de secciones nuevas
    secciones_nuevas: dict[str, str] = {}
    for resultado in worker_resultados:
        if isinstance(resultado, Exception):
            log.error("worker.exception", error=str(resultado))
            continue
        worker_name, markdown = resultado
        secciones_nuevas[worker_name] = markdown

    generacion_rondas_total.labels(grafo="grafo_4").inc()
    log.info(
        "nodo.ejecutar_generacion_paralela.completado",
        n_secciones=len(secciones_nuevas),
        n_conflictos=len(mapa_conflictos_crudo.get("detectados", [])),
    )

    return {
        "ronda_generacion": ronda_actual,
        "_secciones_nuevas": secciones_nuevas,        # campo temporal
        "_mapa_conflictos_crudo": mapa_conflictos_crudo,  # campo temporal
    }
