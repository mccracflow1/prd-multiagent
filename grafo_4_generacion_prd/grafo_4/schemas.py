"""Schemas Pydantic para request/response de la API REST."""
from __future__ import annotations
from typing import Literal
from pydantic import BaseModel, Field
import uuid


# ── Lanzar ────────────────────────────────────────────────────────────────────

class LanzarPRDRequest(BaseModel):
    feature_id: str = Field(..., description="UUID del feature")
    proyecto_id: str = Field(..., description="UUID del proyecto")
    hu_ids: list[str] = Field(..., min_length=1, description="IDs de las HUs seleccionadas")


class LanzarPRDResponse(BaseModel):
    prd_id: str
    status: Literal["LANZADO"] = "LANZADO"


# ── HITL ──────────────────────────────────────────────────────────────────────

class HITLPRDRequest(BaseModel):
    interrupt_id: str
    tipo: Literal["APROBADO", "REVISION_PUNTUAL", "RECONSTRUIR"]
    payload: dict = Field(
        default_factory=dict,
        description="Payload libre: notas_lt, secciones_revisar, etc.",
    )


class HITLPRDResponse(BaseModel):
    status: Literal["ACEPTADO", "DUPLICADO_IGNORADO"]
    interrupt_id: str
    mensaje: str


# ── WebSocket eventos (para documentación) ────────────────────────────────────

class PRDStatus(BaseModel):
    """Payload de evento WS tipo PRD_STATUS_UPDATE."""
    fase: str
    ronda: int
    workers_completados: list[str] = Field(default_factory=list)
    mensaje: str = ""


class PRDInterruptPayload(BaseModel):
    """Payload de evento WS tipo PRD_REVISION_LT."""
    interrupt_id: str
    prd_markdown: str
    mapa_conflictos: dict
