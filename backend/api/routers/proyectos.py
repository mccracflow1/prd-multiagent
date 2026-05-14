"""CRUD /proyectos"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, status

from ..dependencies import DbSession
from ...services import proyecto_service
from ...schemas.domain import ProyectoCreate, ProyectoRead, ProyectoUpdate

router = APIRouter(prefix="/proyectos", tags=["Proyectos"])

# ── Constants ────────────────────────────────────────────────────────────────
_NOT_FOUND_MSG = "Proyecto no encontrado"
_DEFAULT_SKIP = 0
_DEFAULT_LIMIT = 100


@router.post("/", response_model=ProyectoRead, status_code=status.HTTP_201_CREATED)
async def crear_proyecto(data: ProyectoCreate, db: DbSession) -> ProyectoRead:
    """Create a new project."""
    return await proyecto_service.create(db, obj_in=data.model_dump())


@router.get("/", response_model=list[ProyectoRead])
async def listar_proyectos(
    db: DbSession,
    propietario_id: uuid.UUID | None = None,
    skip: int = _DEFAULT_SKIP,
    limit: int = _DEFAULT_LIMIT,
) -> list[ProyectoRead]:
    """List projects, optionally filtered by owner."""
    return await proyecto_service.list(
        db, skip=skip, limit=limit, propietario_id=propietario_id
    )


@router.get("/{proyecto_id}", response_model=ProyectoRead)
async def obtener_proyecto(proyecto_id: uuid.UUID, db: DbSession) -> ProyectoRead:
    """Retrieve a single project by ID."""
    obj = await proyecto_service.get(db, proyecto_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.put("/{proyecto_id}", response_model=ProyectoRead)
async def actualizar_proyecto(
    proyecto_id: uuid.UUID, data: ProyectoUpdate, db: DbSession
) -> ProyectoRead:
    """Update an existing project."""
    obj = await proyecto_service.update(
        db, id=proyecto_id, obj_in=data.model_dump(exclude_unset=True)
    )
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.delete("/{proyecto_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_proyecto(proyecto_id: uuid.UUID, db: DbSession) -> None:
    """Delete a project by ID."""
    ok = await proyecto_service.delete(db, id=proyecto_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
