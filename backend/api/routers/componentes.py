"""CRUD /componentes-tecnicos"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, status

from ..dependencies import DbSession
from ...services import componente_service, tecnologia_service
from ...schemas.domain import (
    ComponenteTecnicoCreate,
    ComponenteTecnicoRead,
    ComponenteTecnicoUpdate,
    TecnologiaRead,
)

router = APIRouter(prefix="/componentes-tecnicos", tags=["Componentes Tecnicos"])

# ── Constants ────────────────────────────────────────────────────────────────
_NOT_FOUND_MSG = "Componente no encontrado"


@router.post("/", response_model=ComponenteTecnicoRead, status_code=status.HTTP_201_CREATED)
async def crear_componente(
    data: ComponenteTecnicoCreate, db: DbSession
) -> ComponenteTecnicoRead:
    """Create a new technical component."""
    return await componente_service.create(db, obj_in=data.model_dump())


@router.get("/", response_model=list[ComponenteTecnicoRead])
async def listar_componentes(
    db: DbSession, feature_id: uuid.UUID | None = None
) -> list[ComponenteTecnicoRead]:
    """List technical components, optionally filtered by feature."""
    if feature_id:
        return await componente_service.listar_por_feature(db, feature_id=feature_id)
    return await componente_service.list(db)


@router.get("/{componente_id}", response_model=ComponenteTecnicoRead)
async def obtener_componente(
    componente_id: uuid.UUID, db: DbSession
) -> ComponenteTecnicoRead:
    """Retrieve a single technical component by ID."""
    obj = await componente_service.get(db, componente_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.put("/{componente_id}", response_model=ComponenteTecnicoRead)
async def actualizar_componente(
    componente_id: uuid.UUID, data: ComponenteTecnicoUpdate, db: DbSession
) -> ComponenteTecnicoRead:
    """Update an existing technical component."""
    obj = await componente_service.update(
        db, id=componente_id, obj_in=data.model_dump(exclude_unset=True)
    )
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.delete("/{componente_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_componente(componente_id: uuid.UUID, db: DbSession) -> None:
    """Delete a technical component by ID."""
    ok = await componente_service.delete(db, id=componente_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)


@router.get("/{componente_id}/tecnologias", response_model=list[TecnologiaRead])
async def listar_tecnologias_de_componente(
    componente_id: uuid.UUID, db: DbSession
) -> list[TecnologiaRead]:
    """List technologies associated with a technical component."""
    return await tecnologia_service.listar_por_componente(
        db, componente_tecnico_id=componente_id
    )
