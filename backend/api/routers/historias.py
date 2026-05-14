"""CRUD /historias-usuario + revision PO."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, status

from ..dependencies import DbSession
from ...services import historia_service
from ...schemas.domain import HistoriaUsuarioCreate, HistoriaUsuarioRead, HistoriaUsuarioUpdate

router = APIRouter(prefix="/historias-usuario", tags=["Historias Usuario"])

# ── Constants ────────────────────────────────────────────────────────────────
_NOT_FOUND_MSG = "Historia no encontrada"


@router.post("/", response_model=HistoriaUsuarioRead, status_code=status.HTTP_201_CREATED)
async def crear_historia(data: HistoriaUsuarioCreate, db: DbSession) -> HistoriaUsuarioRead:
    """Create a new user story."""
    return await historia_service.create(db, obj_in=data.model_dump())


@router.get("/", response_model=list[HistoriaUsuarioRead])
async def listar_historias(
    db: DbSession, plan_desarrollo_id: uuid.UUID | None = None
) -> list[HistoriaUsuarioRead]:
    """List user stories, optionally filtered by development plan."""
    if plan_desarrollo_id:
        return await historia_service.listar_por_plan(
            db, plan_desarrollo_id=plan_desarrollo_id
        )
    return await historia_service.list(db)


@router.get("/{historia_id}", response_model=HistoriaUsuarioRead)
async def obtener_historia(historia_id: uuid.UUID, db: DbSession) -> HistoriaUsuarioRead:
    """Retrieve a single user story by ID."""
    obj = await historia_service.get(db, historia_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.patch("/{historia_id}", response_model=HistoriaUsuarioRead)
async def actualizar_historia(
    historia_id: uuid.UUID, data: HistoriaUsuarioUpdate, db: DbSession
) -> HistoriaUsuarioRead:
    """Revision PO: actualiza estado (APROBADA | EN_ITERACION) y comentario."""
    obj = await historia_service.update(
        db, id=historia_id, obj_in=data.model_dump(exclude_unset=True)
    )
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.delete("/{historia_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_historia(historia_id: uuid.UUID, db: DbSession) -> None:
    """Delete a user story by ID."""
    ok = await historia_service.delete(db, id=historia_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
