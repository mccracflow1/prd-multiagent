"""Servicio CRUD para Componentes Técnicos."""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import ComponenteTecnico


class ComponenteTecnicoService(CRUDBase[ComponenteTecnico]):
    """Servicio CRUD base para el modelo ComponenteTecnico.

    Incluye método adicional listar_por_feature.
    """

    async def listar_por_feature(
        self, db: AsyncSession, *, feature_id: uuid.UUID
    ) -> list[ComponenteTecnico]:
        """Lista componentes técnicos asociados a una feature.

        Args:
            db: Sesión de BD.
            feature_id: UUID de la feature asociada.

        Returns:
            Lista de componentes para la feature.
        """
        result = await db.execute(
            select(ComponenteTecnico).where(ComponenteTecnico.feature_id == feature_id)
        )
        return list(result.scalars().all())


componente_service = ComponenteTecnicoService(ComponenteTecnico)
