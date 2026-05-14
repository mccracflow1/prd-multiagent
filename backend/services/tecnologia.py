"""Servicio CRUD para Tecnologías."""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import Tecnologia


class TecnologiaService(CRUDBase[Tecnologia]):
    """Servicio CRUD base para el modelo Tecnologia.

    Incluye método adicional listar_por_componente.
    """

    async def listar_por_componente(
        self, db: AsyncSession, *, componente_tecnico_id: uuid.UUID
    ) -> list[Tecnologia]:
        """Lista tecnologías asociadas a un componente técnico.

        Args:
            db: Sesión de BD.
            componente_tecnico_id: UUID del componente asociado.

        Returns:
            Lista de tecnologías para el componente.
        """
        result = await db.execute(
            select(Tecnologia).where(Tecnologia.componente_tecnico_id == componente_tecnico_id)
        )
        return list(result.scalars().all())


tecnologia_service = TecnologiaService(Tecnologia)
