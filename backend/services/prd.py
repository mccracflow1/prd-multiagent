import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import PRD, EstadoPRD, EstadoFeedback, HistoriaUsuario


class PRDService(CRUDBase[PRD]):

    async def listar_por_feature(
        self, db: AsyncSession, *, feature_id: uuid.UUID
    ) -> list[PRD]:
        result = await db.execute(
            select(PRD)
            .where(PRD.feature_id == feature_id)
            .order_by(PRD.creado_en)
        )
        return list(result.scalars().all())

    async def aprobar(
        self,
        db: AsyncSession,
        *,
        id: uuid.UUID,
        aprobado_por: uuid.UUID,
    ) -> PRD | None:
        prd = await self.get(db, id)
        if prd is None:
            return None
        prd.estado = EstadoPRD.APROBADO
        prd.aprobado_por = aprobado_por
        prd.aprobado_en = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(prd)
        return prd

    async def registrar_feedback(
        self,
        db: AsyncSession,
        *,
        id: uuid.UUID,
        tipo: EstadoFeedback,
        comentarios: str,
    ) -> PRD | None:
        prd = await self.get(db, id)
        if prd is None:
            return None
        prd.feedback_revision = {"tipo": tipo, "comentarios": comentarios}
        prd.estado_feedback = tipo
        await db.flush()
        await db.refresh(prd)
        return prd

    async def asociar_historias(
        self,
        db: AsyncSession,
        *,
        prd_id: uuid.UUID,
        hu_ids: list[uuid.UUID],
    ) -> PRD | None:
        """Asocia HUs al PRD en la tabla prd_historia."""
        prd = await self.get(db, prd_id)
        if prd is None:
            return None
        # Carga las HUs y las asocia
        for hu_id in hu_ids:
            result = await db.execute(
                select(HistoriaUsuario).where(HistoriaUsuario.id == hu_id)
            )
            hu = result.scalar_one_or_none()
            if hu and hu not in prd.historias:
                prd.historias.append(hu)
        await db.flush()
        await db.refresh(prd)
        return prd


prd_service = PRDService(PRD)
