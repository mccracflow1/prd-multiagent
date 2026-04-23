import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import CriterioGherkin


class CriterioGherkinService(CRUDBase[CriterioGherkin]):

    async def listar_por_hu(
        self, db: AsyncSession, *, hu_id: uuid.UUID
    ) -> list[CriterioGherkin]:
        result = await db.execute(
            select(CriterioGherkin).where(CriterioGherkin.hu_id == hu_id)
        )
        return list(result.scalars().all())


criterio_service = CriterioGherkinService(CriterioGherkin)
