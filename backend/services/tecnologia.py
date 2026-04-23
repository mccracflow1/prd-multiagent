import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import Tecnologia


class TecnologiaService(CRUDBase[Tecnologia]):

    async def listar_por_componente(
        self, db: AsyncSession, *, componente_tecnico_id: uuid.UUID
    ) -> list[Tecnologia]:
        result = await db.execute(
            select(Tecnologia).where(Tecnologia.componente_tecnico_id == componente_tecnico_id)
        )
        return list(result.scalars().all())


tecnologia_service = TecnologiaService(Tecnologia)
