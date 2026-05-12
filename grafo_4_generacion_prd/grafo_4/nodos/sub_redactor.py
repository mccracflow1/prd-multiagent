"""sub_redactor.py — Ensambla el PRD final en markdown limpio con el LLM.

Toma todas las secciones generadas y las ensambla en un único documento
markdown coherente, limpio y listo para revisión del LT.
"""
from __future__ import annotations

import json

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_4.config import settings
from grafo_4.estado import Grafo4Estado
from grafo_4.prompts.agentes import SYSTEM_SUB_REDACTOR
from grafo_4.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_4.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def sub_redactor(estado: Grafo4Estado) -> dict:
    prd_id = estado["prd_id"]
    feature_id = estado["feature_id"]
    secciones = estado.get("secciones_prd", {})
    mapa_conflictos = estado.get("mapa_conflictos", {"detectados": [], "resueltos": []})
    hus_sel = estado.get("hus_seleccionadas", [])
    notas_reconstruir = estado.get("notas_reconstruir")
    comentarios_lt = estado.get("comentarios_lt", {})

    log = logger.bind(prd_id=prd_id)
    log.info("nodo.sub_redactor.inicio", n_secciones=len(secciones))

    # Construir prompt de ensamblado
    secciones_texto = "\n\n".join(
        f"### {worker}\n{md}" for worker, md in secciones.items()
    )
    hus_lista = "\n".join(
        f"- [{hu.get('id', '')}] {hu.get('titulo', '')}"
        for hu in hus_sel
    )

    notas_texto = f"\n\n## Notas de reconstrucción del LT\n{notas_reconstruir}" if notas_reconstruir else ""
    comentarios_texto = ""
    if comentarios_lt:
        comentarios_texto = "\n\n## Comentarios del LT por sección\n" + "\n".join(
            f"- **{s}**: {c}" for s, c in comentarios_lt.items()
        )

    prompt = f"""Ensambla el PRD final a partir de las siguientes secciones.

Feature ID: {feature_id}

## HUs cubiertas
{hus_lista}

## Secciones generadas por los workers
{secciones_texto}

## Mapa de conflictos
```json
{json.dumps(mapa_conflictos, ensure_ascii=False, indent=2)}
```
{notas_texto}{comentarios_texto}

Devuelve ÚNICAMENTE el markdown completo del PRD.
"""

    llm = AzureChatOpenAI(
        azure_endpoint=settings.azure_openai_endpoint,
        api_key=settings.azure_openai_api_key,
        api_version=settings.openai_api_version,
        azure_deployment=settings.azure_openai_deployment,
        temperature=0.2,
        max_retries=3,
    )

    try:
        messages = [
            SystemMessage(content=SYSTEM_SUB_REDACTOR),
            HumanMessage(content=prompt),
        ]
        response = await llm.ainvoke(messages)
        prd_markdown = str(response.content).strip()
        log.info("nodo.sub_redactor.completado", chars=len(prd_markdown))
    except Exception as exc:
        log.error("nodo.sub_redactor.error", error=str(exc))
        # Fallback: concatenar secciones directamente
        prd_markdown = f"# PRD — Feature {feature_id[:8]}\n\n" + "\n\n".join(
            f"{md}" for md in secciones.values()
        )

    # Emitir evento WS
    await ws_manager.broadcast(
        prd_id,
        build_evento(
            TipoEventoWS.PRD_ENSAMBLADO,
            prd_id,
            {"chars": len(prd_markdown), "mensaje": "PRD ensamblado, listo para revisión del LT"},
        ),
    )

    return {"prd_markdown": prd_markdown}
