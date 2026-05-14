"""CRUD /artefactos-memoria-agente - Canal agente (escritura via MCP, lectura via API)."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, status

from ..dependencies import DbSession
from ...services import artefacto_service
from ...schemas.domain import ArtefactoMemoriaCreate, ArtefactoMemoriaRead, ArtefactoMemoriaUpdate
from ...models.domain import TipoArtefacto

router = APIRouter(prefix="/artefactos-memoria", tags=["Artefactos Memoria Agente"])

# ── Constants ────────────────────────────────────────────────────────────────
_NOT_FOUND_MSG = "Artefacto no encontrado"


@router.post("/", response_model=ArtefactoMemoriaRead, status_code=status.HTTP_201_CREATED)
async def crear_artefacto(data: ArtefactoMemoriaCreate, db: DbSession) -> ArtefactoMemoriaRead:
    """Create a new agent memory artefact."""
    return await artefacto_service.create(db, obj_in=data.model_dump())


@router.post("/upsert", response_model=ArtefactoMemoriaRead)
async def upsert_artefacto(data: ArtefactoMemoriaCreate, db: DbSession) -> ArtefactoMemoriaRead:
    """Crea o actualiza (incrementando version) el artefacto."""
    return await artefacto_service.upsert(
        db,
        feature_id=data.feature_id,
        grafo_id=data.grafo_id,
        tipo_artefacto=data.tipo_artefacto,
        contenido=data.contenido,
    )


@router.get("/", response_model=list[ArtefactoMemoriaRead])
async def listar_artefactos(
    db: DbSession, feature_id: uuid.UUID | None = None
) -> list[ArtefactoMemoriaRead]:
    """List artefacts, optionally filtered by feature."""
    if feature_id:
        return await artefacto_service.listar_por_feature(db, feature_id=feature_id)
    return await artefacto_service.list(db)


@router.get("/ultimo", response_model=ArtefactoMemoriaRead | None)
async def get_ultimo_por_tipo(
    db: DbSession, feature_id: uuid.UUID, tipo: TipoArtefacto
) -> ArtefactoMemoriaRead | None:
    """Return the latest artefact of a given type for a feature."""
    return await artefacto_service.get_ultimo_por_tipo(db, feature_id=feature_id, tipo=tipo)


@router.get("/{artefacto_id}", response_model=ArtefactoMemoriaRead)
async def obtener_artefacto(artefacto_id: uuid.UUID, db: DbSession) -> ArtefactoMemoriaRead:
    """Retrieve a single artefact by ID."""
    obj = await artefacto_service.get(db, artefacto_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.put("/{artefacto_id}", response_model=ArtefactoMemoriaRead)
async def actualizar_artefacto(
    artefacto_id: uuid.UUID, data: ArtefactoMemoriaUpdate, db: DbSession
) -> ArtefactoMemoriaRead:
    """Update an existing artefact."""
    obj = await artefacto_service.update(
        db, id=artefacto_id, obj_in=data.model_dump(exclude_unset=True)
    )
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.delete("/{artefacto_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_artefacto(artefacto_id: uuid.UUID, db: DbSession) -> None:
    """Delete an artefact by ID."""
    ok = await artefacto_service.delete(db, id=artefacto_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
