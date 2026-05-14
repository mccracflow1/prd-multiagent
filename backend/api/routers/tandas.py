"""CRUD /tandas-preguntas"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, status

from ..dependencies import DbSession
from ...services import tanda_service
from ...schemas.domain import TandaPreguntasCreate, TandaPreguntasRead, TandaPreguntasUpdate

router = APIRouter(prefix="/tandas-preguntas", tags=["Tandas Preguntas"])

# ── Constants ────────────────────────────────────────────────────────────────
_NOT_FOUND_MSG = "Tanda no encontrada"


@router.post("/", response_model=TandaPreguntasRead, status_code=status.HTTP_201_CREATED)
async def crear_tanda(data: TandaPreguntasCreate, db: DbSession) -> TandaPreguntasRead:
    """Create a new question batch (tanda)."""
    return await tanda_service.create(db, obj_in=data.model_dump())


@router.get("/", response_model=list[TandaPreguntasRead])
async def listar_tandas(
    db: DbSession, sesion_id: uuid.UUID | None = None
) -> list[TandaPreguntasRead]:
    """List question batches, optionally filtered by elicitation session."""
    if sesion_id:
        return await tanda_service.listar_por_sesion(db, sesion_id=sesion_id)
    return await tanda_service.list(db)


@router.get("/{tanda_id}", response_model=TandaPreguntasRead)
async def obtener_tanda(tanda_id: uuid.UUID, db: DbSession) -> TandaPreguntasRead:
    """Retrieve a single question batch by ID."""
    obj = await tanda_service.get(db, tanda_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.put("/{tanda_id}", response_model=TandaPreguntasRead)
async def actualizar_tanda(
    tanda_id: uuid.UUID, data: TandaPreguntasUpdate, db: DbSession
) -> TandaPreguntasRead:
    """Update an existing question batch."""
    obj = await tanda_service.update(
        db, id=tanda_id, obj_in=data.model_dump(exclude_unset=True)
    )
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.delete("/{tanda_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_tanda(tanda_id: uuid.UUID, db: DbSession) -> None:
    """Delete a question batch by ID."""
    ok = await tanda_service.delete(db, id=tanda_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
