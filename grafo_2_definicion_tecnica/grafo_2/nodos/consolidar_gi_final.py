"""consolidar_gi_final.py — Nodo: consolida el GI Final desde el contexto técnico acumulado.

Se ejecuta cuando:
  - El Sub Crítico declara completitud técnica total, O
  - Se alcanzó el límite de rondas, O
  - El LT solicitó ajustes al GI Final ya generado (re-consolidación parcial).

Produce el GI Final siguiendo la plantilla de docs/grafos/02-definicion-tecnica/plantilla-gi-final.md
y crea el interrupt GI_REVISION para que el LT lo revise.
"""
from __future__ import annotations

import json
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_2.config import get_settings
from grafo_2.estado import Grafo2Estado
from grafo_2.herramientas.mcp_gi import upsert_gi_final
from grafo_2.herramientas.mcp_interrupt import crear_interrupt
from grafo_2.prompts.agentes import CONSOLIDAR_GI_FINAL_SYSTEM
from grafo_2.transporte.evento_ws import TipoEventoWS, build_evento, payload_grafo_error
from grafo_2.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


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
