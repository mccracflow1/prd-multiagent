"""workers.py — 8 workers especializados del Grafo 2: Definición Técnica.

Workers:
  SUB_ARQUITECTO   → Componentes, patrones, tecnologías, NFRs (puede escribir ADRs FORMALES)
  SUB_FUNCIONAL    → Verifica que no haya regresiones de reglas de negocio
  SUB_DATOS        → Cambios de esquema, migraciones, índices (puede escribir ADRs DECISION)
  SUB_INTEGRACIONES → Contratos API/evento, compatibilidad (puede escribir ADRs DECISION)
  SUB_PERFORMANCE  → Estimaciones de carga, caché, cuellos de botella (puede escribir ADRs DECISION)
  SUB_DEVOPS       → Impacto de deploy, infra, rollback (puede escribir ADRs DECISION)
  SUB_RIESGOS      → Seguridad, modos de fallo, observabilidad, SLOs
  SUB_DEUDA        → Atajos de diseño, deuda técnica, refactorizaciones pendientes
"""
from __future__ import annotations

import asyncio
import json
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_2.config import get_settings
from grafo_2.estado import Grafo2Estado
from grafo_2.herramientas.mcp_adr import escribir_adr_decision, escribir_adr_formal
from grafo_2.observabilidad.metricas import definicion_workers_ejecutados_total
from grafo_2.prompts.agentes import (
    SUB_ARQUITECTO_SYSTEM,
    SUB_DATOS_SYSTEM,
    SUB_DEUDA_SYSTEM,
    SUB_DEVOPS_SYSTEM,
    SUB_FUNCIONAL_SYSTEM,
    SUB_INTEGRACIONES_SYSTEM,
    SUB_PERFORMANCE_SYSTEM,
    SUB_RIESGOS_SYSTEM,
)
from grafo_2.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_2.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

_WORKER_PROMPTS: dict[str, str] = {
    "SUB_ARQUITECTO": SUB_ARQUITECTO_SYSTEM,
    "SUB_FUNCIONAL": SUB_FUNCIONAL_SYSTEM,
    "SUB_DATOS": SUB_DATOS_SYSTEM,
    "SUB_INTEGRACIONES": SUB_INTEGRACIONES_SYSTEM,
    "SUB_PERFORMANCE": SUB_PERFORMANCE_SYSTEM,
    "SUB_DEVOPS": SUB_DEVOPS_SYSTEM,
    "SUB_RIESGOS": SUB_RIESGOS_SYSTEM,
    "SUB_DEUDA": SUB_DEUDA_SYSTEM,
}

# Workers que pueden escribir ADRs FORMALES (solo Sub Arquitecto)
_WORKERS_ADR_FORMAL = {"SUB_ARQUITECTO"}
# Workers que pueden escribir ADRs DECISION_IMPLEMENTACION
_WORKERS_ADR_DECISION = {"SUB_DATOS", "SUB_INTEGRACIONES", "SUB_PERFORMANCE", "SUB_DEVOPS"}
# Capa por worker (para el campo "capa" del ADR)
_WORKER_CAPA: dict[str, str] = {
    "SUB_ARQUITECTO": "INFRA",
    "SUB_FUNCIONAL": "BACKEND",
    "SUB_DATOS": "BASE_DE_DATOS",
    "SUB_INTEGRACIONES": "INTEGRACIONES",
    "SUB_PERFORMANCE": "INFRA",
    "SUB_DEVOPS": "INFRA",
    "SUB_RIESGOS": "BACKEND",
    "SUB_DEUDA": "TRANSVERSAL",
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
    proyecto_id: str,
    ronda: int,
    gi_borrador: dict[str, Any],
    contexto_acumulado: dict[str, Any],
    items_abiertos_del_worker: list[str],
    adrs: list[dict[str, Any]],
    tipo_desarrollo: str,
    se_diag: dict[str, Any] | None = None,
    se_comp: dict[str, Any] | None = None,
    respuesta_lt: dict[str, Any] | None = None,
    preguntas_delegadas: list[dict[str, Any]] | None = None,
    secciones_ajustadas: list[str] | None = None,
    titulos_adr_escritos: set[str] | None = None,
    repo_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Ejecuta un worker técnico individual y retorna sus aportes."""
    log = logger.bind(feature_id=feature_id, worker=worker_name, ronda=ronda)
    system_prompt = _WORKER_PROMPTS.get(worker_name, "")

    if not system_prompt:
        log.error("ejecutar_worker.SISTEMA_PROMPT_NO_ENCONTRADO")
        return {"worker": worker_name, "ronda": ronda, "error": "Sistema prompt no encontrado"}

    log.info("ejecutar_worker.INICIO")

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload={"nodo": worker_name.lower(), "ronda": ronda, "mensaje": f"Analizando desde perspectiva {worker_name}..."},
        ),
    )

    user_content = (
        f"Feature ID: {feature_id}\n"
        f"Ronda: {ronda}\n"
        f"Tipo de desarrollo: {tipo_desarrollo}\n\n"
    )

    # --- Secciones clave del GI Borrador (elicitación funcional completa) ---
    # gi_borrador es el campo "contenido" extraído del wrapper MCP (no incluye metadatos)
    if gi_borrador:
        # Secciones siempre presentes
        desc_func = gi_borrador.get("descripcionFuncional", "")
        if desc_func:
            user_content += f"## Descripción funcional\n{desc_func}\n\n"

        alcance_mvp = gi_borrador.get("alcanceMVP", "")
        if alcance_mvp:
            user_content += f"## Alcance MVP\n{json.dumps(alcance_mvp, ensure_ascii=False)}\n\n"

        viab = gi_borrador.get("viabilidadTecnica", {})
        if viab:
            user_content += f"## Viabilidad técnica (Sub LT Grafo 1)\n{json.dumps(viab, ensure_ascii=False, indent=2)}\n\n"

        reglas = gi_borrador.get("reglasNegocio", [])
        if reglas:
            user_content += f"## Reglas de negocio ({len(reglas)} reglas)\n{json.dumps(reglas, ensure_ascii=False, indent=2)}\n\n"

        casos = gi_borrador.get("casosDeUso", [])
        if casos:
            user_content += f"## Casos de uso ({len(casos)} casos)\n{json.dumps(casos, ensure_ascii=False, indent=2)}\n\n"

        entidades = gi_borrador.get("entidadesDatos", [])
        if entidades:
            user_content += f"## Entidades de datos (vista funcional)\n{json.dumps(entidades, ensure_ascii=False, indent=2)}\n\n"

        deps_ext = gi_borrador.get("dependenciasExternas", [])
        if deps_ext:
            user_content += f"## Dependencias externas\n{json.dumps(deps_ext, ensure_ascii=False, indent=2)}\n\n"

        impacto = gi_borrador.get("impacto", {})
        if impacto:
            user_content += f"## Impacto en funcionalidad existente\n{json.dumps(impacto, ensure_ascii=False, indent=2)}\n\n"

        req_legales = gi_borrador.get("requisitosLegales", [])
        if req_legales:
            user_content += f"## Requisitos legales / privacidad\n{json.dumps(req_legales, ensure_ascii=False, indent=2)}\n\n"

    # --- Contexto de diagnóstico y comprensión (Grafo 0) ---
    if se_comp:
        user_content += f"## Comprensión del PO (SE_COMP — Grafo 0)\n{json.dumps(se_comp, ensure_ascii=False, indent=2)}\n\n"

    if se_diag:
        vacios = se_diag.get("vaciosDetectados", [])
        supuestos = se_diag.get("supuestosImplicitos", [])
        if vacios or supuestos:
            user_content += "## Vacíos y supuestos identificados en diagnóstico (SE_DIAG — Grafo 0)\n"
            if vacios:
                user_content += f"Vacíos: {json.dumps(vacios, ensure_ascii=False)}\n"
            if supuestos:
                user_content += f"Supuestos: {json.dumps(supuestos, ensure_ascii=False)}\n"
            user_content += "\n"


    # --- Repositorio existente (BROWNFIELD) ---
    if repo_context:
        tree_lines = repo_context.get("tree", [])
        manifests = repo_context.get("manifests", {})
        readme = repo_context.get("readme_snippet", "")
        user_content += "## Repositorio existente (contexto BROWNFIELD)\n"
        if tree_lines:
            tree_str = "\n".join(tree_lines[:150])  # máx 150 líneas de tree
            user_content += f"### Árbol de directorios\n```\n{tree_str}\n```\n\n"
        for fname, fcontent in manifests.items():
            user_content += f"### {fname}\n```\n{fcontent}\n```\n\n"
        if readme:
            user_content += f"### README (extracto)\n{readme}\n\n"

    if contexto_acumulado:
        user_content += f"Contexto técnico acumulado de rondas previas:\n{json.dumps(contexto_acumulado, ensure_ascii=False, indent=2)}\n\n"
        user_content += (
            "Ítems técnicos abiertos asignados a tu worker para esta ronda:\n"
            + "\n".join(f"- {item}" for item in items_abiertos_del_worker)
            + "\n\n"
        )

    if secciones_ajustadas:
        user_content += (
            "AJUSTES SOLICITADOS POR EL LT — secciones a re-elaborar:\n"
            + "\n".join(f"- {s}" for s in secciones_ajustadas)
            + "\n\n"
        )

    if respuesta_lt:
        payload_lt = respuesta_lt.get("payload", {})
        preguntas_tanda = payload_lt.get("preguntas_tanda", [])
        respuesta_texto = payload_lt.get("respuesta", "")
        if preguntas_tanda:
            user_content += (
                "Preguntas técnicas que ya se le hicieron al LT (NO repetir):\n"
                + "\n".join(f"- {p.get('texto', '')}" for p in preguntas_tanda)
                + "\n\n"
            )
        if respuesta_texto:
            user_content += (
                f"Respuesta del LT a esas preguntas (incorporar como contexto confirmado):\n{respuesta_texto}\n\n"
            )

    if adrs:
        user_content += (
            f"ADRs de referencia ({len(adrs)} registros):\n"
            + json.dumps(adrs[:8], ensure_ascii=False, indent=2)
        )

    if preguntas_delegadas:
        user_content += (
            "\n## PREGUNTAS DELEGADAS POR EL SUB CRÍTICO\n"
            + "\n".join(
                f"- [{p.get('de', '?')} → {worker_name}] {p.get('texto', '')} (ítem: {p.get('itemAbierto', '')})"
                for p in preguntas_delegadas
            )
            + "\n"
        )

    try:
        llm = _build_llm()
        response = await llm.ainvoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_content),
        ])
        raw = response.content if isinstance(response.content, str) else str(response.content)
        aporte = _parse_aporte(raw, worker_name, ronda, log)

        # Persistir ADRs propuestos por el worker
        adrs_escritos: list[dict[str, Any]] = []
        adrs_propuestos: list[dict[str, Any]] = aporte.get("adrs", [])
        if adrs_propuestos:
            # Dedup: filtrar ADRs cuyo título ya fue escrito en rondas previas
            _titulos_ya_escritos = titulos_adr_escritos or set()
            adrs_propuestos_filtrados = [
                a for a in adrs_propuestos
                if a.get("titulo", "").strip() not in _titulos_ya_escritos
            ]
            if len(adrs_propuestos) != len(adrs_propuestos_filtrados):
                log.info(
                    "ejecutar_worker.ADR_DEDUP_FILTRADO",
                    total=len(adrs_propuestos),
                    filtrados=len(adrs_propuestos_filtrados),
                )
            adrs_propuestos = adrs_propuestos_filtrados
            capa = _WORKER_CAPA.get(worker_name, "GENERAL")
            for adr_data in adrs_propuestos:
                try:
                    if worker_name in _WORKERS_ADR_FORMAL:
                        resultado = await escribir_adr_formal(
                            proyecto_id=proyecto_id,
                            feature_id=feature_id,
                            capa=capa,
                            subagente=worker_name,
                            titulo=adr_data.get("titulo", "ADR sin título"),
                            contexto_adr=adr_data.get("contexto", ""),
                            alternativas=adr_data.get("alternativas", []),
                            decision_elegida=adr_data.get("decisionElegida", adr_data.get("decision_elegida", "")),
                            consecuencias=adr_data.get("consecuencias", ""),
                            alcance=adr_data.get("alcance", "FEATURE"),
                        )
                    elif worker_name in _WORKERS_ADR_DECISION:
                        resultado = await escribir_adr_decision(
                            proyecto_id=proyecto_id,
                            feature_id=feature_id,
                            capa=capa,
                            subagente=worker_name,
                            titulo=adr_data.get("titulo", "ADR sin título"),
                            contexto_adr=adr_data.get("contexto", ""),
                            decision_elegida=adr_data.get("decisionElegida", adr_data.get("decision_elegida", "")),
                            consecuencias=adr_data.get("consecuencias", ""),
                            alcance=adr_data.get("alcance", "FEATURE"),
                            alternativas=adr_data.get("alternativas"),
                        )
                    else:
                        resultado = None

                    if resultado:
                        adrs_escritos.append(resultado)
                        await ws_manager.broadcast(
                            feature_id,
                            build_evento(
                                tipo=TipoEventoWS.ADR_ESCRITO,
                                feature_id=feature_id,
                                payload={
                                    "worker": worker_name,
                                    "tipo_adr": "FORMAL" if worker_name in _WORKERS_ADR_FORMAL else "DECISION_IMPLEMENTACION",
                                    "titulo": adr_data.get("titulo", ""),
                                    "adr_id": resultado.get("id", "") if isinstance(resultado, dict) else "",
                                },
                            ),
                        )
                except Exception as exc_adr:
                    log.warning("ejecutar_worker.ADR_PERSIST_ERROR", error=str(exc_adr))

        aporte["_adrs_escritos"] = adrs_escritos
        items_nuevos = aporte.get("itemsNuevos", [])
        log.info("ejecutar_worker.COMPLETADO", items_nuevos=len(items_nuevos), adrs_escritos=len(adrs_escritos))

        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.WORKER_COMPLETADO,
                feature_id=feature_id,
                payload={
                    "subagente": worker_name,
                    "ronda": ronda,
                    "analisis": aporte.get("analisis") or aporte.get("razonamiento") or "",
                    "itemsNuevos": items_nuevos,
                    "itemsCerrados": aporte.get("itemsCerrados", []),
                    "adrsEscritos": len(adrs_escritos),
                },
            ),
        )

        definicion_workers_ejecutados_total.labels(grafo="grafo_2", worker=worker_name.lower()).inc()
        return aporte

    except Exception as exc:
        log.error("ejecutar_worker.ERROR", error=str(exc), exc_info=True)
        return {
            "worker": worker_name,
            "ronda": ronda,
            "error": str(exc),
            "aportes": {},
            "itemsNuevos": [],
            "itemsCerrados": [],
            "_adrs_escritos": [],
        }


def _parse_aporte(raw: str, worker_name: str, ronda: int, log: Any) -> dict[str, Any]:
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
            "aportes": {},
            "itemsNuevos": [f"ERROR DE PARSEO — {raw[:100]}"],
            "itemsCerrados": [],
            "adrs": [],
        }


# ---------------------------------------------------------------------------
# Nodo LangGraph
# ---------------------------------------------------------------------------

async def ejecutar_workers_paralelo(estado: Grafo2Estado) -> dict[str, Any]:
    """Nodo LangGraph: ejecuta los workers técnicos activos en paralelo."""
    feature_id = estado["feature_id"]
    ronda = estado.get("ronda_actual", 0) + 1
    workers_activos = estado.get("workers_activos", [])
    workers_con_items = estado.get("workers_con_items_abiertos", [])
    items_abiertos = estado.get("items_abiertos", [])
    contexto_acumulado = estado.get("contexto_acumulado", {})
    gi_borrador = estado.get("gi_borrador") or {}
    adrs = estado.get("adrs_contexto", [])
    tipo_desarrollo = estado.get("tipo_desarrollo", "GREENFIELD")
    respuesta_lt = estado.get("respuesta_lt")
    preguntas_delegadas_map: dict[str, list] = estado.get("preguntas_delegadas") or {}
    secciones_ajustadas = estado.get("secciones_ajustadas") or []
    se_diag = estado.get("se_diag") or {}
    se_comp = estado.get("se_comp") or {}
    repo_context: dict[str, Any] | None = estado.get("repo_context")

    log = logger.bind(feature_id=feature_id, ronda=ronda, nodo="ejecutar_workers_paralelo")
    log.info("ejecutar_workers_paralelo.INICIO")

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.RONDA_INICIADA,
            feature_id=feature_id,
            payload={"ronda": ronda, "workersActivos": workers_activos},
        ),
    )

    workers_con_delegadas = list(preguntas_delegadas_map.keys())

    if ronda == 1:
        workers_a_ejecutar = workers_activos
    else:
        workers_a_ejecutar = list(set(
            [w for w in workers_activos if w in workers_con_items] + workers_con_delegadas
        ))
        if secciones_ajustadas:
            # Re-ejecutar workers asociados a las secciones ajustadas por el LT
            workers_a_ejecutar = list(set(workers_a_ejecutar + _workers_para_secciones(secciones_ajustadas)))

    if not workers_a_ejecutar:
        workers_a_ejecutar = workers_activos

    log.info("ejecutar_workers_paralelo.WORKERS", workers=workers_a_ejecutar)

    # Conjunto de títulos de ADRs ya escritos en rondas previas — para dedup
    titulos_escritos: set[str] = {
        a.get("titulo", "").strip()
        for a in estado.get("adrs_escritos", [])
        if a.get("titulo", "").strip()
    }
    log.info("ejecutar_workers_paralelo.ADR_DEDUP_SET", n_titulos_previos=len(titulos_escritos))

    tasks = [
        ejecutar_worker(
            worker_name=w,
            feature_id=feature_id,
            proyecto_id=estado.get("proyecto_id", ""),
            ronda=ronda,
            gi_borrador=gi_borrador,
            contexto_acumulado=contexto_acumulado,
            items_abiertos_del_worker=[i for i in items_abiertos if _item_pertenece_a_worker(i, w)],
            adrs=adrs,
            tipo_desarrollo=tipo_desarrollo,
            se_diag=se_diag,
            se_comp=se_comp,
            respuesta_lt=respuesta_lt,
            preguntas_delegadas=preguntas_delegadas_map.get(w) or [],
            secciones_ajustadas=secciones_ajustadas if w in _workers_para_secciones(secciones_ajustadas) else [],
            titulos_adr_escritos=titulos_escritos,
            repo_context=repo_context,
        )
        for w in workers_a_ejecutar
    ]

    aportes = list(await asyncio.gather(*tasks, return_exceptions=False))

    # Recolectar ADRs escritos en esta ronda
    adrs_escritos_ronda: list[dict[str, Any]] = []
    for aporte in aportes:
        if isinstance(aporte, dict):
            adrs_escritos_ronda.extend(aporte.pop("_adrs_escritos", []))

    # NOTA: NO emitimos RONDA_COMPLETADA aquí — lo hace persistir_contexto_tecnico
    # después de sintetizar y persistir el contexto en MCP (único punto de emisión).

    from grafo_2.observabilidad.metricas import definicion_rondas_total
    definicion_rondas_total.labels(grafo="grafo_2").inc()

    return {
        "ronda_actual": ronda,
        "aportes_ronda": aportes,
        "adrs_escritos": estado.get("adrs_escritos", []) + adrs_escritos_ronda,
        "preguntas_delegadas": {},
        "secciones_ajustadas": [],
        "lt_solicito_ajustes": False,
        "ajustes_lt": None,
    }


def _item_pertenece_a_worker(item: str, worker: str) -> bool:
    """Heurística: asigna un ítem a un worker por palabras clave en el texto del ítem."""
    kw_map: dict[str, list[str]] = {
        "SUB_ARQUITECTO": ["arquitectura", "componente", "patrón", "tecnología", "nfr", "adr"],
        "SUB_FUNCIONAL": ["regla", "negocio", "funcional", "caso de uso", "criterio"],
        "SUB_DATOS": ["schema", "migración", "índice", "dato", "entidad", "bd", "base de datos"],
        "SUB_INTEGRACIONES": ["integración", "api", "contrato", "evento", "webhook", "compatibilidad"],
        "SUB_PERFORMANCE": ["rendimiento", "performance", "carga", "caché", "latencia", "throughput"],
        "SUB_DEVOPS": ["deploy", "infra", "ci/cd", "rollback", "contenedor", "kubernetes"],
        "SUB_RIESGOS": ["riesgo", "seguridad", "fallo", "observabilidad", "slo", "sla"],
        "SUB_DEUDA": ["deuda", "refactor", "atajo", "técnica", "deuda técnica"],
    }
    item_lower = item.lower()
    keywords = kw_map.get(worker, [])
    return any(kw in item_lower for kw in keywords)


def _workers_para_secciones(secciones: list[str]) -> list[str]:
    """Retorna workers relevantes para las secciones ajustadas por el LT."""
    seccion_worker_map: dict[str, str] = {
        "componentesTecnicos": "SUB_ARQUITECTO",
        "nfrs": "SUB_ARQUITECTO",
        "adrs": "SUB_ARQUITECTO",
        "esquemaDatos": "SUB_DATOS",
        "migraciones": "SUB_DATOS",
        "integraciones": "SUB_INTEGRACIONES",
        "contratos": "SUB_INTEGRACIONES",
        "performance": "SUB_PERFORMANCE",
        "deploy": "SUB_DEVOPS",
        "infra": "SUB_DEVOPS",
        "riesgos": "SUB_RIESGOS",
        "seguridad": "SUB_RIESGOS",
        "deuda": "SUB_DEUDA",
        "reglasFuncionales": "SUB_FUNCIONAL",
    }
    workers: list[str] = []
    for seccion in secciones:
        w = seccion_worker_map.get(seccion)
        if w and w not in workers:
            workers.append(w)
    return workers
