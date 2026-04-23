"""CRUD /planes-desarrollo"""
import uuid

from fastapi import APIRouter, HTTPException, status

from ..dependencies import DbSession
from ...services import plan_service
from ...schemas.domain import PlanDesarrolloCreate, PlanDesarrolloRead, PlanDesarrolloUpdate

router = APIRouter(prefix="/planes-desarrollo", tags=["Planes Desarrollo"])


@router.post("/", response_model=PlanDesarrolloRead, status_code=status.HTTP_201_CREATED)
async def crear_plan(data: PlanDesarrolloCreate, db: DbSession):
    return await plan_service.create(db, obj_in=data.model_dump())


@router.get("/", response_model=list[PlanDesarrolloRead])
async def listar_planes(db: DbSession, feature_id: uuid.UUID | None = None):
    if feature_id:
        plan = await plan_service.get_por_feature(db, feature_id=feature_id)
        return [plan] if plan else []
    return await plan_service.list(db)


@router.get("/{plan_id}", response_model=PlanDesarrolloRead)
async def obtener_plan(plan_id: uuid.UUID, db: DbSession):
    obj = await plan_service.get(db, plan_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Plan no encontrado")
    return obj


@router.put("/{plan_id}", response_model=PlanDesarrolloRead)
async def actualizar_plan(plan_id: uuid.UUID, data: PlanDesarrolloUpdate, db: DbSession):
    obj = await plan_service.update(db, id=plan_id, obj_in=data.model_dump(exclude_unset=True))
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Plan no encontrado")
    return obj


@router.post("/{plan_id}/aprobar", response_model=PlanDesarrolloRead)
async def aprobar_plan(plan_id: uuid.UUID, aprobado_por: uuid.UUID, db: DbSession):
    obj = await plan_service.aprobar(db, id=plan_id, aprobado_por=aprobado_por)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Plan no encontrado")
    return obj


@router.delete("/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_plan(plan_id: uuid.UUID, db: DbSession):
    ok = await plan_service.delete(db, id=plan_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Plan no encontrado")
