"""Servicio CRUD para Criterios Gherkin."""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import CriterioGherkin


class CriterioGherkinService(CRUDBase[CriterioGherkin]):
    """Servicio CRUD base para el modelo CriterioGherkin.

    Incluye método adicional listar_por_hu.
    """

    async def listar_por_hu(
        self, db: AsyncSession, *, hu_id: uuid.UUID
    ) -> list[CriterioGherkin]:
        """Lista criterios Gherkin asociados a una historia de usuario.

        Args:
            db: Sesión de BD.
            hu_id: UUID de la historia de usuario asociada.

        Returns:
            Lista de criterios para la HU.
        """
        result = await db.execute(
            select(CriterioGherkin).where(CriterioGherkin.hu_id == hu_id)
        )
        return list(result.scalars().all())


criterio_service = CriterioGherkinService(CriterioGherkin)
