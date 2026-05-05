"""schemas.py — Modelos Pydantic de request/response del Grafo 2."""
from __future__ import annotations

from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class TipoRespuestaHITL(StrEnum):
    """Tipos de respuesta HITL del LT al Grafo 2."""

    RESPUESTA_TANDA = "RESPUESTA_TANDA"    # LT respondió preguntas técnicas
    CONFIRMAR_CIERRE = "CONFIRMAR_CIERRE"  # LT aprobó el GI Final
    SOLICITAR_AJUSTES = "SOLICITAR_AJUSTES"  # LT pide cambios al GI Final


class RespuestaHITLRequest(BaseModel):
    """Request del portal para responder un interrupt HITL del Grafo 2."""

    interrupt_id: UUID
    tipo: TipoRespuestaHITL
    payload: dict[str, Any] = Field(default_factory=dict)


class RespuestaHITLResponse(BaseModel):
    """Response del router HITL."""

    status: str  # "ACEPTADO" | "DUPLICADO_IGNORADO"
    interrupt_id: UUID
    mensaje: str = ""


class LanzarGrafo2Request(BaseModel):
    """Request para lanzar el Grafo 2 para una feature."""

    feature_id: str
    proyecto_id: str = ""
    repo_url: str | None = None


class LanzarGrafo2Response(BaseModel):
    """Response del endpoint de lanzamiento."""

    status: str
    feature_id: str
    mensaje: str = ""
