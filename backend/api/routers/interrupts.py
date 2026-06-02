"""CRUD + operaciones HITL para /features/{fid}/hitl/"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status

from ..dependencies import DbSession, verify_service_token
from ...services import interrupt_service
from ...schemas.domain import (
    InterruptHITLCreate,
    InterruptHITLRead,
    InterruptHITLUpdate,
    InterruptResponder,
)
from ...models.domain import EstadoInterruptHITL

router = APIRouter(tags=["HITL"])

# ── Constants ────────────────────────────────────────────────────────────────
_NOT_FOUND_MSG = "Interrupt no encontrado"
_ALREADY_PROCESSED_MSG = "El interrupt ya fue respondido o procesado"
_ROL_KEY = "rol"
_TEXTO_KEY = "texto"
_RESPONDIDO_EN_KEY = "respondido_en"


@router.post("/interrupts/", response_model=InterruptHITLRead, status_code=status.HTTP_201_CREATED)
async def crear_interrupt(data: InterruptHITLCreate, db: DbSession) -> InterruptHITLRead:
    """Create a new HITL interrupt record."""
    return await interrupt_service.create(db, obj_in=data.model_dump())


@router.get("/features/{feature_id}/hitl/activo", response_model=InterruptHITLRead | None)
async def get_interrupt_activo(
    feature_id: uuid.UUID, db: DbSession
) -> InterruptHITLRead | None:
    """Return the active (awaiting response) HITL interrupt for a feature."""
    return await interrupt_service.get_activo(db, feature_id=feature_id)


@router.post("/features/{feature_id}/hitl/responder", response_model=InterruptHITLRead)
async def responder_interrupt(
    feature_id: uuid.UUID,
    data: InterruptResponder,
    db: DbSession,
) -> InterruptHITLRead:
    """Record a human response to an active HITL interrupt."""
    interrupt = await interrupt_service.get(db, data.interrupt_id)
    if not interrupt or interrupt.feature_id != feature_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    if interrupt.estado != EstadoInterruptHITL.ESPERANDO_RESPUESTA:
        raise HTTPException(status.HTTP_409_CONFLICT, _ALREADY_PROCESSED_MSG)

    resultado = await interrupt_service.responder(
        db,
        interrupt_id=data.interrupt_id,
        respuesta={
            _TEXTO_KEY: data.respuesta,
            _ROL_KEY: data.rol,
            _RESPONDIDO_EN_KEY: datetime.now(timezone.utc).isoformat(),
        },
    )
    # Cada grafo LangGraph gestiona su propia reanudacion via su propio endpoint.
    # El backend central solo persiste el registro del interrupt para trazabilidad.
    return resultado


@router.get("/interrupts/{interrupt_id}", response_model=InterruptHITLRead)
async def obtener_interrupt(interrupt_id: uuid.UUID, db: DbSession) -> InterruptHITLRead:
    """Retrieve a single HITL interrupt by ID."""
    obj = await interrupt_service.get(db, interrupt_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.put("/interrupts/{interrupt_id}", response_model=InterruptHITLRead)
async def actualizar_interrupt(
    interrupt_id: uuid.UUID, data: InterruptHITLUpdate, db: DbSession
) -> InterruptHITLRead:
    """Update an existing HITL interrupt."""
    obj = await interrupt_service.update(
        db, id=interrupt_id, obj_in=data.model_dump(exclude_unset=True)
    )
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.delete("/interrupts/{interrupt_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_interrupt(interrupt_id: uuid.UUID, db: DbSession) -> None:
    """Delete an HITL interrupt by ID."""
    ok = await interrupt_service.delete(db, id=interrupt_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)


@router.patch(
    "/interrupts/{interrupt_id}/procesar",
    status_code=status.HTTP_200_OK,
    summary="Marca un interrupt como PROCESADO - FR-024 deduplicacion",
    description=(
        "Endpoint interno usado por los grafos LangGraph (Grafo 3, etc.) para marcar "
        "atomicamente un interrupt como PROCESADO antes de reanudar el grafo. "
        "Retorna 404 si no existe, 409 si ya fue procesado o respondido."
    ),
)
async def procesar_interrupt(
    interrupt_id: uuid.UUID,
    db: DbSession,
    _token: str = Depends(verify_service_token),
) -> dict:
    """Marca el interrupt como PROCESADO de forma condicional (solo si esta ESPERANDO_RESPUESTA)."""
    obj = await interrupt_service.get(db, interrupt_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    if obj.estado != EstadoInterruptHITL.ESPERANDO_RESPUESTA:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"El interrupt ya fue procesado (estado actual: {obj.estado})",
        )
    result = await interrupt_service.marcar_procesado(db, interrupt_id=interrupt_id)
    return {"id": str(result.id), "estado": result.estado}
