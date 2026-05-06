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

    async def upsert(
        self,
        db: AsyncSession,
        *,
        feature_id: uuid.UUID,
        componentes_desarrollo: dict,
        total_hus_estimadas: int,
    ) -> PlanDesarrollo:
        """INSERT … ON CONFLICT (feature_id) DO UPDATE.

        - Primera llamada: crea el plan con version=1, estado=BORRADOR.
        - Re-plan (rechazo del PO): actualiza campos, limpia datos de aprobación,
          incrementa version para trazabilidad.
        """
        from sqlalchemy.dialects.postgresql import insert as pg_insert

        stmt = (
            pg_insert(PlanDesarrollo)
            .values(
                id=uuid.uuid4(),
                feature_id=feature_id,
                componentes_desarrollo=componentes_desarrollo,
                total_hus_estimadas=total_hus_estimadas,
                estado=EstadoPlan.BORRADOR,
                version=1,
            )
            .on_conflict_do_update(
                index_elements=["feature_id"],
                set_=dict(
                    componentes_desarrollo=componentes_desarrollo,
                    total_hus_estimadas=total_hus_estimadas,
                    estado=EstadoPlan.BORRADOR,
                    aprobado_por=None,
                    aprobado_en=None,
                    version=PlanDesarrollo.__table__.c.version + 1,
                ),
            )
            .returning(PlanDesarrollo.id)
        )
        result = await db.execute(stmt)
        plan_id = result.scalar_one()
        plan = await self.get(db, plan_id)
        await db.refresh(plan)
        return plan

    async def aprobar(
        self,
        db: AsyncSession,
        *,
        id: uuid.UUID,
        aprobado_por: uuid.UUID | None = None,
    ) -> PlanDesarrollo | None:
        from datetime import datetime, timezone
        plan = await self.get(db, id)
        if plan is None:
            return None
        plan.estado = EstadoPlan.APROBADO
        if aprobado_por is not None:
            plan.aprobado_por = aprobado_por
        plan.aprobado_en = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(plan)
        return plan


plan_service = PlanDesarrolloService(PlanDesarrollo)
