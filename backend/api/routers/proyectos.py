"""CRUD /proyectos"""
import uuid

from fastapi import APIRouter, HTTPException, status

from ..dependencies import DbSession
from ...services import proyecto_service
from ...schemas.domain import ProyectoCreate, ProyectoRead, ProyectoUpdate

router = APIRouter(prefix="/proyectos", tags=["Proyectos"])


@router.post("/", response_model=ProyectoRead, status_code=status.HTTP_201_CREATED)
async def crear_proyecto(data: ProyectoCreate, db: DbSession):
    return await proyecto_service.create(db, obj_in=data.model_dump())


@router.get("/", response_model=list[ProyectoRead])
async def listar_proyectos(
    db: DbSession,
    propietario_id: uuid.UUID | None = None,
    skip: int = 0,
    limit: int = 100,
):
    return await proyecto_service.list(db, skip=skip, limit=limit, propietario_id=propietario_id)


@router.get("/{proyecto_id}", response_model=ProyectoRead)
async def obtener_proyecto(proyecto_id: uuid.UUID, db: DbSession):
    obj = await proyecto_service.get(db, proyecto_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Proyecto no encontrado")
    return obj


@router.put("/{proyecto_id}", response_model=ProyectoRead)
async def actualizar_proyecto(proyecto_id: uuid.UUID, data: ProyectoUpdate, db: DbSession):
    obj = await proyecto_service.update(db, id=proyecto_id, obj_in=data.model_dump(exclude_unset=True))
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Proyecto no encontrado")
    return obj


@router.delete("/{proyecto_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_proyecto(proyecto_id: uuid.UUID, db: DbSession):
    ok = await proyecto_service.delete(db, id=proyecto_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Proyecto no encontrado")
