import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import NFR


class NFRService(CRUDBase[NFR]):

    async def listar_por_feature(
        self, db: AsyncSession, *, feature_id: uuid.UUID
    ) -> list[NFR]:
        result = await db.execute(
            select(NFR)
            .where(NFR.feature_id == feature_id)
            .order_by(NFR.tipo, NFR.creado_en)
        )
        return list(result.scalars().all())


nfr_service = NFRService(NFR)
