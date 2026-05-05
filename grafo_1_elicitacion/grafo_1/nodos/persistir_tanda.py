"""persistir_tanda.py — Persiste la tanda de preguntas en MCP y crea el InterruptHITL.

Nodo que se ejecuta cuando el Sub Crítico detecta ítems abiertos.
Después de este nodo viene revisar_elicitacion (interrupt HITL).
"""
from __future__ import annotations

import structlog

from grafo_1.estado import Grafo1Estado
from grafo_1.herramientas.mcp_interrupt import crear_interrupt
from grafo_1.herramientas.mcp_sesion import actualizar_aportes_tanda, escribir_tanda_preguntas
from grafo_1.transporte.evento_ws import TipoEventoWS, build_evento, payload_grafo_error
from grafo_1.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def persistir_tanda(estado: Grafo1Estado) -> dict:  # type: ignore[type-arg]
    """Nodo: persiste la tanda de preguntas y crea el interrupt HITL."""
    feature_id = estado["feature_id"]
    ronda = estado.get("ronda_actual", 1)
    sesion_id = estado.get("sesion_id", "")
    aportes_ronda = estado.get("aportes_ronda", [])
    items_abiertos = estado.get("items_abiertos", [])

    log = logger.bind(feature_id=feature_id, ronda=ronda, nodo="persistir_tanda")
    log.info("persistir_tanda.INICIO")

    # Extraer preguntas generadas por el Sub Crítico
    preguntas: list[dict] = []  # type: ignore[type-arg]
    for aporte in aportes_ronda:
        if isinstance(aporte, dict) and "sub_critico_preguntas" in aporte:
            preguntas = aporte["sub_critico_preguntas"]
            break

    if not preguntas:
        log.warning("persistir_tanda.SIN_PREGUNTAS", items_abiertos=items_abiertos)
        # Generar pregunta genérica para no bloquear el loop
        preguntas = [
            {
                "id": f"gen-{ronda}-0",
                "worker": "ORQUESTADOR",
                "itemAbierto": item,
                "texto": f"¿Puede proporcionar más información sobre: {item}?",
            }
            for item in items_abiertos[:3]
        ] or [
            {
                "id": f"gen-{ronda}-fallback",
                "worker": "ORQUESTADOR",
                "itemAbierto": "contexto general",
                "texto": "¿Hay información adicional sobre la feature que quiera compartir?",
            }
        ]

    try:
        # 1. Persistir tanda de preguntas en MCP
        tanda_id = await escribir_tanda_preguntas(
            feature_id=feature_id,
            sesion_id=sesion_id,
            ronda=ronda,
            preguntas=preguntas,
        )

        # 1b. Persistir aportes de workers para rehidratación del historial
        worker_aportes = [
            a for a in aportes_ronda
            if isinstance(a, dict) and "sub_critico_preguntas" not in a
        ]
        sub_critico_aporte = next(
            (a for a in aportes_ronda if isinstance(a, dict) and "sub_critico_preguntas" in a),
            None,
        )
        aportes_para_persistir: dict = {"workers": worker_aportes}
        if sub_critico_aporte:
            aportes_para_persistir["sub_critico"] = {
                "preguntasGeneradas": sub_critico_aporte.get("sub_critico_preguntas", []),
                "respuestasInternas": sub_critico_aporte.get("respuestas_internas", []),
            }
        await actualizar_aportes_tanda(tanda_id=tanda_id, aportes_workers=aportes_para_persistir)

        # 2. Crear InterruptHITL tipo TANDA_PREGUNTAS
        interrupt_payload = {
            "tanda_id": tanda_id,
            "ronda": ronda,
            "items_abiertos": items_abiertos,
            "preguntas": preguntas,
        }
        interrupt_id = await crear_interrupt(
            feature_id=feature_id,
            tipo="TANDA_PREGUNTAS",
            payload=interrupt_payload,
        )

        # 3. Emitir TANDA_PREGUNTAS al portal (pantalla S3)
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.INTERRUPT_HITL,
                feature_id=feature_id,
                payload={
                    "interrupt_id": interrupt_id,
                    "tanda_id": tanda_id,
                    "ronda": ronda,
                    "items_abiertos": items_abiertos,
                    "preguntas": preguntas,
                },
            ),
        )

        log.info(
            "persistir_tanda.COMPLETADO",
            tanda_id=tanda_id,
            interrupt_id=interrupt_id,
            n_preguntas=len(preguntas),
        )

        return {
            "tanda_id": tanda_id,
            "interrupt_id_tanda": interrupt_id,
        }

    except Exception as exc:
        log.error("persistir_tanda.ERROR", error=str(exc), exc_info=True)
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                feature_id=feature_id,
                payload=payload_grafo_error(
                    nodo="persistir_tanda",
                    error=str(exc),
                    reintentos=3,
                ),
            ),
        )
        return {"fase_actual": "ERROR", "error_mensaje": str(exc)}
