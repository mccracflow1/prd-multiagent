import uuid

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import HistoriaUsuario, EstadoHU


class HistoriaUsuarioService(CRUDBase[HistoriaUsuario]):

    async def listar_por_plan(
        self, db: AsyncSession, *, plan_desarrollo_id: uuid.UUID
    ) -> list[HistoriaUsuario]:
        result = await db.execute(
            select(HistoriaUsuario)
            .where(HistoriaUsuario.plan_desarrollo_id == plan_desarrollo_id)
            .order_by(HistoriaUsuario.componente_desarrollo, HistoriaUsuario.creada_en)
        )
        return list(result.scalars().all())

    async def contar_no_aprobadas(
        self, db: AsyncSession, *, plan_desarrollo_id: uuid.UUID
    ) -> int:
        result = await db.execute(
            select(func.count(HistoriaUsuario.id)).where(
                HistoriaUsuario.plan_desarrollo_id == plan_desarrollo_id,
                HistoriaUsuario.estado.not_in([EstadoHU.APROBADA, EstadoHU.CON_PRD]),
            )
        )
        return result.scalar_one()

    async def marcar_con_prd(
        self,
        db: AsyncSession,
        *,
        hu_ids: list[uuid.UUID],
    ) -> int:
        """Marca múltiples HUs como CON_PRD. Retorna cantidad actualizada."""
        count = 0
        for hu_id in hu_ids:
            hu = await self.get(db, hu_id)
            if hu:
                hu.estado = EstadoHU.CON_PRD
                count += 1
        await db.flush()
        return count


historia_service = HistoriaUsuarioService(HistoriaUsuario)
