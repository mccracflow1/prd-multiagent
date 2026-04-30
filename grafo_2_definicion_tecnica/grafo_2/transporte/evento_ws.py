"""Tipos y modelos de eventos WebSocket para Grafo 2 — Definición Técnica."""
from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class TipoEventoWS(StrEnum):
    """Tipos de evento WebSocket del Grafo 2."""

    GRAFO_INICIADO = "GRAFO_INICIADO"
    ANALIZANDO = "ANALIZANDO"
    WORKER_APORTE = "WORKER_APORTE"
    # Plan de activación
    PLAN_ACTIVACION_LISTO = "PLAN_ACTIVACION_LISTO"
    # Ronda de definición técnica
    RONDA_INICIADA = "RONDA_INICIADA"
    WORKER_COMPLETADO = "WORKER_COMPLETADO"
    RONDA_COMPLETADA = "RONDA_COMPLETADA"
    # Sub Crítico
    SUB_CRITICO_LISTO = "SUB_CRITICO_LISTO"
    SUB_CRITICO_EVALUACION = "SUB_CRITICO_EVALUACION"
    # HITL — tanda de preguntas técnicas
    INTERRUPT_HITL = "INTERRUPT_HITL"
    TANDA_RESPONDIDA = "TANDA_RESPONDIDA"
    RESPUESTA_LT_RECIBIDA = "RESPUESTA_LT_RECIBIDA"
    # HITL — revisión GI Final
    GI_FINAL_LISTO = "GI_FINAL_LISTO"
    GI_FINAL_ACTUALIZADO = "GI_FINAL_ACTUALIZADO"
    GI_REVISION_INTERRUPT = "GI_REVISION_INTERRUPT"
    CIERRE_CONFIRMADO = "CIERRE_CONFIRMADO"
    AJUSTES_SOLICITADOS = "AJUSTES_SOLICITADOS"
    # ADRs
    ADR_ESCRITO = "ADR_ESCRITO"
    # Fin
    GRAFO_COMPLETADO = "GRAFO_COMPLETADO"
    GRAFO_ERROR = "GRAFO_ERROR"
    RESPUESTA_DUPLICADA_IGNORADA = "RESPUESTA_DUPLICADA_IGNORADA"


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


# --- Payloads helpers ---

def payload_grafo_error(nodo: str, error: str, reintentos: int) -> dict[str, Any]:
    return {
        "nodo": nodo,
        "error": error,
        "reintentos": reintentos,
        "mensaje": "El grafo terminó con error. La feature queda en DEFINIENDO_REQ_TECNICOS para re-disparo manual.",
    }


def payload_worker_aporte(
    subagente: str,
    ronda: int,
    analisis: str,
    items_nuevos: list[str] | None = None,
    items_cerrados: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "subagente": subagente,
        "ronda": ronda,
        "analisis": analisis,
        "itemsNuevos": items_nuevos or [],
        "itemsCerrados": items_cerrados or [],
    }


def payload_gi_final_listo(gi_artefacto_id: str, interrupt_id: str) -> dict[str, Any]:
    return {"gi_artefacto_id": gi_artefacto_id, "interrupt_id": interrupt_id}


def payload_grafo_completado() -> dict[str, Any]:
    return {
        "estado_siguiente": "REQ_TECNICOS_APROBADOS",
        "mensaje": "GI Final aprobado. La definición técnica ha concluido.",
    }


def payload_respuesta_duplicada_ignorada(interrupt_id: str) -> dict[str, Any]:
    return {
        "interrupt_id": interrupt_id,
        "mensaje": "Este interrupt ya fue respondido por otro cliente.",
    }
