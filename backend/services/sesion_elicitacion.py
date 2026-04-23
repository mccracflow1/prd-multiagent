import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import SesionElicitacion, EstadoSesion


class SesionElicitacionService(CRUDBase[SesionElicitacion]):

    async def get_activa(
        self, db: AsyncSession, *, feature_id: uuid.UUID
    ) -> SesionElicitacion | None:
        result = await db.execute(
            select(SesionElicitacion).where(
                SesionElicitacion.feature_id == feature_id,
                SesionElicitacion.estado == EstadoSesion.ACTIVA,
            )
        )
        return result.scalar_one_or_none()

    async def cerrar(
        self, db: AsyncSession, *, id: uuid.UUID
    ) -> SesionElicitacion | None:
        sesion = await self.get(db, id)
        if sesion is None:
            return None
        sesion.estado = EstadoSesion.CERRADA
        sesion.cerrada_en = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(sesion)
        return sesion

    async def listar_por_feature(
        self, db: AsyncSession, *, feature_id: uuid.UUID
    ) -> list[SesionElicitacion]:
        result = await db.execute(
            select(SesionElicitacion).where(SesionElicitacion.feature_id == feature_id)
        )
        return list(result.scalars().all())


sesion_service = SesionElicitacionService(SesionElicitacion)
