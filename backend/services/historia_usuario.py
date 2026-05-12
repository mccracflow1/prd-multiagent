import uuid

from sqlalchemy import delete as sql_delete
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .base import CRUDBase
from ..models.domain import HistoriaUsuario, EstadoHU, CriterioGherkin


class HistoriaUsuarioService(CRUDBase[HistoriaUsuario]):

    async def get(self, db: AsyncSession, id: uuid.UUID) -> HistoriaUsuario | None:  # type: ignore[override]
        """Obtiene una HU por ID con criterios Gherkin precargados."""
        result = await db.execute(
            select(HistoriaUsuario)
            .where(HistoriaUsuario.id == id)
            .options(selectinload(HistoriaUsuario.criterios))
        )
        return result.scalar_one_or_none()

    async def listar_por_plan(
        self, db: AsyncSession, *, plan_desarrollo_id: uuid.UUID
    ) -> list[HistoriaUsuario]:
        """Lista HUs de un plan ordenadas por orden lógico global.

        Orden: orden ASC dentro de cada componente (nulls al final), luego creada_en.
        El orden global entre componentes se resuelve en el frontend usando el
        índice del componente en el plan.
        """
        result = await db.execute(
            select(HistoriaUsuario)
            .where(HistoriaUsuario.plan_desarrollo_id == plan_desarrollo_id)
            .options(selectinload(HistoriaUsuario.criterios))
            .order_by(
                HistoriaUsuario.componente_desarrollo,
                HistoriaUsuario.orden.asc().nulls_last(),
                HistoriaUsuario.creada_en,
            )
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


    async def delete_por_plan(
        self, db: AsyncSession, *, plan_desarrollo_id: uuid.UUID
    ) -> int:
        """Elimina todas las HUs (y sus criterios vía ON DELETE CASCADE) de un plan.

        Retorna la cantidad de HUs eliminadas.
        """
        result = await db.execute(
            sql_delete(HistoriaUsuario)
            .where(HistoriaUsuario.plan_desarrollo_id == plan_desarrollo_id)
            .returning(HistoriaUsuario.id)
        )
        # .returning() produce ChunkedIteratorResult — no tiene .rowcount.
        # Consumir las filas retornadas y contar.
        return len(result.all())


historia_service = HistoriaUsuarioService(HistoriaUsuario)
