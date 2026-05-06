"""CRUD + operaciones HITL para /features/{fid}/hitl/"""
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status

from ..dependencies import DbSession, verify_service_token
from ...services import interrupt_service
from ...schemas.domain import (
    InterruptHITLCreate,
    InterruptHITLRead,
    InterruptHITLUpdate,
    InterruptResponder,
)
from ...models.domain import EstadoInterruptHITL

router = APIRouter(tags=["HITL"])


@router.post("/interrupts/", response_model=InterruptHITLRead, status_code=status.HTTP_201_CREATED)
async def crear_interrupt(data: InterruptHITLCreate, db: DbSession):
    return await interrupt_service.create(db, obj_in=data.model_dump())


@router.get("/features/{feature_id}/hitl/activo", response_model=InterruptHITLRead | None)
async def get_interrupt_activo(feature_id: uuid.UUID, db: DbSession):
    return await interrupt_service.get_activo(db, feature_id=feature_id)


@router.post("/features/{feature_id}/hitl/responder", response_model=InterruptHITLRead)
async def responder_interrupt(
    feature_id: uuid.UUID,
    data: InterruptResponder,
    background_tasks: BackgroundTasks,
    db: DbSession,
):
    interrupt = await interrupt_service.get(db, data.interrupt_id)
    if not interrupt or interrupt.feature_id != feature_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Interrupt no encontrado")
    if interrupt.estado != EstadoInterruptHITL.ESPERANDO_RESPUESTA:
        raise HTTPException(status.HTTP_409_CONFLICT, "El interrupt ya fue respondido o procesado")

    resultado = await interrupt_service.responder(
        db,
        interrupt_id=data.interrupt_id,
        respuesta={"texto": data.respuesta, "rol": data.rol, "respondido_en": datetime.now(timezone.utc).isoformat()},
    )
    # TODO: background_tasks.add_task(reanudar_grafo, thread_id=interrupt.thread_id, respuesta=data.respuesta)
    return resultado


@router.get("/interrupts/{interrupt_id}", response_model=InterruptHITLRead)
async def obtener_interrupt(interrupt_id: uuid.UUID, db: DbSession):
    obj = await interrupt_service.get(db, interrupt_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Interrupt no encontrado")
    return obj


@router.put("/interrupts/{interrupt_id}", response_model=InterruptHITLRead)
async def actualizar_interrupt(interrupt_id: uuid.UUID, data: InterruptHITLUpdate, db: DbSession):
    obj = await interrupt_service.update(db, id=interrupt_id, obj_in=data.model_dump(exclude_unset=True))
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Interrupt no encontrado")
    return obj


@router.delete("/interrupts/{interrupt_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_interrupt(interrupt_id: uuid.UUID, db: DbSession):
    ok = await interrupt_service.delete(db, id=interrupt_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Interrupt no encontrado")


@router.patch(
    "/interrupts/{interrupt_id}/procesar",
    status_code=status.HTTP_200_OK,
    summary="Marca un interrupt como PROCESADO — FR-024 deduplicación",
    description=(
        "Endpoint interno usado por los grafos LangGraph (Grafo 3, etc.) para marcar "
        "atómicamente un interrupt como PROCESADO antes de reanudar el grafo. "
        "Retorna 404 si no existe, 409 si ya fue procesado o respondido."
    ),
)
async def procesar_interrupt(
    interrupt_id: uuid.UUID,
    db: DbSession,
    _token: str = Depends(verify_service_token),
) -> dict:
    """Marca el interrupt como PROCESADO de forma condicional (solo si está ESPERANDO_RESPUESTA)."""
    obj = await interrupt_service.get(db, interrupt_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Interrupt no encontrado")
    if obj.estado != EstadoInterruptHITL.ESPERANDO_RESPUESTA:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"El interrupt ya fue procesado (estado actual: {obj.estado})",
        )
    result = await interrupt_service.marcar_procesado(db, interrupt_id=interrupt_id)
    return {"id": str(result.id), "estado": result.estado}
