"""Tipos y modelos de eventos WebSocket para Grafo 1 — Elicitación.

Define:
- TipoEventoWS: enum con los tipos de evento del Grafo 1
- EventoWS: modelo Pydantic con serialización JSON
- build_evento(): factory function
- payload_*(): helpers por tipo de evento
"""
from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class TipoEventoWS(StrEnum):
    """Tipos de evento WebSocket del Grafo 1."""

    GRAFO_INICIADO = "GRAFO_INICIADO"
    ANALIZANDO = "ANALIZANDO"
    WORKER_APORTE = "WORKER_APORTE"
    # Evaluación de alcance
    PLAN_ACTIVACION_LISTO = "PLAN_ACTIVACION_LISTO"
    # Ronda de elicitación
    RONDA_INICIADA = "RONDA_INICIADA"
    WORKER_COMPLETADO = "WORKER_COMPLETADO"
    RONDA_COMPLETADA = "RONDA_COMPLETADA"
    # Sub Crítico
    SUB_CRITICO_LISTO = "SUB_CRITICO_LISTO"
    SUB_CRITICO_EVALUACION = "SUB_CRITICO_EVALUACION"
    # HITL — tanda de preguntas
    INTERRUPT_HITL = "INTERRUPT_HITL"
    TANDA_RESPONDIDA = "TANDA_RESPONDIDA"
    RESPUESTA_PO_RECIBIDA = "RESPUESTA_PO_RECIBIDA"
    CIERRE_CONFIRMADO = "CIERRE_CONFIRMADO"
    AJUSTES_SOLICITADOS = "AJUSTES_SOLICITADOS"
    # GI Borrador
    GI_BORRADOR_LISTO = "GI_BORRADOR_LISTO"
    GI_BORRADOR_ACTUALIZADO = "GI_BORRADOR_ACTUALIZADO"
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
        """Serializa el evento a JSON con timestamp en ISO 8601."""
        return self.model_dump_json()

    def to_dict(self) -> dict[str, Any]:
        """Retorna el evento como dict JSON-serializable."""
        return self.model_dump(mode="json")


def build_evento(
    tipo: TipoEventoWS,
    feature_id: str,
    payload: dict[str, Any] | None = None,
) -> EventoWS:
    """Factory function para crear un EventoWS con timestamp automático."""
    return EventoWS(
        tipo_evento=tipo,
        feature_id=feature_id,
        payload=payload or {},
    )


# --- Payloads por tipo ---

def payload_worker_aporte(
    subagente: str,
    ronda: int,
    analisis: str,
    preguntas_generadas: list[dict[str, Any]],
    items_nuevos: list[str] | None = None,
    items_cerrados: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "subagente": subagente,
        "ronda": ronda,
        "analisis": analisis,
        "preguntasGeneradas": preguntas_generadas,
        "itemsNuevos": items_nuevos or [],
        "itemsCerrados": items_cerrados or [],
    }


def payload_grafo_error(nodo: str, error: str, reintentos: int) -> dict[str, Any]:
    return {
        "nodo": nodo,
        "error": error,
        "reintentos": reintentos,
        "mensaje": "El grafo terminó con error. La feature queda en ELICITANDO para re-disparo manual.",
    }


def payload_ronda_iniciada(ronda: int, workers_activos: list[str]) -> dict[str, Any]:
    return {"ronda": ronda, "workers_activos": workers_activos}


def payload_worker_completado(worker: str, ronda: int) -> dict[str, Any]:
    return {"worker": worker, "ronda": ronda}


def payload_sub_critico_listo(ronda: int, completitud_pct: int, items_abiertos: int) -> dict[str, Any]:
    return {"ronda": ronda, "completitud_pct": completitud_pct, "items_abiertos": items_abiertos}


def payload_interrupt_hitl(
    interrupt_id: str,
    tipo: str,
    estado: str,
    payload_interrupt: dict[str, Any],
) -> dict[str, Any]:
    return {
        "interrupt_id": interrupt_id,
        "tipo": tipo,
        "estado": estado,
        "payload_interrupt": payload_interrupt,
    }


def payload_gi_borrador_listo(gi_artefacto_id: str, interrupt_id: str) -> dict[str, Any]:
    return {"gi_artefacto_id": gi_artefacto_id, "interrupt_id": interrupt_id}


def payload_gi_borrador_actualizado(gi_artefacto_id: str, interrupt_id: str) -> dict[str, Any]:
    return {"gi_artefacto_id": gi_artefacto_id, "interrupt_id": interrupt_id, "es_actualizacion": True}


def payload_grafo_completado(estado_siguiente: str = "GI_BORRADOR") -> dict[str, Any]:
    return {
        "estado_siguiente": estado_siguiente,
        "mensaje": "GI Borrador aprobado. La elicitación ha concluido.",
    }


def payload_respuesta_duplicada_ignorada(interrupt_id: str) -> dict[str, Any]:
    return {
        "interrupt_id": interrupt_id,
        "mensaje": "Este interrupt ya fue respondido por otro cliente.",
    }
