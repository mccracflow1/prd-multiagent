"""consolidar_gi_final.py — Nodo: consolida el GI Final desde el contexto técnico acumulado.

Se ejecuta cuando:
  - El Sub Crítico declara completitud técnica total, O
  - Se alcanzó el límite de rondas, O
  - El LT solicitó ajustes al GI Final ya generado (re-consolidación parcial).

Produce el GI Final siguiendo la plantilla de docs/grafos/02-definicion-tecnica/plantilla-gi-final.md
y crea el interrupt GI_REVISION para que el LT lo revise.
"""
from __future__ import annotations

import copy
import json
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_2.config import get_settings
from grafo_2.estado import Grafo2Estado
from grafo_2.herramientas.mcp_contexto import leer_contexto_tecnico
from grafo_2.herramientas.mcp_gi import upsert_gi_final
from grafo_2.herramientas.mcp_interrupt import crear_interrupt
from grafo_2.prompts.agentes import CONSOLIDAR_GI_FINAL_SYSTEM
from grafo_2.transporte.evento_ws import TipoEventoWS, build_evento, payload_grafo_error
from grafo_2.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


def _extraer_stack(gi_borrador: dict[str, Any]) -> list[str]:
    """Extrae el stack tecnológico del GI Borrador para inyectarlo explícitamente en el GI Final.

    Busca en múltiples campos candidatos del GI Borrador para ser tolerante a variaciones de estructura.
    """
    candidatos: list[str] = []

    for key in ("stack", "stackTecnologico", "tecnologias", "tecnologia", "tech_stack"):
        val = gi_borrador.get(key)
        if isinstance(val, list):
            candidatos.extend(str(v) for v in val)
        elif isinstance(val, str) and val.strip():
            candidatos.append(val.strip())

    # También buscar dentro de componentes si los tiene
    for comp in gi_borrador.get("componentesTecnicos", []):
        if isinstance(comp, dict):
            for key in ("tecnologia", "stack", "tecnologias"):
                val = comp.get(key)
                if isinstance(val, list):
                    candidatos.extend(str(v) for v in val)
                elif isinstance(val, str) and val.strip():
                    candidatos.append(val.strip())

    # Dedup preservando orden
    seen: set[str] = set()
    result: list[str] = []
    for item in candidatos:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def _merge_quirurgico(
    gi_final_previo: dict[str, Any],
    gi_nuevo: dict[str, Any],
    secciones_ajustadas: list[str],
) -> dict[str, Any]:
    """Merge quirúrgico: aplica solo las secciones ajustadas del GI nuevo al GI previo.

    Las secciones no indicadas se copian íntegramente del GI previo sin modificación.
    Esto evita que el LLM re-sintetice secciones que ya fueron aprobadas y cambie el stack.
    """
    # Mapa de secciones ajustadas a campos del GI Final
    _SECCION_A_CAMPOS: dict[str, list[str]] = {
        "descripcionFuncional": ["descripcionFuncional"],
        "componentesTecnicos": ["componentesTecnicos"],
        "adrs": ["adrs"],
        "nfrs": ["nfrs"],
        "riesgos": ["riesgos"],
        "dependencias": ["dependencias", "dependenciasExternas"],
        "rollback": ["rollback", "estrategiaRollback"],
        "deudaTecnica": ["deudaTecnica"],
        "integraciones": ["integraciones"],
        "datos": ["datos", "cambiosEsquema", "migraciones"],
        "seguridad": ["seguridad", "riesgosSeguidad"],
        "performance": ["performance", "nfrsPerformance"],
    }

    # Normalizar secciones ajustadas a minúsculas para matching flexible
    secciones_lower = {s.lower() for s in secciones_ajustadas}

    merged = copy.deepcopy(gi_final_previo)

    for seccion, campos in _SECCION_A_CAMPOS.items():
        if seccion.lower() in secciones_lower:
            for campo in campos:
                if campo in gi_nuevo:
                    val_nuevo = gi_nuevo[campo]
                    val_previo = gi_final_previo.get(campo)
                    # No pisar lista/objeto con vacío si el previo tenía contenido
                    if isinstance(val_nuevo, list) and not val_nuevo and isinstance(val_previo, list) and val_previo:
                        continue
                    if isinstance(val_nuevo, dict) and not val_nuevo and isinstance(val_previo, dict) and val_previo:
                        continue
                    merged[campo] = val_nuevo

    # Siempre actualizar metadatos de versión
    merged["version"] = gi_nuevo.get("version", gi_final_previo.get("version", "FINAL"))
    merged["tipo_artefacto"] = "GI_FINAL"
    merged["featureId"] = gi_final_previo.get("featureId", gi_nuevo.get("featureId", ""))

    return merged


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


async def consolidar_gi_final(estado: Grafo2Estado) -> dict[str, Any]:
    """Nodo: consolida el GI Final y crea el interrupt de revisión del LT."""
    feature_id = estado["feature_id"]
    ronda = estado.get("ronda_actual", 1)
    gi_borrador = estado.get("gi_borrador") or {}
    contexto_acumulado = estado.get("contexto_acumulado", {})
    adrs_escritos = estado.get("adrs_escritos", [])
    ajustes_lt = estado.get("ajustes_lt")
    secciones_ajustadas = estado.get("secciones_ajustadas") or []
    gi_final_previo = estado.get("gi_final")

    log = logger.bind(feature_id=feature_id, ronda=ronda, nodo="consolidar_gi_final")
    log.info("consolidar_gi_final.INICIO", tiene_ajustes=ajustes_lt is not None)

    # Fuente de verdad durable: si contexto_acumulado del estado está vacío o incompleto,
    # lo reemplazamos con el contexto del MCP (que persiste entre reinicios del contenedor).
    # Nota: bool([]) == False, por eso no usamos .get() directo — verificamos len > 0.
    _CLAVES_CON_CONTENIDO = [
        "componentesTecnicos", "nfrs", "adrs", "riesgos",
        "migraciones", "cambiosEsquema", "integraciones",
    ]
    contexto_en_estado_util = bool(
        contexto_acumulado and (
            any(
                isinstance(contexto_acumulado.get(k), list) and len(contexto_acumulado[k]) > 0
                for k in _CLAVES_CON_CONTENIDO
            )
            or bool(contexto_acumulado.get("devops"))
            or bool(contexto_acumulado.get("deudaTecnica"))
        )
    )
    if not contexto_en_estado_util:
        log.warning(
            "consolidar_gi_final.CONTEXTO_ESTADO_VACIO_LEYENDO_MCP",
            n_keys_estado=len(contexto_acumulado),
        )
        contexto_acumulado = await leer_contexto_tecnico(feature_id)
        log.info(
            "consolidar_gi_final.CONTEXTO_MCP_CARGADO",
            n_keys_mcp=len(contexto_acumulado),
            tiene_componentes=bool(contexto_acumulado.get("componentesTecnicos")),
            tiene_adrs=bool(contexto_acumulado.get("adrs")),
        )

    # Dedup de ADRs escritos por título (pueden venir duplicados si hay re-ejecución de workers)
    seen_titulos: set[str] = set()
    adrs_unicos: list[dict[str, Any]] = []
    for a in adrs_escritos:
        t = (a.get("titulo") or "").strip()
        if t and t not in seen_titulos:
            seen_titulos.add(t)
            adrs_unicos.append(a)
        elif not t:
            adrs_unicos.append(a)  # sin título — lo incluimos igual
    log.info(
        "consolidar_gi_final.ADR_DEDUP",
        total_original=len(adrs_escritos),
        total_unico=len(adrs_unicos),
    )
    adrs_escritos = adrs_unicos

    # Extraer stack tecnológico del GI Borrador para inyección explícita
    stack_real = _extraer_stack(gi_borrador)
    log.info("consolidar_gi_final.STACK_REAL", stack=str(stack_real))

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload={"nodo": "consolidar_gi_final", "mensaje": "Consolidando GI Final..."},
        ),
    )

    user_content = (
        f"Feature ID: {feature_id}\n"
        f"Rondas completadas: {ronda}\n\n"
        f"STACK TECNOLÓGICO REAL (OBLIGATORIO — úsalo exactamente, no inventes tecnologías):\n"
        f"{json.dumps(stack_real, ensure_ascii=False)}\n\n"
        f"GI Borrador (base de partida):\n{json.dumps(gi_borrador, ensure_ascii=False, indent=2)}\n\n"
        f"Contexto técnico acumulado completo:\n{json.dumps(contexto_acumulado, ensure_ascii=False, indent=2)}\n\n"
        f"ADRs escritos en esta sesión ({len(adrs_escritos)}):\n{json.dumps(adrs_escritos, ensure_ascii=False, indent=2)}\n"
    )

    if ajustes_lt:
        user_content += (
            f"\nAjustes solicitados por el LT:\n{ajustes_lt}\n"
            f"Secciones a re-elaborar: {secciones_ajustadas}\n"
        )
        if gi_final_previo:
            user_content += (
                f"\nGI Final previo (solo modificar las secciones indicadas):\n"
                f"{json.dumps(gi_final_previo, ensure_ascii=False, indent=2)}\n"
            )

    try:
        llm = _build_llm()
        response = await llm.ainvoke([
            SystemMessage(content=CONSOLIDAR_GI_FINAL_SYSTEM),
            HumanMessage(content=user_content),
        ])
        raw = response.content if isinstance(response.content, str) else str(response.content)
        gi_final = _parse_gi_final(raw, feature_id, log)

        # Merge quirúrgico: si había ajustes del LT y GI Final previo, solo parchamos las secciones indicadas
        if ajustes_lt and gi_final_previo and secciones_ajustadas:
            gi_final = _merge_quirurgico(gi_final_previo, gi_final, secciones_ajustadas)
            log.info("consolidar_gi_final.MERGE_QUIRURGICO_APLICADO", secciones=secciones_ajustadas)

        # Persistir GI Final en MCP
        resultado = await upsert_gi_final(feature_id, gi_final)
        gi_final_artefacto_id = resultado.get("id", "") if isinstance(resultado, dict) else ""

        # Crear interrupt GI_REVISION para el LT
        interrupt_payload = {
            "gi_artefacto_id": gi_final_artefacto_id,
            "gi_final": gi_final,
            "rondas_completadas": ronda,
            "adrs_escritos": len(adrs_escritos),
            "tipo": "GI_REVISION",
            "mensaje_al_lt": (
                f"La definición técnica ha concluido tras {ronda} ronda(s). "
                "El GI Final está disponible para revisión. "
                "Puede confirmar el cierre o solicitar ajustes con secciones específicas."
            ),
        }

        interrupt_id = await crear_interrupt(
            feature_id=feature_id,
            tipo="GI_REVISION",
            payload=interrupt_payload,
        )

        # Emitir GI_FINAL_LISTO al portal
        evento_tipo = TipoEventoWS.GI_FINAL_ACTUALIZADO if ajustes_lt else TipoEventoWS.GI_FINAL_LISTO
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=evento_tipo,
                feature_id=feature_id,
                payload={
                    "interrupt_id": interrupt_id,
                    "gi_artefacto_id": gi_final_artefacto_id,
                    "rondas_completadas": ronda,
                },
            ),
        )

        # También emitir el interrupt HITL para que el portal muestre la tarjeta de revisión
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.GI_REVISION_INTERRUPT,
                feature_id=feature_id,
                payload={
                    "interrupt_id": interrupt_id,
                    "tipo": "GI_REVISION",
                    "gi_artefacto_id": gi_final_artefacto_id,
                },
            ),
        )

        log.info(
            "consolidar_gi_final.COMPLETADO",
            gi_final_artefacto_id=gi_final_artefacto_id,
            interrupt_id=interrupt_id,
        )

        return {
            "gi_final": gi_final,
            "gi_final_artefacto_id": gi_final_artefacto_id,
            "interrupt_id_revision": interrupt_id,
            "ajustes_lt": None,
            "lt_solicito_ajustes": False,
            "secciones_ajustadas": [],
            "fase_actual": "REVISION_GI",
        }

    except Exception as exc:
        log.error("consolidar_gi_final.ERROR", error=str(exc), exc_info=True)
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                feature_id=feature_id,
                payload=payload_grafo_error("consolidar_gi_final", str(exc), 3),
            ),
        )
        return {"fase_actual": "ERROR", "error_mensaje": str(exc)}


def _parse_gi_final(raw: str, feature_id: str, log: Any) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1]) if len(lines) > 2 else text
    try:
        gi = json.loads(text)
        gi.setdefault("featureId", feature_id)
        gi.setdefault("version", "FINAL")
        gi.setdefault("tipo_artefacto", "GI_FINAL")
        return gi
    except json.JSONDecodeError as exc:
        log.error("consolidar_gi_final.JSON_PARSE_ERROR", error=str(exc))
        return {
            "featureId": feature_id,
            "version": "FINAL",
            "tipo_artefacto": "GI_FINAL",
            "descripcionFuncional": "Error al parsear el GI Final — requiere revisión manual.",
            "componentesTecnicos": [],
            "adrs": [],
            "nfrs": [],
            "itemsAbiertos": [f"GI Final no pudo ser parseado. Raw: {raw[:200]}"],
        }
