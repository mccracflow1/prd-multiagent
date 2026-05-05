"""consolidar_gi.py — Consolida el GI Borrador desde el contexto acumulado completo.

Nodo que se ejecuta cuando el Sub Crítico declara completitud total (o cuando el PO
solicita ajustes al GI Borrador ya generado).

- Llama al LLM con el contexto acumulado completo para producir el GI Borrador
- Persiste en MCP via mcp_gi.upsert_gi_borrador
- Crea InterruptHITL para que el PO revise el GI en pantalla S4
- Emite GI_BORRADOR_LISTO al portal SSE
"""
from __future__ import annotations

import json
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from grafo_1.config import get_settings
from grafo_1.estado import Grafo1Estado
from grafo_1.herramientas.mcp_contexto import leer_contexto_sesion
from grafo_1.herramientas.mcp_gi import upsert_gi_borrador
from grafo_1.herramientas.mcp_interrupt import crear_interrupt
from grafo_1.prompts.agentes import CONSOLIDAR_GI_SYSTEM
from grafo_1.schemas import GiBorrador
from grafo_1.servicios.cliente_interno import señalizar_gi_borrador
from grafo_1.transporte.evento_ws import TipoEventoWS, build_evento, payload_grafo_error
from grafo_1.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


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


# Claves canónicas que el sintetizador del Grafo 1 debe producir.
# Si al menos una tiene contenido, el contexto en estado es válido.
_CLAVES_RELEVANTES_GI = (
    "reglasNegocio",
    "casosDeUso",
    "criteriosAceptacionPreliminares",
    "stakeholdersIREB",
    "flujosUX",
    "entidadesDatos",
)


def _contexto_en_estado_util(ctx: dict[str, Any]) -> bool:
    """Retorna True si el contexto acumulado en estado contiene al menos
    una clave canónica del GI Borrador con datos reales (lista no vacía o dict no vacío).
    """
    if not ctx:
        return False
    return any(
        bool(ctx.get(k))
        for k in _CLAVES_RELEVANTES_GI
    )


async def consolidar_gi(estado: Grafo1Estado) -> dict[str, Any]:
    """Nodo: consolida el GI Borrador y crea el interrupt de revisión del PO."""
    feature_id = estado["feature_id"]
    ronda = estado.get("ronda_actual", 1)
    contexto_acumulado = estado.get("contexto_acumulado", {})
    se_diag = estado.get("se_diag") or {}
    se_comp = estado.get("se_comp") or {}
    ajustes_po = estado.get("ajustes_po")

    log = logger.bind(feature_id=feature_id, ronda=ronda, nodo="consolidar_gi")
    log.info("consolidar_gi.INICIO", tiene_ajustes=ajustes_po is not None)

    # --- Fallback a MCP si el contexto en estado está vacío ---
    if not _contexto_en_estado_util(contexto_acumulado):
        log.warning("consolidar_gi.CONTEXTO_VACIO_EN_ESTADO — leyendo desde MCP")
        contexto_acumulado = await leer_contexto_sesion(feature_id)
        if not contexto_acumulado:
            log.error("consolidar_gi.CONTEXTO_NO_ENCONTRADO_EN_MCP")

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload={"nodo": "consolidar_gi", "mensaje": "Consolidando GI Borrador..."},
        ),
    )

    user_content = (
        f"Feature ID: {feature_id}\n"
        f"Rondas completadas: {ronda}\n\n"
        f"SE_DIAG (base de contexto):\n{json.dumps(se_diag, ensure_ascii=False, indent=2)}\n\n"
        f"SE_COMP (base de contexto):\n{json.dumps(se_comp, ensure_ascii=False, indent=2)}\n\n"
        f"Contexto acumulado completo de la sesión de elicitación:\n{json.dumps(contexto_acumulado, ensure_ascii=False, indent=2)}\n"
    )

    if ajustes_po:
        user_content += f"\nAjustes solicitados por el PO:\n{ajustes_po}\n"

    try:
        llm = _build_llm()
        response = await llm.ainvoke([
            SystemMessage(content=CONSOLIDAR_GI_SYSTEM),
            HumanMessage(content=user_content),
        ])

        raw = response.content if isinstance(response.content, str) else str(response.content)
        gi_borrador = _parse_gi(raw, feature_id, log)

        # Persistir GI Borrador en MCP
        resultado = await upsert_gi_borrador(feature_id, gi_borrador)
        gi_artefacto_id = resultado.get("id", "") if isinstance(resultado, dict) else ""

        # Actualizar features.gi_artefacto_id en el API Backend
        await señalizar_gi_borrador(feature_id, gi_artefacto_id)

        # Crear interrupt para revisión del PO (pantalla S4)
        interrupt_payload = {
            "gi_artefacto_id": gi_artefacto_id,
            "gi_borrador": gi_borrador,
            "rondas_completadas": ronda,
            "mensaje_al_po": (
                f"El proceso de elicitación ha concluido tras {ronda} ronda(s). "
                "El GI Borrador está disponible para su revisión. "
                "Puede confirmar el cierre o solicitar ajustes."
            ),
        }
        interrupt_id = await crear_interrupt(
            feature_id=feature_id,
            tipo="TANDA_PREGUNTAS",  # Reutiliza el tipo — es una revisión del PO
            payload=interrupt_payload,
        )

        # Emitir GI_BORRADOR_LISTO al portal (dispara S4)
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.GI_BORRADOR_LISTO,
                feature_id=feature_id,
                payload={
                    "interrupt_id": interrupt_id,
                    "gi_artefacto_id": gi_artefacto_id,
                    "rondas_completadas": ronda,
                },
            ),
        )

        log.info(
            "consolidar_gi.COMPLETADO",
            gi_artefacto_id=gi_artefacto_id,
            interrupt_id=interrupt_id,
        )

        return {
            "gi_borrador": gi_borrador,
            "gi_artefacto_id": gi_artefacto_id,
            "interrupt_id_tanda": interrupt_id,
            "ajustes_po": None,  # Reset
            "po_solicito_ajustes": False,
            "fase_actual": "REVISION_GI",
        }

    except Exception as exc:
        log.error("consolidar_gi.ERROR", error=str(exc), exc_info=True)
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                feature_id=feature_id,
                payload=payload_grafo_error(
                    nodo="consolidar_gi",
                    error=str(exc),
                    reintentos=3,
                ),
            ),
        )
        return {"fase_actual": "ERROR", "error_mensaje": str(exc)}


def _parse_gi(raw: str, feature_id: str, log: structlog.stdlib.BoundLogger) -> dict[str, Any]:
    """Parsea y valida el JSON del GI Borrador con el modelo Pydantic GiBorrador.

    Si el LLM omite campos opcionales, Pydantic los rellena con los defaults del schema.
    Esto garantiza que el GI siempre tiene TODOS los campos aunque el LLM sea perezoso.
    """
    text = raw.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        # Elimina la primera línea (```json) y la última (```)
        text = "\n".join(lines[1:-1]) if len(lines) > 2 else text

    try:
        raw_dict = json.loads(text)
        if "featureId" not in raw_dict:
            raw_dict["featureId"] = feature_id
        if "version" not in raw_dict:
            raw_dict["version"] = "BORRADOR"

        # Validar y rellenar defaults con Pydantic
        gi_model = GiBorrador.model_validate(raw_dict)
        gi_dict = gi_model.model_dump()

        # Log de secciones vacías para diagnóstico
        secciones_vacias = [
            k for k, v in gi_dict.items()
            if isinstance(v, list) and len(v) == 0
            and k not in ("itemsAbiertos",)  # itemsAbiertos puede ser vacío si todo OK
        ]
        if secciones_vacias:
            log.warning("consolidar_gi.SECCIONES_VACIAS", secciones=secciones_vacias)

        return gi_dict

    except json.JSONDecodeError as exc:
        log.error("consolidar_gi.JSON_PARSE_ERROR", error=str(exc))
        return GiBorrador(
            featureId=feature_id,
            version="BORRADOR",
            descripcionFuncional="Error al parsear el GI Borrador — requiere revisión manual.",
            itemsAbiertos=[f"GI Borrador no pudo ser parseado. Raw: {raw[:200]}"],
        ).model_dump()
    except Exception as exc:
        log.error("consolidar_gi.VALIDATION_ERROR", error=str(exc))
        # Intentar retornar lo que se pudo parsear, con campos faltantes como defaults
        try:
            partial = json.loads(text) if text else {}
            partial.setdefault("featureId", feature_id)
            partial.setdefault("version", "BORRADOR")
            partial.setdefault("itemsAbiertos", [f"Validación parcial: {exc}"])
            gi_model = GiBorrador.model_validate(partial, strict=False)
            return gi_model.model_dump()
        except Exception:
            return GiBorrador(
                featureId=feature_id,
                version="BORRADOR",
                descripcionFuncional="Error de validación en el GI Borrador.",
                itemsAbiertos=[str(exc)],
            ).model_dump()
