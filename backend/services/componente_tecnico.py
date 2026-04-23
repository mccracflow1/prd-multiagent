import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import ComponenteTecnico


class ComponenteTecnicoService(CRUDBase[ComponenteTecnico]):

    async def listar_por_feature(
        self, db: AsyncSession, *, feature_id: uuid.UUID
    ) -> list[ComponenteTecnico]:
        result = await db.execute(
            select(ComponenteTecnico).where(ComponenteTecnico.feature_id == feature_id)
        )
        return list(result.scalars().all())


componente_service = ComponenteTecnicoService(ComponenteTecnico)
