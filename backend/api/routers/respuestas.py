"""CRUD /respuestas-humano + /tandas/{id}/respuesta"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, status

from ..dependencies import DbSession
from ...services import respuesta_service, tanda_service
from ...schemas.domain import RespuestaHumanoCreate, RespuestaHumanoRead

router = APIRouter(tags=["Respuestas Humano"])

# ── Constants ────────────────────────────────────────────────────────────────
_NOT_FOUND_RESPUESTA = "Respuesta no encontrada"
_NOT_FOUND_TANDA = "Tanda no encontrada"


@router.post(
    "/respuestas-humano/",
    response_model=RespuestaHumanoRead,
    status_code=status.HTTP_201_CREATED,
)
async def crear_respuesta(
    data: RespuestaHumanoCreate, db: DbSession
) -> RespuestaHumanoRead:
    """Create a new human response and mark the associated tanda as answered."""
    obj = await respuesta_service.create(db, obj_in=data.model_dump())
    # Marcar la tanda como respondida
    await tanda_service.marcar_respondida(db, id=data.tanda_id)
    return obj


@router.get(
    "/respuestas-humano/{respuesta_id}", response_model=RespuestaHumanoRead
)
async def obtener_respuesta(
    respuesta_id: uuid.UUID, db: DbSession
) -> RespuestaHumanoRead:
    """Retrieve a single human response by ID."""
    obj = await respuesta_service.get(db, respuesta_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_RESPUESTA)
    return obj


@router.get(
    "/tandas-preguntas/{tanda_id}/respuesta",
    response_model=RespuestaHumanoRead | None,
)
async def get_respuesta_de_tanda(
    tanda_id: uuid.UUID, db: DbSession
) -> RespuestaHumanoRead | None:
    """Retrieve the human response associated with a tanda."""
    tanda = await tanda_service.get(db, tanda_id)
    if not tanda:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_TANDA)
    return tanda.respuesta
