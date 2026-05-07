"""CRUD /usuarios"""
import uuid

from fastapi import APIRouter, HTTPException, Query, status

from ..dependencies import DbSession
from ...services import usuario_service
from ...schemas.domain import UsuarioCreate, UsuarioRead, UsuarioUpdate

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])


@router.post("/", response_model=UsuarioRead, status_code=status.HTTP_201_CREATED)
async def crear_usuario(data: UsuarioCreate, db: DbSession):
    obj_in = data.model_dump(exclude={"password"})
    if data.password:
        # En producción usar passlib/bcrypt
        obj_in["hashed_password"] = data.password
    return await usuario_service.create(db, obj_in=obj_in)


@router.get("/", response_model=list[UsuarioRead])
async def listar_usuarios(
    db: DbSession,
    skip: int = 0,
    limit: int = 100,
    email: str | None = Query(None, description="Filtrar por email exacto"),
):
    return await usuario_service.list(db, skip=skip, limit=limit, email=email)


@router.get("/{usuario_id}", response_model=UsuarioRead)
async def obtener_usuario(usuario_id: uuid.UUID, db: DbSession):
    obj = await usuario_service.get(db, usuario_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario no encontrado")
    return obj


@router.put("/{usuario_id}", response_model=UsuarioRead)
async def actualizar_usuario(usuario_id: uuid.UUID, data: UsuarioUpdate, db: DbSession):
    obj = await usuario_service.update(db, id=usuario_id, obj_in=data.model_dump(exclude_unset=True))
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario no encontrado")
    return obj


@router.delete("/{usuario_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_usuario(usuario_id: uuid.UUID, db: DbSession):
    ok = await usuario_service.delete(db, id=usuario_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario no encontrado")
