import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import TandaPreguntas, EstadoTanda


class TandaPreguntasService(CRUDBase[TandaPreguntas]):

    async def listar_por_sesion(
        self, db: AsyncSession, *, sesion_id: uuid.UUID
    ) -> list[TandaPreguntas]:
        result = await db.execute(
            select(TandaPreguntas)
            .where(TandaPreguntas.sesion_id == sesion_id)
            .order_by(TandaPreguntas.numero_ronda)
        )
        return list(result.scalars().all())

    async def marcar_respondida(
        self, db: AsyncSession, *, id: uuid.UUID
    ) -> TandaPreguntas | None:
        tanda = await self.get(db, id)
        if tanda is None:
            return None
        tanda.estado = EstadoTanda.RESPONDIDA
        await db.flush()
        await db.refresh(tanda)
        return tanda

    async def actualizar_aportes(
        self, db: AsyncSession, *, id: uuid.UUID, aportes_workers: dict
    ) -> TandaPreguntas | None:
        """Persiste los aportes de los workers y Sub Crítico para una tanda.

        aportes_workers: {
            "workers": [ { subagente, ronda, analisis, preguntasGeneradas, ... } ],
            "sub_critico": { analisis, itemsAbiertos, itemsCerrados, completitudTotal, ... }
        }
        """
        tanda = await self.get(db, id)
        if tanda is None:
            return None
        tanda.aportes_workers = aportes_workers
        await db.flush()
        await db.refresh(tanda)
        return tanda


tanda_service = TandaPreguntasService(TandaPreguntas)
