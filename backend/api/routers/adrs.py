"""CRUD /adrs + consultas de biblioteca de decisiones."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, status

from ..dependencies import DbSession
from ...services import adr_service
from ...schemas.domain import ADRCreate, ADRRead, ADRUpdate
from ...models.domain import CapaADR

router = APIRouter(prefix="/adrs", tags=["ADRs"])

# ── Constants ────────────────────────────────────────────────────────────────
_NOT_FOUND_MSG = "ADR no encontrado"
_DEFAULT_SKIP = 0
_DEFAULT_LIMIT = 100


@router.post("/", response_model=ADRRead, status_code=status.HTTP_201_CREATED)
async def crear_adr(data: ADRCreate, db: DbSession) -> ADRRead:
    """Create a new ADR record."""
    obj_in = data.model_dump()
    if obj_in.get("alternativas"):
        obj_in["alternativas"] = [
            a.model_dump() if hasattr(a, "model_dump") else a
            for a in data.alternativas
        ]
    return await adr_service.create(db, obj_in=obj_in)


@router.get("/", response_model=list[ADRRead])
async def listar_adrs(
    db: DbSession,
    feature_id: uuid.UUID | None = None,
    proyecto_id: uuid.UUID | None = None,
    skip: int = _DEFAULT_SKIP,
    limit: int = _DEFAULT_LIMIT,
) -> list[ADRRead]:
    """List ADRs, optionally filtered by feature or project."""
    if feature_id:
        return await adr_service.listar_por_feature(db, feature_id=feature_id)
    if proyecto_id:
        return await adr_service.listar_por_proyecto(db, proyecto_id=proyecto_id)
    return await adr_service.list(db, skip=skip, limit=limit)


@router.get("/consulta-grafo", response_model=list[ADRRead])
async def consulta_inicial_grafo(
    db: DbSession,
    proyecto_id: uuid.UUID,
    feature_id: uuid.UUID | None = None,
) -> list[ADRRead]:
    """Consulta que hacen todos los grafos al arrancar (GLOBAL + PROYECTO + FEATURE, APROBADO|VIGENTE)."""
    return await adr_service.consulta_inicial_grafo(
        db, proyecto_id=proyecto_id, feature_id=feature_id
    )


@router.get("/consulta-capa", response_model=list[ADRRead])
async def consulta_por_capa(
    db: DbSession,
    proyecto_id: uuid.UUID,
    capas: str,  # CSV de CapaADR
    feature_id: uuid.UUID | None = None,
) -> list[ADRRead]:
    """Consulta filtrada por capas para workers especificos."""
    capa_list = [CapaADR(c.strip()) for c in capas.split(",")]
    return await adr_service.consulta_por_capa(
        db, proyecto_id=proyecto_id, feature_id=feature_id, capas=capa_list
    )


@router.get("/{adr_id}", response_model=ADRRead)
async def obtener_adr(adr_id: uuid.UUID, db: DbSession) -> ADRRead:
    """Retrieve a single ADR by ID."""
    obj = await adr_service.get(db, adr_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.put("/{adr_id}", response_model=ADRRead)
async def actualizar_adr(adr_id: uuid.UUID, data: ADRUpdate, db: DbSession) -> ADRRead:
    """Update an existing ADR."""
    obj_in = data.model_dump(exclude_unset=True)
    obj = await adr_service.update(db, id=adr_id, obj_in=obj_in)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.delete("/{adr_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_adr(adr_id: uuid.UUID, db: DbSession) -> None:
    """Delete an ADR by ID."""
    ok = await adr_service.delete(db, id=adr_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
