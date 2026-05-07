"""Tipos y modelos de eventos WebSocket para Grafo 4 — Generación de PRD."""
from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class TipoEventoWS(StrEnum):
    """Tipos de evento WebSocket del Grafo 4."""

    GRAFO_INICIADO = "GRAFO_INICIADO"
    LEYENDO_CONTEXTO = "LEYENDO_CONTEXTO"
    # Ronda de generación de secciones
    RONDA_INICIADA = "RONDA_INICIADA"
    WORKER_COMPLETADO = "WORKER_COMPLETADO"
    RONDA_COMPLETADA = "RONDA_COMPLETADA"
    # Sub Consistencia
    CONFLICTOS_DETECTADOS = "CONFLICTOS_DETECTADOS"
    # Sub Crítico
    SUB_CRITICO_EVALUACION = "SUB_CRITICO_EVALUACION"
    # Sub Redactor
    PRD_ENSAMBLADO = "PRD_ENSAMBLADO"
    # HITL — revisión PRD por el LT
    PRD_REVISION_INTERRUPT = "PRD_REVISION_INTERRUPT"
    PRD_APROBADO = "PRD_APROBADO"
    PRD_EN_REVISION_PUNTUAL = "PRD_EN_REVISION_PUNTUAL"
    PRD_RECONSTRUYENDO = "PRD_RECONSTRUYENDO"
    INTERRUPT_HITL = "INTERRUPT_HITL"
    # Fin
    GRAFO_COMPLETADO = "GRAFO_COMPLETADO"
    GRAFO_ERROR = "GRAFO_ERROR"
    RESPUESTA_DUPLICADA_IGNORADA = "RESPUESTA_DUPLICADA_IGNORADA"


class EventoWS(BaseModel):
    """Mensaje WebSocket enviado del servidor al cliente."""

    tipo_evento: TipoEventoWS
    prd_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(tz=UTC))
    payload: dict[str, Any] = Field(default_factory=dict)

    def to_json(self) -> str:
        return self.model_dump_json()

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


def build_evento(
    tipo: TipoEventoWS,
    prd_id: str,
    payload: dict[str, Any] | None = None,
) -> EventoWS:
    return EventoWS(
        tipo_evento=tipo,
        prd_id=prd_id,
        payload=payload or {},
    )


# --- Payload helpers ---

def payload_grafo_error(nodo: str, error: str) -> dict[str, Any]:
    return {
        "nodo": nodo,
        "error": error,
        "mensaje": "El grafo terminó con error. El PRD queda pendiente para re-disparo manual.",
    }


def payload_grafo_completado(prd_id: str) -> dict[str, Any]:
    return {
        "prd_id": prd_id,
        "estado_siguiente": "APROBADO",
        "mensaje": "PRD aprobado por el LT. Las HUs han sido marcadas como CON_PRD.",
    }


def payload_ronda_iniciada(ronda: int, workers: list[str]) -> dict[str, Any]:
    return {"ronda": ronda, "workers": workers}


def payload_worker_completado(worker: str, ronda: int) -> dict[str, Any]:
    return {"worker": worker, "ronda": ronda}


def payload_conflictos(detectados: list, resueltos: list) -> dict[str, Any]:
    return {
        "detectados": len(detectados),
        "resueltos": len(resueltos),
        "pendientes": len(detectados) - len(resueltos),
    }


def payload_subcritico(implementable: bool, secciones_problematicas: list[str]) -> dict[str, Any]:
    return {
        "implementable": implementable,
        "secciones_problematicas": secciones_problematicas,
    }


def payload_prd_revision(interrupt_id: str, prd_markdown: str, mapa_conflictos: dict) -> dict[str, Any]:
    return {
        "interrupt_id": interrupt_id,
        "prd_markdown": prd_markdown,
        "mapa_conflictos": mapa_conflictos,
    }
