"""CRUD /tecnologias"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, status

from ..dependencies import DbSession
from ...services import tecnologia_service
from ...schemas.domain import TecnologiaCreate, TecnologiaRead, TecnologiaUpdate

router = APIRouter(prefix="/tecnologias", tags=["Tecnologias"])

# ── Constants ────────────────────────────────────────────────────────────────
_NOT_FOUND_MSG = "Tecnologia no encontrada"
_DEFAULT_SKIP = 0
_DEFAULT_LIMIT = 100


@router.post("/", response_model=TecnologiaRead, status_code=status.HTTP_201_CREATED)
async def crear_tecnologia(data: TecnologiaCreate, db: DbSession) -> TecnologiaRead:
    """Create a new technology entry."""
    return await tecnologia_service.create(db, obj_in=data.model_dump())


@router.get("/", response_model=list[TecnologiaRead])
async def listar_tecnologias(
    db: DbSession, skip: int = _DEFAULT_SKIP, limit: int = _DEFAULT_LIMIT
) -> list[TecnologiaRead]:
    """List technologies with optional pagination."""
    return await tecnologia_service.list(db, skip=skip, limit=limit)


@router.get("/{tecnologia_id}", response_model=TecnologiaRead)
async def obtener_tecnologia(tecnologia_id: uuid.UUID, db: DbSession) -> TecnologiaRead:
    """Retrieve a single technology by ID."""
    obj = await tecnologia_service.get(db, tecnologia_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.put("/{tecnologia_id}", response_model=TecnologiaRead)
async def actualizar_tecnologia(
    tecnologia_id: uuid.UUID, data: TecnologiaUpdate, db: DbSession
) -> TecnologiaRead:
    """Update an existing technology."""
    obj = await tecnologia_service.update(
        db, id=tecnologia_id, obj_in=data.model_dump(exclude_unset=True)
    )
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.delete("/{tecnologia_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_tecnologia(tecnologia_id: uuid.UUID, db: DbSession) -> None:
    """Delete a technology by ID."""
    ok = await tecnologia_service.delete(db, id=tecnologia_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
