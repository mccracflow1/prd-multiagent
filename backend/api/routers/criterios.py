"""CRUD /criterios-gherkin"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, status

from ..dependencies import DbSession
from ...services import criterio_service
from ...schemas.domain import CriterioGherkinCreate, CriterioGherkinRead, CriterioGherkinUpdate

router = APIRouter(prefix="/criterios-gherkin", tags=["Criterios Gherkin"])

# ── Constants ────────────────────────────────────────────────────────────────
_NOT_FOUND_MSG = "Criterio no encontrado"


@router.post("/", response_model=CriterioGherkinRead, status_code=status.HTTP_201_CREATED)
async def crear_criterio(data: CriterioGherkinCreate, db: DbSession) -> CriterioGherkinRead:
    """Create a new Gherkin acceptance criterion."""
    return await criterio_service.create(db, obj_in=data.model_dump())


@router.get("/", response_model=list[CriterioGherkinRead])
async def listar_criterios(
    db: DbSession, hu_id: uuid.UUID | None = None
) -> list[CriterioGherkinRead]:
    """List Gherkin criteria, optionally filtered by user story."""
    if hu_id:
        return await criterio_service.listar_por_hu(db, hu_id=hu_id)
    return await criterio_service.list(db)


@router.get("/{criterio_id}", response_model=CriterioGherkinRead)
async def obtener_criterio(criterio_id: uuid.UUID, db: DbSession) -> CriterioGherkinRead:
    """Retrieve a single Gherkin criterion by ID."""
    obj = await criterio_service.get(db, criterio_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.put("/{criterio_id}", response_model=CriterioGherkinRead)
async def actualizar_criterio(
    criterio_id: uuid.UUID, data: CriterioGherkinUpdate, db: DbSession
) -> CriterioGherkinRead:
    """Update an existing Gherkin criterion."""
    obj = await criterio_service.update(
        db, id=criterio_id, obj_in=data.model_dump(exclude_unset=True)
    )
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.delete("/{criterio_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_criterio(criterio_id: uuid.UUID, db: DbSession) -> None:
    """Delete a Gherkin criterion by ID."""
    ok = await criterio_service.delete(db, id=criterio_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
