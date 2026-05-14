"""CRUD /sesiones-elicitacion"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, status

from ..dependencies import DbSession
from ...services import sesion_service
from ...schemas.domain import SesionElicitacionCreate, SesionElicitacionRead, SesionElicitacionUpdate

router = APIRouter(prefix="/sesiones-elicitacion", tags=["Sesiones Elicitacion"])

# ── Constants ────────────────────────────────────────────────────────────────
_NOT_FOUND_MSG = "Sesion no encontrada"


@router.post("/", response_model=SesionElicitacionRead, status_code=status.HTTP_201_CREATED)
async def crear_sesion(
    data: SesionElicitacionCreate, db: DbSession
) -> SesionElicitacionRead:
    """Create a new elicitation session."""
    return await sesion_service.create(db, obj_in=data.model_dump())


@router.get("/", response_model=list[SesionElicitacionRead])
async def listar_sesiones(
    db: DbSession, feature_id: uuid.UUID | None = None
) -> list[SesionElicitacionRead]:
    """List elicitation sessions, optionally filtered by feature."""
    if feature_id:
        return await sesion_service.listar_por_feature(db, feature_id=feature_id)
    return await sesion_service.list(db)


@router.get("/{sesion_id}", response_model=SesionElicitacionRead)
async def obtener_sesion(sesion_id: uuid.UUID, db: DbSession) -> SesionElicitacionRead:
    """Retrieve a single elicitation session by ID."""
    obj = await sesion_service.get(db, sesion_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.put("/{sesion_id}", response_model=SesionElicitacionRead)
async def actualizar_sesion(
    sesion_id: uuid.UUID, data: SesionElicitacionUpdate, db: DbSession
) -> SesionElicitacionRead:
    """Update an existing elicitation session."""
    obj = await sesion_service.update(
        db, id=sesion_id, obj_in=data.model_dump(exclude_unset=True)
    )
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.post("/{sesion_id}/cerrar", response_model=SesionElicitacionRead)
async def cerrar_sesion(sesion_id: uuid.UUID, db: DbSession) -> SesionElicitacionRead:
    """Close an elicitation session."""
    obj = await sesion_service.cerrar(db, id=sesion_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.delete("/{sesion_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_sesion(sesion_id: uuid.UUID, db: DbSession) -> None:
    """Delete an elicitation session by ID."""
    ok = await sesion_service.delete(db, id=sesion_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
