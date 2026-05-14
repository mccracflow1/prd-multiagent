"""Servicio CRUD para Requisitos No Funcionales (NFR)."""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import NFR


class NFRService(CRUDBase[NFR]):
    """Servicio CRUD base para el modelo NFR.

    Incluye método adicional listar_por_feature para filtrar NFRs por feature.
    """

    async def listar_por_feature(
        self, db: AsyncSession, *, feature_id: uuid.UUID
    ) -> list[NFR]:
        """Lista NFRs asociados a una feature, ordenados por tipo y fecha.

        Args:
            db: Sesión de BD.
            feature_id: UUID de la feature asociada.

        Returns:
            Lista de NFRs que coinciden con la feature.
        """
        result = await db.execute(
            select(NFR)
            .where(NFR.feature_id == feature_id)
            .order_by(NFR.tipo, NFR.creado_en)
        )
        return list(result.scalars().all())


nfr_service = NFRService(NFR)
