import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import PlanDesarrollo, EstadoPlan


class PlanDesarrolloService(CRUDBase[PlanDesarrollo]):

    async def get_por_feature(
        self, db: AsyncSession, *, feature_id: uuid.UUID
    ) -> PlanDesarrollo | None:
        result = await db.execute(
            select(PlanDesarrollo).where(PlanDesarrollo.feature_id == feature_id)
        )
        return result.scalar_one_or_none()

    async def aprobar(
        self,
        db: AsyncSession,
        *,
        id: uuid.UUID,
        aprobado_por: uuid.UUID,
    ) -> PlanDesarrollo | None:
        from datetime import datetime, timezone
        plan = await self.get(db, id)
        if plan is None:
            return None
        plan.estado = EstadoPlan.APROBADO
        plan.aprobado_por = aprobado_por
        plan.aprobado_en = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(plan)
        return plan


plan_service = PlanDesarrolloService(PlanDesarrollo)
