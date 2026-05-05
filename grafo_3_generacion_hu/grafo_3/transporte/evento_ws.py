"""Tipos y modelos de eventos WebSocket para Grafo 3 — Generación de HU."""
from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class TipoEventoWS(StrEnum):
    """Tipos de evento WebSocket del Grafo 3."""

    GRAFO_INICIADO = "GRAFO_INICIADO"
    ANALIZANDO = "ANALIZANDO"
    # Plan de HUs
    PLAN_HU_LISTO = "PLAN_HU_LISTO"
    PLAN_REVISION_INTERRUPT = "PLAN_REVISION_INTERRUPT"
    PLAN_APROBADO = "PLAN_APROBADO"
    PLAN_RECHAZADO = "PLAN_RECHAZADO"
    # Ronda de generación de HUs
    RONDA_INICIADA = "RONDA_INICIADA"
    WORKER_COMPLETADO = "WORKER_COMPLETADO"
    HU_GENERADA = "HU_GENERADA"
    RONDA_COMPLETADA = "RONDA_COMPLETADA"
    # Sub Crítico
    SUB_CRITICO_EVALUACION = "SUB_CRITICO_EVALUACION"
    # HITL — revisión HUs por el PO
    HUS_LISTAS = "HUS_LISTAS"
    HU_REVISION_INTERRUPT = "HU_REVISION_INTERRUPT"
    HU_APROBADAS = "HU_APROBADAS"
    HU_EN_ITERACION = "HU_EN_ITERACION"
    # Fin
    GRAFO_COMPLETADO = "GRAFO_COMPLETADO"
    GRAFO_ERROR = "GRAFO_ERROR"
    RESPUESTA_DUPLICADA_IGNORADA = "RESPUESTA_DUPLICADA_IGNORADA"
    INTERRUPT_HITL = "INTERRUPT_HITL"


class EventoWS(BaseModel):
    """Mensaje WebSocket enviado del servidor al cliente."""

    tipo_evento: TipoEventoWS
    feature_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(tz=UTC))
    payload: dict[str, Any] = Field(default_factory=dict)

    def to_json(self) -> str:
        return self.model_dump_json()

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


def build_evento(
    tipo: TipoEventoWS,
    feature_id: str,
    payload: dict[str, Any] | None = None,
) -> EventoWS:
    return EventoWS(
        tipo_evento=tipo,
        feature_id=feature_id,
        payload=payload or {},
    )


# --- Payload helpers ---

def payload_grafo_error(nodo: str, error: str, reintentos: int) -> dict[str, Any]:
    return {
        "nodo": nodo,
        "error": error,
        "reintentos": reintentos,
        "mensaje": "El grafo terminó con error. La feature queda en GENERANDO_HU para re-disparo manual.",
    }


def payload_grafo_completado() -> dict[str, Any]:
    return {
        "estado_siguiente": "HU_APROBADAS",
        "mensaje": "Historias de Usuario aprobadas por el PO. La feature está lista para desarrollo.",
    }
