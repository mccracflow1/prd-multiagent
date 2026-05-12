"""sub_critico.py — Evalúa implementabilidad del PRD.

Usa el LLM (SYSTEM_SUB_CRITICO) para determinar si el PRD es implementable.
Stall guard: si ronda_generacion >= max_rondas → fuerza implementable=True con warning.
"""
from __future__ import annotations

import json

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_4.config import settings
from grafo_4.estado import Grafo4Estado
from grafo_4.observabilidad.metricas import subcritico_items_abiertos
from grafo_4.prompts.agentes import SYSTEM_SUB_CRITICO, TODOS_LOS_WORKERS
from grafo_4.transporte.evento_ws import TipoEventoWS, build_evento, payload_subcritico
from grafo_4.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def sub_critico(estado: Grafo4Estado) -> dict:
    prd_id = estado["prd_id"]
    ronda = estado.get("ronda_generacion", 1)
    max_rondas = settings.max_rondas_generacion
    secciones = estado.get("secciones_prd", {})
    mapa_conflictos = estado.get("mapa_conflictos", {"detectados": [], "resueltos": []})

    log = logger.bind(prd_id=prd_id, ronda=ronda)

    # Stall guard
    if ronda >= max_rondas:
        log.warning("sub_critico.stall_guard", ronda=ronda, max_rondas=max_rondas)
        await ws_manager.broadcast(
            prd_id,
            build_evento(
                TipoEventoWS.SUB_CRITICO_EVALUACION,
                prd_id,
                {**payload_subcritico(True, []), "stall_guard": True, "ronda": ronda},
            ),
        )
        return {
            "implementable": True,
            "secciones_problematicas": [],
            "conflictos_sin_resolver": [],
        }

    # Construir prompt
    secciones_texto = "\n\n".join(
        f"### Sección: {worker}\n{md}" for worker, md in secciones.items()
    )
    conflictos_pendientes = [
        c for c in mapa_conflictos.get("detectados", [])
        if c.get("id") not in {r.get("id") for r in mapa_conflictos.get("resueltos", [])}
    ]

    prompt = f"""Evalúa si el siguiente PRD está listo para implementación.

## Secciones del PRD
{secciones_texto}

## Conflictos pendientes de resolver
```json
{json.dumps(conflictos_pendientes, ensure_ascii=False, indent=2)}
```

Devuelve ÚNICAMENTE el JSON de evaluación.
"""

    llm = AzureChatOpenAI(
        azure_endpoint=settings.azure_openai_endpoint,
        api_key=settings.azure_openai_api_key,
        api_version=settings.openai_api_version,
        azure_deployment=settings.azure_openai_deployment,
        temperature=0,
        max_retries=3,
    )

    try:
        messages = [
            SystemMessage(content=SYSTEM_SUB_CRITICO),
            HumanMessage(content=prompt),
        ]
        response = await llm.ainvoke(messages)
        raw = str(response.content).strip()
        if "```json" in raw:
            raw = raw.split("```json")[1].split("```")[0].strip()
        elif "```" in raw:
            raw = raw.split("```")[1].split("```")[0].strip()
        resultado = json.loads(raw)
    except Exception as exc:
        log.error("sub_critico.llm.error", error=str(exc))
        # En caso de error del LLM, asumimos implementable para no bloquear
        resultado = {"implementable": True, "secciones_problematicas": [], "conflictos_sin_resolver": []}

    implementable = bool(resultado.get("implementable", False))
    secciones_problematicas_raw = resultado.get("secciones_problematicas", [])
    conflictos_sin_resolver = resultado.get("conflictos_sin_resolver", [])

    # Filtrar nombres de sección inválidos: solo se aceptan IDs de worker conocidos.
    # Si el LLM devuelve un nombre libre (ej. "Secciones del PRD"), se descarta
    # para evitar un KeyError en ejecutar_generacion_paralela.
    workers_validos = set(TODOS_LOS_WORKERS)
    secciones_problematicas = [s for s in secciones_problematicas_raw if s in workers_validos]
    if len(secciones_problematicas) != len(secciones_problematicas_raw):
        nombres_invalidos = [s for s in secciones_problematicas_raw if s not in workers_validos]
        log.warning(
            "sub_critico.secciones_invalidas_descartadas",
            nombres_invalidos=nombres_invalidos,
            validos_aceptados=secciones_problematicas,
        )

    subcritico_items_abiertos.labels(grafo="grafo_4").observe(len(secciones_problematicas))

    log.info(
        "sub_critico.evaluacion",
        implementable=implementable,
        n_secciones_problematicas=len(secciones_problematicas),
        n_conflictos_sin_resolver=len(conflictos_sin_resolver),
    )

    await ws_manager.broadcast(
        prd_id,
        build_evento(
            TipoEventoWS.SUB_CRITICO_EVALUACION,
            prd_id,
            {
                **payload_subcritico(implementable, secciones_problematicas),
                "conflictos_sin_resolver": conflictos_sin_resolver,
                "ronda": ronda,
                "razon": resultado.get("razon", ""),
            },
        ),
    )

    return {
        "implementable": implementable,
        "secciones_problematicas": secciones_problematicas,
        "conflictos_sin_resolver": conflictos_sin_resolver,
        # Preparar workers_afectados para siguiente ronda (si aplica)
        "workers_afectados": secciones_problematicas,
    }
