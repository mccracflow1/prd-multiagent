"""Servicio CRUD para PlanDesarrollo con soporte de upsert y aprobación."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import PlanDesarrollo, EstadoPlan

ESTADO_BORRADOR = EstadoPlan.BORRADOR


class PlanDesarrolloService(CRUDBase[PlanDesarrollo]):
    """Servicio CRUD para PlanDesarrollo con upsert por feature y aprobación."""

    async def get_por_feature(
        self, db: AsyncSession, *, feature_id: uuid.UUID
    ) -> PlanDesarrollo | None:
        """Obtiene el plan de desarrollo asociado a una feature."""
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

        La expresión PlanDesarrollo.__table__.c.version + 1 es necesaria porque
        el objeto ORM no tiene la columna version disponible directamente en el
        set_ del ON CONFLICT (se requiere referencia de columna de la tabla).
        """
        stmt = (
            pg_insert(PlanDesarrollo)
            .values(
                id=uuid.uuid4(),
                feature_id=feature_id,
                componentes_desarrollo=componentes_desarrollo,
                total_hus_estimadas=total_hus_estimadas,
                estado=ESTADO_BORRADOR,
                version=1,
            )
            .on_conflict_do_update(
                index_elements=["feature_id"],
                set_=dict(
                    componentes_desarrollo=componentes_desarrollo,
                    total_hus_estimadas=total_hus_estimadas,
                    estado=ESTADO_BORRADOR,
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
        """Aprueba el plan de desarrollo.

        Args:
            db: Sesión de base de datos.
            id: UUID del plan a aprobar.
            aprobado_por: UUID del aprobador (opcional, puede ser None).
        """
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