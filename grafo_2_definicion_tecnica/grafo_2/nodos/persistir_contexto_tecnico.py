"""persistir_contexto_tecnico.py — Sintetiza aportes de la ronda y actualiza el contexto acumulado en MCP.

Nodo que se ejecuta después de cada ronda de workers técnicos (y tras incorporar respuestas del LT).
- Sintetiza los aportes de aportes_ronda con el contexto_acumulado existente via LLM
- Llama a mcp_contexto.upsert_contexto_tecnico para persistir en MCP
- Si hay respuesta del LT, la registra durablemente en MCP via registrar_respuesta_lt
- Limpia aportes_ronda y respuesta_lt del estado (se reinician para la siguiente ronda)
"""
from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_2.config import get_settings
from grafo_2.estado import Grafo2Estado
from grafo_2.herramientas.mcp_contexto import upsert_contexto_tecnico
from grafo_2.herramientas.mcp_sesion import registrar_respuesta_lt
from grafo_2.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_2.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

_SINTESIS_SYSTEM = """\
Eres el Orquestador del Grafo 2 realizando la síntesis de ronda técnica.

Tu tarea es integrar los aportes técnicos de los workers de esta ronda con el contexto
acumulado existente, produciendo un contexto técnico consolidado y coherente.

## Reglas de síntesis

- El contexto acumulado es aditivo: cada ronda agrega o refina, nunca borra.
- Elimina redundancias (aportes que ya están cubiertos en el contexto acumulado).
- Identifica tensiones técnicas entre workers (arquitectura vs. rendimiento, etc.) y señálalas.
- Si hay respuesta del LT, incorpórala al contexto como decisiones técnicas confirmadas.
- Mantén la precisión técnica: no parafrasees conceptos técnicos, cítalos textualmente.

## Campo CRÍTICO: itemsConfirmadosPorLT

Si recibes una respuesta del LT en el input, DEBES incluir en el JSON de salida un campo
`itemsConfirmadosPorLT` que sea una lista de strings. Cada string debe ser el nombre exacto
de un ítem abierto de la lista de ítems abiertos actuales que la respuesta del LT RESUELVE
total o parcialmente.

Este campo es lo que el Sub Crítico usa para cerrar ítems técnicos — sin él, los ítems nunca se cierran.

Ejemplo: si el LT respondió "Usaremos PostgreSQL con particionamiento por fecha" y los ítems
abiertos incluyen "Estrategia de particionamiento de datos" y "Selección de motor de base de datos",
entonces: `"itemsConfirmadosPorLT": ["Estrategia de particionamiento de datos", "Selección de motor de base de datos"]`

Si no hubo respuesta del LT en esta ronda: `"itemsConfirmadosPorLT": []`

## SCHEMA CANÓNICO DE SALIDA — OBLIGATORIO

El contexto acumulado de salida DEBE usar EXACTAMENTE estas claves, sin importar los nombres
que hayan usado los workers en sus aportes. Tu responsabilidad es normalizar:

{
  "componentesTecnicos": [          ← de SUB_ARQUITECTO (campo "componentesTecnicos")
    {
      "nombre": "string",
      "capa": "FRONTEND | BACKEND | DATOS | INTEGRACIONES | INFRA",
      "responsabilidad": "string",
      "tecnologias": ["string"]
    }
  ],
  "nfrs": [                         ← de SUB_ARQUITECTO (campo "nfrs")
    { "metrica": "string", "valor": <número>, "unidad": "string", "tipo": "string" }
  ],
  "adrs": [                         ← de SUB_ARQUITECTO y otros (campo "adrs")
    { "titulo": "string", "tipo": "string", "contexto": "string",
      "decisionElegida": "string", "alternativas": [...],
      "consecuencias": "string", "tradeoffs": "string" }
  ],
  "riesgos": [                      ← NORMALIZAR desde SUB_RIESGOS:
                                       fusiona "riesgosSeguridadDetectados" + "modosDeFallo"
    { "vector": "string", "impacto": "BAJO | MEDIO | ALTO | CRÍTICO", "mitigacion": "string" }
  ],
  "devops": {                       ← NORMALIZAR desde SUB_DEVOPS:
                                       mapea "impactoInfra", "cambiosCICD", "estrategiaRollback"
    "impactoInfra": [...],
    "cambiosCICD": [...],
    "estrategiaRollback": "string"
  },
  "deudaTecnica": {                 ← NORMALIZAR desde SUB_DEUDA:
                                       "atajosDeDiseno" → "atajos"
                                       "refactorizacionesPendientes" → "refactorizaciones"
                                       "tbds" → "tbds"
    "atajos": [
      { "descripcion": "string", "impacto": "string", "planAmortizacion": "string" }
    ],
    "refactorizaciones": [
      { "componente": "string", "descripcion": "string", "urgencia": "string" }
    ],
    "tbds": [
      { "descripcion": "string", "owner": "string", "deadline": "string" }
    ]
  },
  "cambiosEsquema": [               ← de SUB_DATOS (campo "cambiosEsquema")
    { "entidad": "string", "tipo": "string", "descripcion": "string" }
  ],
  "migraciones": [                  ← de SUB_DATOS (campo "migraciones")
    { "descripcion": "string", "estrategia": "string", "riesgo": "string" }
  ],
  "integraciones": [                ← de SUB_INTEGRACIONES
    { "sistema": "string", "tipo": "string", "contrato": "string" }
  ],
  "itemsConfirmadosPorLT": []       ← OBLIGATORIO siempre presente
}

REGLAS DE NORMALIZACIÓN:
- "riesgosSeguridadDetectados" del SUB_RIESGOS → elementos de "riesgos" (usar campo "vector" para el nombre del riesgo)
- "modosDeFallo" del SUB_RIESGOS → elementos adicionales de "riesgos" (usar "escenario" como "vector")
- "atajosDeDiseno" del SUB_DEUDA → elementos de "deudaTecnica.atajos"
- "refactorizacionesPendientes" del SUB_DEUDA → elementos de "deudaTecnica.refactorizaciones"
- "impactoInfra" + "cambiosCICD" + "estrategiaRollback" del SUB_DEVOPS → objeto "devops"
- Si un campo no aplica para esta feature, usar lista vacía [] o string vacío, NUNCA omitir la clave.
"""


def _build_llm() -> AzureChatOpenAI:
    settings = get_settings()
    return AzureChatOpenAI(
        azure_endpoint=settings.azure_openai_endpoint,
        api_key=settings.azure_openai_api_key,
        azure_deployment=settings.azure_openai_deployment,
        api_version=settings.openai_api_version,
        temperature=0,
        max_retries=3,
    )


async def persistir_contexto_tecnico(estado: Grafo2Estado) -> dict[str, Any]:
    """Nodo: sintetiza aportes de la ronda técnica y persiste el contexto acumulado en MCP."""
    feature_id = estado["feature_id"]
    ronda = estado.get("ronda_actual", 1)
    contexto_existente = estado.get("contexto_acumulado", {})
    aportes_ronda = estado.get("aportes_ronda", [])
    respuesta_lt = estado.get("respuesta_lt")
    gi_borrador = estado.get("gi_borrador") or {}
    adrs_contexto = estado.get("adrs_contexto", [])

    log = logger.bind(feature_id=feature_id, ronda=ronda, nodo="persistir_contexto_tecnico")
    log.info("persistir_contexto_tecnico.INICIO", n_aportes=len(aportes_ronda))

    user_content = (
        f"Feature ID: {feature_id}\n"
        f"Ronda: {ronda}\n\n"
        f"Ítems abiertos actuales (para trazar cuáles quedan resueltos por la respuesta del LT):\n"
        + json.dumps(estado.get("items_abiertos", []), ensure_ascii=False)
        + f"\n\nGI Borrador (base de la definición técnica):\n{json.dumps(gi_borrador, ensure_ascii=False, indent=2)}\n\n"
        f"ADRs de contexto ({len(adrs_contexto)} cargados):\n"
        + json.dumps(adrs_contexto[:5], ensure_ascii=False, indent=2)  # primeros 5 para no saturar el contexto
        + f"\n\nContexto acumulado existente:\n{json.dumps(contexto_existente, ensure_ascii=False, indent=2)}\n\n"
        f"Aportes técnicos de esta ronda:\n{json.dumps(aportes_ronda, ensure_ascii=False, indent=2)}\n"
    )

    if respuesta_lt:
        payload_lt = respuesta_lt.get("payload", {})
        preguntas_tanda = payload_lt.get("preguntas_tanda", [])
        respuesta_texto = payload_lt.get("respuesta", "") or payload_lt.get("respuestas", "")
        tanda_id = payload_lt.get("tanda_id") or estado.get("tanda_id", "")

        log.info(
            "persistir_contexto_tecnico.RESPUESTA_LT",
            tanda_id=tanda_id,
            respuesta_texto_len=len(str(respuesta_texto)),
            n_preguntas_tanda=len(preguntas_tanda),
        )

        # Persistir respuesta del LT en MCP (registro durable)
        if tanda_id and respuesta_texto:
            settings = get_settings()
            await registrar_respuesta_lt(
                tanda_id=tanda_id,
                actor_id=settings.lt_actor_id,
                respuesta_texto=str(respuesta_texto),
                preguntas=preguntas_tanda,
            )

        if preguntas_tanda:
            user_content += (
                f"\nPreguntas técnicas que se le hicieron al LT en esta tanda:\n"
                + json.dumps(preguntas_tanda, ensure_ascii=False, indent=2)
            )
        user_content += (
            f"\nRespuesta del LT a las preguntas anteriores:\n{respuesta_texto}\n"
            f"\n(Payload completo de la respuesta):\n{json.dumps(respuesta_lt, ensure_ascii=False, indent=2)}"
        )

    try:
        llm = _build_llm()
        response = await llm.ainvoke([
            SystemMessage(content=_SINTESIS_SYSTEM),
            HumanMessage(content=user_content),
        ])

        raw = response.content if isinstance(response.content, str) else str(response.content)
        nuevo_contexto = _parse_contexto(raw, contexto_existente, aportes_ronda, log)

        # Persistir en MCP
        await upsert_contexto_tecnico(feature_id, nuevo_contexto)

        # Emitir RONDA_COMPLETADA al portal
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.RONDA_COMPLETADA,
                feature_id=feature_id,
                payload={"ronda": ronda, "n_aportes": len(aportes_ronda)},
            ),
        )

        log.info("persistir_contexto_tecnico.COMPLETADO")

        # Extraer ítems confirmados por LT del contexto sintetizado
        items_confirmados_nuevos: list[str] = nuevo_contexto.pop("itemsConfirmadosPorLT", [])
        items_confirmados_previos: list[str] = estado.get("items_confirmados_lt", [])
        items_confirmados_acum = list(dict.fromkeys(items_confirmados_previos + items_confirmados_nuevos))
        if items_confirmados_nuevos:
            log.info(
                "persistir_contexto_tecnico.ITEMS_CONFIRMADOS_LT",
                nuevos=items_confirmados_nuevos,
                total_acumulado=len(items_confirmados_acum),
            )

        return {
            "contexto_acumulado": nuevo_contexto,
            "aportes_ronda": [],   # Reset para la siguiente ronda
            "respuesta_lt": None,  # Reset — ya fue consumida y registrada en MCP
            "items_confirmados_lt": items_confirmados_acum,
        }

    except Exception as exc:
        log.error("persistir_contexto_tecnico.ERROR", error=str(exc), exc_info=True)
        # Fallback: merge simple sin síntesis LLM — no bloquea el loop
        contexto_fallback = dict(contexto_existente)
        contexto_fallback[f"ronda_{ronda}"] = {
            "aportes": aportes_ronda,
            "timestamp": datetime.now(tz=UTC).isoformat(),
        }
        if respuesta_lt:
            payload_lt = respuesta_lt.get("payload", {})
            items_confirmados = payload_lt.get("items_abiertos", [])
            contexto_fallback[f"respuesta_lt_ronda_{ronda}"] = {
                "preguntas": payload_lt.get("preguntas_tanda", []),
                "respuesta": payload_lt.get("respuesta", ""),
                "itemsConfirmadosPorLT": items_confirmados,
            }
            contexto_fallback["itemsConfirmadosPorLT"] = items_confirmados
        items_confirmados_fallback: list[str] = contexto_fallback.pop("itemsConfirmadosPorLT", [])
        items_confirmados_previos = estado.get("items_confirmados_lt", [])
        items_confirmados_acum = list(dict.fromkeys(items_confirmados_previos + items_confirmados_fallback))
        return {
            "contexto_acumulado": contexto_fallback,
            "aportes_ronda": [],
            "respuesta_lt": None,
            "items_confirmados_lt": items_confirmados_acum,
        }


def _parse_contexto(
    raw: str,
    fallback: dict[str, Any],
    aportes: list[dict[str, Any]],
    log: Any,
) -> dict[str, Any]:
    """Parsea el JSON del contexto acumulado sintetizado."""
    text = raw.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1]) if len(lines) > 2 else text

    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        log.warning("persistir_contexto_tecnico.JSON_PARSE_ERROR", error=str(exc))
        # Fallback: agregar aportes al contexto existente sin síntesis
        return {**fallback, "aportes_sin_sintetizar": aportes}
