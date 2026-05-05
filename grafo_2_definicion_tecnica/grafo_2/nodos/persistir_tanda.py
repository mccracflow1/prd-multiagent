"""persistir_tanda.py — Persiste la tanda de preguntas técnicas en MCP y crea el InterruptHITL.

Nodo que se ejecuta cuando el Sub Crítico detecta ítems abiertos que requieren
aclaraciones del LT (Líder Técnico).
Después de este nodo viene revisar_gi_final (interrupt HITL).
"""
from __future__ import annotations

import structlog

from grafo_2.estado import Grafo2Estado
from grafo_2.herramientas.mcp_interrupt import crear_interrupt, leer_interrupt_activo
from grafo_2.herramientas.mcp_sesion import actualizar_aportes_tanda, escribir_tanda_tecnica
from grafo_2.transporte.evento_ws import TipoEventoWS, build_evento, payload_grafo_error
from grafo_2.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def persistir_tanda(estado: Grafo2Estado) -> dict:  # type: ignore[type-arg]
    """Nodo: persiste la tanda de preguntas técnicas y crea el interrupt HITL al LT."""
    feature_id = estado["feature_id"]
    ronda = estado.get("ronda_actual", 1)
    sesion_id = estado.get("sesion_id", "")  # type: ignore[typeddict-item]
    aportes_ronda = estado.get("aportes_ronda", [])
    items_abiertos = estado.get("items_abiertos", [])

    log = logger.bind(feature_id=feature_id, ronda=ronda, nodo="persistir_tanda")
    log.info("persistir_tanda.INICIO")

    # Extraer preguntas generadas por el Sub Crítico para el LT
    preguntas: list[dict] = []  # type: ignore[type-arg]
    for aporte in aportes_ronda:
        if isinstance(aporte, dict) and "sub_critico_preguntas_lt" in aporte:
            preguntas = aporte["sub_critico_preguntas_lt"]
            break

    if not preguntas:
        log.warning("persistir_tanda.SIN_PREGUNTAS", items_abiertos=items_abiertos)
        # Generar pregunta genérica para no bloquear el loop
        preguntas = [
            {
                "id": f"gen-{ronda}-{i}",
                "worker": "SUB_CRITICO",
                "itemAbierto": item,
                "texto": f"¿Puede aclarar la decisión técnica sobre: {item}?",
            }
            for i, item in enumerate(items_abiertos[:3])
        ] or [
            {
                "id": f"gen-{ronda}-fallback",
                "worker": "SUB_CRITICO",
                "itemAbierto": "contexto técnico general",
                "texto": "¿Hay información técnica adicional sobre la feature que quiera compartir?",
            }
        ]

    try:
        # 0. Guardia: si ya existe un interrupt TANDA_PREGUNTAS activo, no crear otro.
        #    Esto protege contra dobles ejecuciones concurrentes del grafo.
        existing = await leer_interrupt_activo(feature_id)
        if existing and existing.get("tipo") == "TANDA_PREGUNTAS":
            existing_id = str(existing.get("id", ""))
            log.warning(
                "persistir_tanda.INTERRUPT_YA_EXISTENTE",
                interrupt_id=existing_id,
                ronda=ronda,
            )
            return {"tanda_id": existing.get("payload", {}).get("tanda_id", ""), "interrupt_id_tanda": existing_id}

        # 1. Persistir tanda de preguntas en MCP
        tanda_id = await escribir_tanda_tecnica(
            feature_id=feature_id,
            sesion_id=sesion_id,
            ronda=ronda,
            preguntas=preguntas,
        )

        # 1b. Persistir aportes de workers para rehidratación del historial
        worker_aportes = [
            a for a in aportes_ronda
            if isinstance(a, dict) and "sub_critico_preguntas_lt" not in a
        ]
        sub_critico_aporte = next(
            (a for a in aportes_ronda if isinstance(a, dict) and "sub_critico_preguntas_lt" in a),
            None,
        )
        aportes_para_persistir: dict = {"workers": worker_aportes}  # type: ignore[type-arg]
        if sub_critico_aporte:
            aportes_para_persistir["sub_critico"] = {
                "preguntasGeneradas": sub_critico_aporte.get("sub_critico_preguntas_lt", []),
            }
        await actualizar_aportes_tanda(tanda_id=tanda_id, aportes_workers=aportes_para_persistir)

        # 2. Crear InterruptHITL tipo TANDA_PREGUNTAS
        interrupt_payload = {
            "tanda_id": tanda_id,
            "ronda": ronda,
            "items_abiertos": items_abiertos,
            "preguntas": preguntas,
            "tipo": "TANDA_PREGUNTAS",
            "mensaje_al_lt": (
                f"El Sub Crítico técnico requiere aclaraciones (ronda {ronda}). "
                "Por favor responda las preguntas para continuar la definición técnica."
            ),
        }
        interrupt_id = await crear_interrupt(
            feature_id=feature_id,
            tipo="TANDA_PREGUNTAS",
            payload=interrupt_payload,
        )

        # 3. Emitir INTERRUPT_HITL al portal (pantalla S5)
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
