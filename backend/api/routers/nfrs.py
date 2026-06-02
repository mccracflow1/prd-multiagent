"""CRUD /nfrs"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, status

from ..dependencies import DbSession
from ...services import nfr_service
from ...schemas.domain import NFRCreate, NFRRead, NFRUpdate

router = APIRouter(prefix="/nfrs", tags=["NFRs"])

# ── Constants ────────────────────────────────────────────────────────────────
_NOT_FOUND_MSG = "NFR no encontrado"


@router.post("/", response_model=NFRRead, status_code=status.HTTP_201_CREATED)
async def crear_nfr(data: NFRCreate, db: DbSession) -> NFRRead:
    """Create a new non-functional requirement."""
    return await nfr_service.create(db, obj_in=data.model_dump())


@router.get("/", response_model=list[NFRRead])
async def listar_nfrs(
    db: DbSession, feature_id: uuid.UUID | None = None
) -> list[NFRRead]:
    """List NFRs, optionally filtered by feature."""
    if feature_id:
        return await nfr_service.listar_por_feature(db, feature_id=feature_id)
    return await nfr_service.list(db)


@router.get("/{nfr_id}", response_model=NFRRead)
async def obtener_nfr(nfr_id: uuid.UUID, db: DbSession) -> NFRRead:
    """Retrieve a single NFR by ID."""
    obj = await nfr_service.get(db, nfr_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.put("/{nfr_id}", response_model=NFRRead)
async def actualizar_nfr(nfr_id: uuid.UUID, data: NFRUpdate, db: DbSession) -> NFRRead:
    """Update an existing NFR."""
    obj = await nfr_service.update(
        db, id=nfr_id, obj_in=data.model_dump(exclude_unset=True)
    )
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.delete("/{nfr_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_nfr(nfr_id: uuid.UUID, db: DbSession) -> None:
    """Delete an NFR by ID."""
    ok = await nfr_service.delete(db, id=nfr_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
