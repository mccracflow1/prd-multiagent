"""revisar_prd.py — Nodo HITL: pausa el grafo y espera la decisión del LT.

Usa LangGraph interrupt() para pausar y reanuda con la respuesta del LT.
Decisiones posibles:
  - APROBADO         → ir a finalizar_prd
  - REVISION_PUNTUAL → re-correr solo workers de secciones comentadas
  - RECONSTRUIR      → re-correr todos los workers con notas del LT
"""
from __future__ import annotations

import structlog
from langgraph.types import interrupt

from grafo_4.estado import Grafo4Estado
from grafo_4.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_4.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def revisar_prd(estado: Grafo4Estado) -> dict:
    prd_id = estado["prd_id"]
    interrupt_id = estado.get("interrupt_id_prd", "")

    log = logger.bind(prd_id=prd_id, interrupt_id=interrupt_id)
    log.info("nodo.revisar_prd.pausando")

    # Pausa el grafo — el runtime de LangGraph guarda el estado y espera
    respuesta: dict = interrupt(
        {
            "tipo": "PRD_REVISION",
            "prd_id": prd_id,
            "interrupt_id": interrupt_id,
            "mensaje": "Esperando revisión del LT",
        }
    )

    # ── Procesamiento de la respuesta del LT ──────────────────────────────────
    decision = respuesta.get("decision", "APROBADO")
    comentarios_lt: dict[str, str] = respuesta.get("comentarios", {})
    notas_reconstruir: str | None = respuesta.get("notas_reconstruir")

    log.info("nodo.revisar_prd.respuesta_recibida", decision=decision)

    # Determinar workers_afectados según la decisión
    workers_afectados: list[str] = []
    if decision == "REVISION_PUNTUAL":
        # Solo re-correr los workers cuyas secciones tienen comentarios
        from grafo_4.prompts.agentes import WORKER_A_SECCION
        seccion_a_worker = {v: k for k, v in WORKER_A_SECCION.items()}
        workers_afectados = [
            seccion_a_worker[seccion]
            for seccion in comentarios_lt
            if seccion in seccion_a_worker
        ]
        if not workers_afectados:
            # Si el LT no especificó secciones, re-correr todos
            workers_afectados = []

    # Emitir evento WS según decisión
    if decision == "APROBADO":
        await ws_manager.broadcast(
            prd_id,
            build_evento(TipoEventoWS.PRD_APROBADO, prd_id, {"decision": "APROBADO"}),
        )
    elif decision == "REVISION_PUNTUAL":
        await ws_manager.broadcast(
            prd_id,
            build_evento(
                TipoEventoWS.PRD_EN_REVISION_PUNTUAL,
                prd_id,
                {"secciones_afectadas": workers_afectados, "comentarios": comentarios_lt},
            ),
        )
    elif decision == "RECONSTRUIR":
        await ws_manager.broadcast(
            prd_id,
            build_evento(
                TipoEventoWS.PRD_RECONSTRUYENDO,
                prd_id,
                {"notas": notas_reconstruir or ""},
            ),
        )

    return {
        "lt_aprobo_prd": decision == "APROBADO",
        "lt_solicito_revision_puntual": decision == "REVISION_PUNTUAL",
        "lt_solicito_reconstruir": decision == "RECONSTRUIR",
        "comentarios_lt": comentarios_lt,
        "notas_reconstruir": notas_reconstruir,
        "workers_afectados": workers_afectados,
        # Limpiar interrupt
        "interrupt_id_prd": None,
    }
