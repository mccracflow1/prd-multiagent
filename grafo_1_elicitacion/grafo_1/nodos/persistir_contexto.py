"""persistir_contexto.py — Sintetiza los aportes de la ronda y actualiza el contexto acumulado en MCP.

Nodo que se ejecuta después de cada ronda de workers (y después de incorporar respuestas del PO).
- Sintetiza los aportes de aportes_ronda con el contexto_acumulado existente
- Llama a mcp_contexto.upsert_contexto_sesion para persistir en MCP
- Limpia aportes_ronda del estado (se reinicia para la siguiente ronda)
"""
from __future__ import annotations

import json
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_1.config import get_settings
from grafo_1.estado import Grafo1Estado
from grafo_1.herramientas.mcp_contexto import upsert_contexto_sesion
from grafo_1.herramientas.mcp_sesion import registrar_respuesta_po
from grafo_1.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_1.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)

_SINTESIS_SYSTEM = """\
Eres el Orquestador del Grafo 1 realizando la síntesis de ronda.

Tu tarea es integrar los aportes de los workers de esta ronda con el contexto acumulado existente.

## Reglas de síntesis

- El contexto acumulado es aditivo: cada ronda agrega o refina, nunca borra.
- Elimina redundancias (aportes que ya están cubiertos en el contexto acumulado).
- Identifica aportes contradictorios entre workers y señálalos como tensiones a resolver.
- Si hay respuestas del PO, incorpóralas al contexto como hechos confirmados.

## Campo CRÍTICO: itemsConfirmadosPorPO

Si recibes una respuesta del PO en el input, DEBES incluir en el JSON de salida un campo
`itemsConfirmadosPorPO` que sea una lista de strings. Cada string debe ser el nombre exacto
de un ítem abierto de la lista de ítems abiertos actuales que la respuesta del PO RESUELVE
total o parcialmente.

Este campo es lo que el Sub Crítico usa para cerrar ítems — sin él, los ítems nunca se cierran.

Ejemplo: si el PO respondió "El bloqueo es temporal, 3 intentos" y los ítems abiertos incluyen
"Bloqueo de cuentas" y "Manejo de errores de autenticación", entonces:
`"itemsConfirmadosPorPO": ["Bloqueo de cuentas", "Manejo de errores de autenticación"]`

Si no hubo respuesta del PO en esta ronda: `"itemsConfirmadosPorPO": []`

## SCHEMA CANÓNICO DE SALIDA — OBLIGATORIO

El contexto acumulado de salida DEBE usar EXACTAMENTE estas claves, sin importar los nombres
que hayan usado los workers en sus aportes. Tu responsabilidad es normalizar extrayendo desde
cada campo `aportes` de cada worker y fusionándolo en las claves canónicas:

{
  "reglasNegocio": [               ← de SUB_FUNCIONAL: aportes["reglasNegocio"]
    { "id": "str", "descripcion": "str", "condicion": "str", "tipo": "str" }
  ],
  "casosDeUso": [                  ← de SUB_FUNCIONAL: aportes["casosDeUso"]
    { "id": "str", "titulo": "str", "actor": "str", "flujoNormal": "str",
      "flujoAlternativo": null, "precondiciones": null,
      "postcondiciones": null, "condicionesBorde": [] }
  ],
  "criteriosAceptacionPreliminares": [  ← de SUB_FUNCIONAL: aportes["criteriosAceptacionPreliminares"]
    { "id": "str", "descripcion": "str", "origenId": "str", "moscow": "str" }
  ],
  "stakeholdersIREB": [            ← de SUB_FUNCIONAL: aportes["stakeholdersIREB"]
    { "nombre": "str", "categoria": "str", "requisitoORestriccion": "str" }
  ],
  "calidadRequisitos": [           ← de SUB_FUNCIONAL: aportes["calidadRequisitos"]
    { "requisitoId": "str", "dimensionFallida": "str",
      "descripcionProblema": "str", "accionRequerida": "str" }
  ],
  "requirementsSmells": [          ← de SUB_FUNCIONAL: aportes["requirementsSmells"]
    { "tipo": "str", "texto": "str", "descripcion": "str", "sugerencia": "str" }
  ],
  "flujosUX": [                    ← de SUB_UX: aportes["flujosUX"]
    { "pantalla": "str", "estadosUI": [], "accesibilidad": null }
  ],
  "interaccionesNoTriviales": [    ← de SUB_UX: aportes["interaccionesNoTriviales"]
    { "descripcion": "str", "tipo": "str" }
  ],
  "entidadesDatos": [              ← de SUB_DATOS: aportes["entidadesDatos"]
    { "nombre": "str", "accion": "str", "owner": "str", "cicloVida": "str", "sensible": true }
  ],
  "impactoEsquema": "str",         ← de SUB_DATOS: aportes["impactoEsquema"]
  "impacto": {                     ← de SUB_IMPACTO: aportes["impacto"]
    "modulosAfectados": [],
    "featuresAfectadas": [],
    "superficieRegresion": "str"
  },
  "requisitosLegales": [           ← de SUB_LEGAL: aportes["requisitosLegales"]
    { "tipo": "str", "descripcion": "str", "aplicable": true }
  ],
  "alcanceMVP": "str",             ← de SUB_PO: aportes["alcanceMVP"]
  "segmentacion": "str",           ← de SUB_PO: aportes["segmentacion"]
  "restriccionesTecnicas": [       ← de SUB_LT: aportes["restriccionesTecnicas"]
    { "descripcion": "str", "impactoFuncional": "str" }
  ],
  "viabilidadTecnica": {           ← de SUB_LT: sintetiza riesgos y componentes implicados
    "riesgosTecnicosTemprano": [],
    "componentesImplicados": [],
    "dependenciasTecnicasInternas": []
  },
  "dependenciasExternas": [        ← de SUB_CONTEXTO: aportes["dependenciasExternas"]
    { "sistema": "str", "tipo": "str", "descripcion": "str" }
  ],
  "casosBorde": [                  ← de SUB_CONTEXTO: aportes["casosBorde"]
    { "descripcion": "str", "impacto": "str" }
  ],
  "itemsConfirmadosPorPO": []      ← OBLIGATORIO siempre presente
}

REGLAS DE NORMALIZACIÓN:
- Cada worker anida sus aportes bajo el campo "aportes". Extrae de ahí y fusiona al schema canónico.
- Si el mismo campo existe en el contexto acumulado previo y en los aportes nuevos, haz merge
  de listas (agrega sin duplicar) o actualiza strings (el nuevo reemplaza al anterior).
- "alcanceMVP" y "segmentacion" son strings, se reemplazan si el nuevo es más específico.
- "impacto" es un objeto, sus sub-arrays se fusionan; "superficieRegresion" se reemplaza.
- "viabilidadTecnica" se construye desde campos dispersos de SUB_LT:
  "riesgosTecnicosTemprano", "componentesImplicados", "dependenciasTecnicasInternas".
- Si un campo no aplica para esta feature, usar lista vacía [] o string vacío. NUNCA omitir la clave.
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


async def persistir_contexto(estado: Grafo1Estado) -> dict[str, Any]:
    """Nodo: sintetiza aportes de la ronda y persiste el contexto acumulado en MCP."""
    feature_id = estado["feature_id"]
    ronda = estado.get("ronda_actual", 1)
    contexto_existente = estado.get("contexto_acumulado", {})
    aportes_ronda = estado.get("aportes_ronda", [])
    respuesta_po = estado.get("respuesta_po")
    se_diag = estado.get("se_diag") or {}
    se_comp = estado.get("se_comp") or {}

    log = logger.bind(feature_id=feature_id, ronda=ronda, nodo="persistir_contexto")
    log.info("persistir_contexto.INICIO", n_aportes=len(aportes_ronda))

    user_content = (
        f"Feature ID: {feature_id}\n"
        f"Ronda: {ronda}\n\n"
        f"Ítems abiertos actuales (para trazar cuáles quedan resueltos por la respuesta del PO):\n"
        + json.dumps(estado.get("items_abiertos", []), ensure_ascii=False)
        + f"\n\nDiagnóstico original (SE_DIAG):\n{json.dumps(se_diag, ensure_ascii=False, indent=2)}\n\n"
        f"Comprensión original (SE_COMP):\n{json.dumps(se_comp, ensure_ascii=False, indent=2)}\n\n"
        f"Contexto acumulado existente:\n{json.dumps(contexto_existente, ensure_ascii=False, indent=2)}\n\n"
        f"Aportes nuevos de esta ronda:\n{json.dumps(aportes_ronda, ensure_ascii=False, indent=2)}\n"
    )

    if respuesta_po:
        # Incluir las preguntas que se hicieron junto con la respuesta del PO
        # para que el LLM entienda el contexto completo pregunta→respuesta
        preguntas_tanda = respuesta_po.get("payload", {}).get("preguntas_tanda", [])
        respuesta_texto = respuesta_po.get("payload", {}).get("respuesta", "")
        tanda_id = respuesta_po.get("payload", {}).get("tanda_id") or estado.get("tanda_id", "")

        log.info(
            "persistir_contexto.RESPUESTA_PO",
            tanda_id=tanda_id,
            respuesta_texto_len=len(respuesta_texto),
            n_preguntas_tanda=len(preguntas_tanda),
        )

        # Persistir respuesta del PO en MCP (respuestas_humano)
        if tanda_id and respuesta_texto:
            settings = get_settings()
            await registrar_respuesta_po(
                tanda_id=tanda_id,
                actor_id=settings.po_actor_id,
                respuesta_texto=respuesta_texto,
                preguntas=preguntas_tanda,
            )

        if preguntas_tanda:
            user_content += (
                f"\nPreguntas que se le hicieron al PO en esta tanda:\n"
                + json.dumps(preguntas_tanda, ensure_ascii=False, indent=2)
            )
        user_content += (
            f"\nRespuesta del PO a las preguntas anteriores:\n{respuesta_texto}\n"
            f"\n(Payload completo de la respuesta):\n{json.dumps(respuesta_po, ensure_ascii=False, indent=2)}"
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
        await upsert_contexto_sesion(feature_id, nuevo_contexto)

        # Emitir RONDA_COMPLETADA al portal
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.RONDA_COMPLETADA,
                feature_id=feature_id,
                payload={"ronda": ronda, "n_aportes": len(aportes_ronda)},
            ),
        )

        log.info("persistir_contexto.COMPLETADO")

        return {
            "contexto_acumulado": nuevo_contexto,
            "aportes_ronda": [],  # Reset para la siguiente ronda
            "respuesta_po": None,
        }

    except Exception as exc:
        log.error("persistir_contexto.ERROR", error=str(exc), exc_info=True)
        # Fallback: merge simple sin síntesis LLM
        contexto_fallback = {**contexto_existente, f"ronda_{ronda}_aportes": aportes_ronda}
        return {
            "contexto_acumulado": contexto_fallback,
            "aportes_ronda": [],
            "respuesta_po": None,
        }


def _parse_contexto(
    raw: str,
    fallback: dict[str, Any],
    aportes: list[dict[str, Any]],
    log: structlog.stdlib.BoundLogger,
) -> dict[str, Any]:
    """Parsea el JSON del contexto acumulado sintetizado."""
    text = raw.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1]) if len(lines) > 2 else text

    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        log.warning("persistir_contexto.JSON_PARSE_ERROR", error=str(exc))
        # Fallback: agregar aportes al contexto existente sin síntesis
        return {**fallback, "aportes_sin_sintetizar": aportes}
