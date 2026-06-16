"""CRUD /usuarios"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Query, status

from ..dependencies import DbSession
from ...services import usuario_service
from ...schemas.domain import UsuarioCreate, UsuarioRead, UsuarioUpdate

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])

# ── Constants ────────────────────────────────────────────────────────────────
_NOT_FOUND_MSG = "Usuario no encontrado"
_DEFAULT_SKIP = 0
_DEFAULT_LIMIT = 100
_PASSWORD_FIELD = "password"
_HASHED_PASSWORD_FIELD = "hashed_password"


@router.post("/", response_model=UsuarioRead, status_code=status.HTTP_201_CREATED)
async def crear_usuario(data: UsuarioCreate, db: DbSession) -> UsuarioRead:
    """Create a new user.

    Note: In production use passlib/bcrypt for password hashing.
    """
    obj_in = data.model_dump(exclude={_PASSWORD_FIELD})
    if data.password:
        # TODO: replace with passlib/bcrypt in production
        obj_in[_HASHED_PASSWORD_FIELD] = data.password
    return await usuario_service.create(db, obj_in=obj_in)


@router.get("/", response_model=list[UsuarioRead])
async def listar_usuarios(
    db: DbSession,
    skip: int = _DEFAULT_SKIP,
    limit: int = _DEFAULT_LIMIT,
    email: str | None = Query(None, description="Filtrar por email exacto"),
) -> list[UsuarioRead]:
    """List users with optional pagination and email filter."""
    return await usuario_service.list(db, skip=skip, limit=limit, email=email)


@router.get("/{usuario_id}", response_model=UsuarioRead)
async def obtener_usuario(usuario_id: uuid.UUID, db: DbSession) -> UsuarioRead:
    """Retrieve a single user by ID."""
    obj = await usuario_service.get(db, usuario_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.put("/{usuario_id}", response_model=UsuarioRead)
async def actualizar_usuario(
    usuario_id: uuid.UUID, data: UsuarioUpdate, db: DbSession
) -> UsuarioRead:
    """Update an existing user."""
    obj = await usuario_service.update(
        db, id=usuario_id, obj_in=data.model_dump(exclude_unset=True)
    )
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.delete("/{usuario_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_usuario(usuario_id: uuid.UUID, db: DbSession) -> None:
    """Delete a user by ID."""
    ok = await usuario_service.delete(db, id=usuario_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
