"""Tipos y modelos de eventos WebSocket para Grafo 0.

Define:
- TipoEventoWS: enum con los 12 tipos de evento
- EventoWS: modelo Pydantic con serialización JSON
- build_evento(): factory function
"""
from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class TipoEventoWS(StrEnum):
    """Los 12 tipos de evento WebSocket del Grafo 0."""

    GRAFO_INICIADO = "GRAFO_INICIADO"
    ANALIZANDO = "ANALIZANDO"
    DIAGNOSTICO_LISTO = "DIAGNOSTICO_LISTO"
    INTERRUPT_HITL = "INTERRUPT_HITL"
    DIAGNOSTICO_ACTUALIZADO = "DIAGNOSTICO_ACTUALIZADO"
    COMPRENSION_LISTA = "COMPRENSION_LISTA"
    COMPRENSION_ACTUALIZADA = "COMPRENSION_ACTUALIZADA"
    GRAFO_COMPLETADO = "GRAFO_COMPLETADO"
    GRAFO_TERMINADO_SIN_ARTEFACTOS = "GRAFO_TERMINADO_SIN_ARTEFACTOS"
    CONTENIDO_INVALIDO = "CONTENIDO_INVALIDO"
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


# --- Payloads mínimos por tipo (documentados en websocket-protocol.md) ---

def payload_grafo_iniciado(fase: str = "PRE_VALIDACION") -> dict[str, Any]:
    return {"fase": fase}


def payload_analizando(nodo: str, token: str) -> dict[str, Any]:
    return {"nodo": nodo, "token": token}


def payload_contenido_invalido(
    interrupt_id: str,
    motivo: str,
    ejemplo_esperado: str,
    intento: int,
    intentos_restantes: int,
) -> dict[str, Any]:
    return {
        "interrupt_id": interrupt_id,
        "motivo": motivo,
        "ejemplo_esperado": ejemplo_esperado,
        "intento": intento,
        "intentos_restantes": intentos_restantes,
    }


def payload_diagnostico_listo(se_diag: dict[str, Any], interrupt_id: str) -> dict[str, Any]:
    return {"interrupt_id": interrupt_id, "se_diag": se_diag}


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


def payload_diagnostico_actualizado(
    se_diag: dict[str, Any],
    interrupt_id: str,
) -> dict[str, Any]:
    return {"interrupt_id": interrupt_id, "es_actualizacion": True, "se_diag": se_diag}


def payload_comprension_lista(se_comp: dict[str, Any], interrupt_id: str) -> dict[str, Any]:
    return {"interrupt_id": interrupt_id, "se_comp": se_comp}


def payload_comprension_actualizada(
    se_comp: dict[str, Any],
    interrupt_id: str,
) -> dict[str, Any]:
    return {"interrupt_id": interrupt_id, "es_actualizacion": True, "se_comp": se_comp}


def payload_grafo_completado(
    estado_siguiente: str = "ELICITANDO",
) -> dict[str, Any]:
    return {
        "estado_siguiente": estado_siguiente,
        "mensaje": "Comprensión aprobada. El equipo de elicitación puede iniciar.",
    }


def payload_grafo_terminado_sin_artefactos(motivo: str) -> dict[str, Any]:
    return {
        "motivo": motivo,
        "mensaje": "La feature queda en estado DIAGNOSTICANDO. Puede reformularse desde la pantalla de creación.",
    }


def payload_grafo_error(nodo: str, error: str, reintentos: int) -> dict[str, Any]:
    return {
        "nodo": nodo,
        "error": error,
        "reintentos": reintentos,
        "mensaje": "El grafo terminó con error. La feature queda en DIAGNOSTICANDO para re-disparo manual.",
    }


def payload_respuesta_duplicada_ignorada(interrupt_id: str) -> dict[str, Any]:
    return {
        "interrupt_id": interrupt_id,
        "mensaje": "Este interrupt ya fue respondido por otro cliente.",
    }
