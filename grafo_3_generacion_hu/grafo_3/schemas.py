"""schemas.py — Modelos Pydantic de request/response del Grafo 3."""
from __future__ import annotations

from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class TipoRespuestaHITLGrafo3(StrEnum):
    """Tipos de respuesta HITL del PO al Grafo 3."""

    APROBAR_PLAN = "APROBAR_PLAN"          # PO aprueba el plan de HUs
    RECHAZAR_PLAN = "RECHAZAR_PLAN"        # PO rechaza el plan (se re-planifica)
    APROBAR_HUS = "APROBAR_HUS"            # PO aprueba todas las HUs generadas
    SOLICITAR_ITERACION = "SOLICITAR_ITERACION"  # PO pide iteración en HUs específicas


class RespuestaHITLRequest(BaseModel):
    """Request del portal para responder un interrupt HITL del Grafo 3."""

    interrupt_id: UUID
    tipo: TipoRespuestaHITLGrafo3
    payload: dict[str, Any] = Field(default_factory=dict)


class RespuestaHITLResponse(BaseModel):
    """Response del router HITL."""

    status: str  # "ACEPTADO" | "DUPLICADO_IGNORADO"
    interrupt_id: UUID
    mensaje: str = ""


class LanzarGrafo3Request(BaseModel):
    """Request para lanzar el Grafo 3 para una feature."""

    feature_id: str
    proyecto_id: str = ""


class LanzarGrafo3Response(BaseModel):
    """Response del endpoint de lanzamiento."""

    status: str
    feature_id: str
    mensaje: str = ""
