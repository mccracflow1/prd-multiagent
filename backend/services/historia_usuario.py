"""Servicio CRUD para HistoriaUsuario con soporte de precarga de criterios Gherkin."""
from __future__ import annotations

import uuid

from sqlalchemy import delete as sql_delete
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .base import CRUDBase
from ..models.domain import HistoriaUsuario, EstadoHU, CriterioGherkin


class HistoriaUsuarioService(CRUDBase[HistoriaUsuario]):
    """Servicio CRUD para HistoriaUsuario con métodos de consulta enriquecidos."""

    async def get(self, db: AsyncSession, id: uuid.UUID) -> HistoriaUsuario | None:  # type: ignore[override]
        """Obtiene una HU por ID con criterios Gherkin precargados via selectinload."""
        result = await db.execute(
            select(HistoriaUsuario)
            .where(HistoriaUsuario.id == id)
            .options(selectinload(HistoriaUsuario.criterios))
        )
        return result.scalar_one_or_none()

    async def listar_por_plan(
        self, db: AsyncSession, *, plan_desarrollo_id: uuid.UUID
    ) -> list[HistoriaUsuario]:
        """Lista HUs de un plan ordenadas por orden lógico global.

        Orden: orden ASC dentro de cada componente (nulls al final), luego creada_en.
        El orden global entre componentes se resuelve en el frontend usando el
        índice del componente en el plan.
        Usa selectinload para precargar criterios y evitar N+1 en serialización.
        """
        result = await db.execute(
            select(HistoriaUsuario)
            .where(HistoriaUsuario.plan_desarrollo_id == plan_desarrollo_id)
            .options(selectinload(HistoriaUsuario.criterios))
            .order_by(
                HistoriaUsuario.componente_desarrollo,
                HistoriaUsuario.orden.asc().nulls_last(),
                HistoriaUsuario.creada_en,
            )
        )
        return list(result.scalars().all())

    async def contar_no_aprobadas(
        self, db: AsyncSession, *, plan_desarrollo_id: uuid.UUID
    ) -> int:
        """Cuenta HUs de un plan que aún no están aprobadas ni tienen PRD."""
        result = await db.execute(
            select(func.count(HistoriaUsuario.id)).where(
                HistoriaUsuario.plan_desarrollo_id == plan_desarrollo_id,
                HistoriaUsuario.estado.not_in([EstadoHU.APROBADA, EstadoHU.CON_PRD]),
            )
        )
        return result.scalar_one()

    async def marcar_con_prd(
        self,
        db: AsyncSession,
        *,
        hu_ids: list[uuid.UUID],
    ) -> int:
        """Marca múltiples HUs como CON_PRD.

        Patrón N+1 intencional: cada HU se lee individualmente para verificar
        existencia antes de modificar. Esto permite contar准确的actualizados
        y evitar modificar HUs que no existen.
        Retorna la cantidad de HUs efectivamente actualizadas.
        """
        count = 0
        for hu_id in hu_ids:
            hu = await self.get(db, hu_id)
            if hu:
                hu.estado = EstadoHU.CON_PRD
                count += 1
        await db.flush()
        return count

    async def delete_por_plan(
        self, db: AsyncSession, *, plan_desarrollo_id: uuid.UUID
    ) -> int:
        """Elimina todas las HUs (y sus criterios vía ON DELETE CASCADE) de un plan.

        Retorna la cantidad de HUs eliminadas.
        Usa RETURNING(hu.id) para contar las filas eliminadas ya que
        ChunkedIteratorResult de SQLAlchemy no provee .rowcount confiable.
        """
        result = await db.execute(
            sql_delete(HistoriaUsuario)
            .where(HistoriaUsuario.plan_desarrollo_id == plan_desarrollo_id)
            .returning(HistoriaUsuario.id)
        )
        return len(result.all())


historia_service = HistoriaUsuarioService(HistoriaUsuario)