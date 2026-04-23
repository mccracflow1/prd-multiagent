"""CRUD /tecnologias"""
import uuid

from fastapi import APIRouter, HTTPException, status

from ..dependencies import DbSession
from ...services import tecnologia_service
from ...schemas.domain import TecnologiaCreate, TecnologiaRead, TecnologiaUpdate

router = APIRouter(prefix="/tecnologias", tags=["Tecnologías"])


@router.post("/", response_model=TecnologiaRead, status_code=status.HTTP_201_CREATED)
async def crear_tecnologia(data: TecnologiaCreate, db: DbSession):
    return await tecnologia_service.create(db, obj_in=data.model_dump())


@router.get("/{tecnologia_id}", response_model=TecnologiaRead)
async def obtener_tecnologia(tecnologia_id: uuid.UUID, db: DbSession):
    obj = await tecnologia_service.get(db, tecnologia_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tecnología no encontrada")
    return obj


@router.put("/{tecnologia_id}", response_model=TecnologiaRead)
async def actualizar_tecnologia(tecnologia_id: uuid.UUID, data: TecnologiaUpdate, db: DbSession):
    obj = await tecnologia_service.update(db, id=tecnologia_id, obj_in=data.model_dump(exclude_unset=True))
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tecnología no encontrada")
    return obj


@router.delete("/{tecnologia_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_tecnologia(tecnologia_id: uuid.UUID, db: DbSession):
    ok = await tecnologia_service.delete(db, id=tecnologia_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tecnología no encontrada")
