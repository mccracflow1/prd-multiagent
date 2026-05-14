"""Servicio CRUD para Tandas de Preguntas."""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import TandaPreguntas, EstadoTanda


class TandaPreguntasService(CRUDBase[TandaPreguntas]):
    """Servicio CRUD base para el modelo TandaPreguntas.

    Incluye métodos adicionales para gestión de rondas y aportes.
    """

    async def listar_por_sesion(
        self, db: AsyncSession, *, sesion_id: uuid.UUID
    ) -> list[TandaPreguntas]:
        """Lista tandas asociadas a una sesión, ordenadas por ronda.

        Args:
            db: Sesión de BD.
            sesion_id: UUID de la sesión asociada.

        Returns:
            Lista de tandas para la sesión.
        """
        result = await db.execute(
            select(TandaPreguntas)
            .where(TandaPreguntas.sesion_id == sesion_id)
            .order_by(TandaPreguntas.numero_ronda)
        )
        return list(result.scalars().all())

    async def marcar_respondida(
        self, db: AsyncSession, *, id: uuid.UUID
    ) -> TandaPreguntas | None:
        """Marca una tanda como RESPONDIDA.

        Args:
            db: Sesión de BD.
            id: UUID de la tanda.

        Returns:
            La tanda actualizada o None si no existe.
        """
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

        Args:
            db: Sesión de BD.
            id: UUID de la tanda.
            aportes_workers: Dict con estructura:
                - workers: list[dict] — aportes de cada worker
                - sub_critico: dict — análisis del sub crítico

        Returns:
            La tanda actualizada o None si no existe.
        """
        tanda = await self.get(db, id)
        if tanda is None:
            return None
        tanda.aportes_workers = aportes_workers
        await db.flush()
        await db.refresh(tanda)
        return tanda


tanda_service = TandaPreguntasService(TandaPreguntas)
