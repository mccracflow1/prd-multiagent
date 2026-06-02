"""CRUD /prds + aprobacion LT + feedback."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status

from ..dependencies import DbSession
from ...services import prd_service, historia_service
from ...schemas.domain import PRDCreate, PRDRead, PRDUpdate, PRDFeedback
from ...models.domain import EstadoPRD, EstadoHU

router = APIRouter(prefix="/prds", tags=["PRDs"])

# ── Constants ────────────────────────────────────────────────────────────────
_NOT_FOUND_MSG = "PRD no encontrado"
_ALREADY_APPROVED_MSG = "El PRD ya esta aprobado"


@router.post("/", response_model=PRDRead, status_code=status.HTTP_201_CREATED)
async def crear_prd(data: PRDCreate, db: DbSession) -> PRDRead:
    """Create a new PRD and optionally associate user stories."""
    hu_ids = data.hu_ids
    obj_in = data.model_dump(exclude={"hu_ids"})
    prd = await prd_service.create(db, obj_in=obj_in)
    if hu_ids:
        await prd_service.asociar_historias(db, prd_id=prd.id, hu_ids=hu_ids)
    return prd


@router.get("/", response_model=list[PRDRead])
async def listar_prds(
    db: DbSession, feature_id: uuid.UUID | None = None
) -> list[PRDRead]:
    """List PRDs, optionally filtered by feature."""
    if feature_id:
        return await prd_service.listar_por_feature(db, feature_id=feature_id)
    return await prd_service.list(db)


@router.get("/{prd_id}", response_model=PRDRead)
async def obtener_prd(prd_id: uuid.UUID, db: DbSession) -> PRDRead:
    """Retrieve a single PRD by ID."""
    obj = await prd_service.get(db, prd_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.put("/{prd_id}", response_model=PRDRead)
async def actualizar_prd(prd_id: uuid.UUID, data: PRDUpdate, db: DbSession) -> PRDRead:
    """Update an existing PRD."""
    obj = await prd_service.update(
        db, id=prd_id, obj_in=data.model_dump(exclude_unset=True)
    )
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    return obj


@router.patch("/{prd_id}/estado", response_model=PRDRead)
async def aprobar_prd(
    prd_id: uuid.UUID,
    aprobado_por: uuid.UUID,
    db: DbSession,
) -> PRDRead:
    """LT aprueba el PRD → HUs asociadas pasan a CON_PRD."""
    prd = await prd_service.get(db, prd_id)
    if not prd:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
    if prd.estado == EstadoPRD.APROBADO:
        raise HTTPException(status.HTTP_409_CONFLICT, _ALREADY_APPROVED_MSG)

    prd = await prd_service.aprobar(db, id=prd_id, aprobado_por=aprobado_por)

    # Marcar HUs como CON_PRD
    hu_ids = [h.id for h in prd.historias]
    if hu_ids:
        await historia_service.marcar_con_prd(db, hu_ids=hu_ids)

    # HITL del PRD se gestiona directamente entre el portal y el Grafo 4.
    # El backend central no intermedia las reanudaciones del grafo.
    return prd


@router.post("/{prd_id}/feedback", response_model=PRDRead)
async def feedback_prd(
    prd_id: uuid.UUID,
    data: PRDFeedback,
    db: DbSession,
) -> PRDRead:
    """LT envia feedback al PRD (REVISION_PUNTUAL | RECONSTRUIR)."""
    prd = await prd_service.get(db, prd_id)
    if not prd:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)

    prd = await prd_service.registrar_feedback(
        db, id=prd_id, tipo=data.tipo, comentarios=data.comentarios
    )
    # HITL del PRD se gestiona directamente entre el portal y el Grafo 4.
    # El backend central no intermedia las reanudaciones del grafo.
    return prd


@router.delete("/{prd_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_prd(prd_id: uuid.UUID, db: DbSession) -> None:
    """Delete a PRD by ID."""
    ok = await prd_service.delete(db, id=prd_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND_MSG)
