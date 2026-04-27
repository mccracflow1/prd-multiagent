import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import ArtefactoMemoriaAgente, TipoArtefacto


class ArtefactoMemoriaService(CRUDBase[ArtefactoMemoriaAgente]):

    async def listar_por_feature(
        self, db: AsyncSession, *, feature_id: uuid.UUID
    ) -> list[ArtefactoMemoriaAgente]:
        result = await db.execute(
            select(ArtefactoMemoriaAgente)
            .where(ArtefactoMemoriaAgente.feature_id == feature_id)
            .order_by(ArtefactoMemoriaAgente.tipo_artefacto, ArtefactoMemoriaAgente.creado_en.desc())
        )
        return list(result.scalars().all())

    async def listar_versiones(
        self,
        db: AsyncSession,
        *,
        feature_id: uuid.UUID,
        tipo: TipoArtefacto,
    ) -> list[ArtefactoMemoriaAgente]:
        """Retorna todas las versiones de un artefacto, ordenadas de más antigua a más nueva."""
        result = await db.execute(
            select(ArtefactoMemoriaAgente)
            .where(
                ArtefactoMemoriaAgente.feature_id == feature_id,
                ArtefactoMemoriaAgente.tipo_artefacto == tipo,
            )
            .order_by(ArtefactoMemoriaAgente.version.asc())
        )
        return list(result.scalars().all())

    async def get_ultimo_por_tipo(
        self,
        db: AsyncSession,
        *,
        feature_id: uuid.UUID,
        tipo: TipoArtefacto,
    ) -> ArtefactoMemoriaAgente | None:
        result = await db.execute(
            select(ArtefactoMemoriaAgente)
            .where(
                ArtefactoMemoriaAgente.feature_id == feature_id,
                ArtefactoMemoriaAgente.tipo_artefacto == tipo,
            )
            .order_by(ArtefactoMemoriaAgente.version.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def upsert(
        self,
        db: AsyncSession,
        *,
        feature_id: uuid.UUID,
        grafo_id: str,
        tipo_artefacto: TipoArtefacto,
        contenido: dict,
    ) -> ArtefactoMemoriaAgente:
        """Inserta una nueva fila por cada versión — preserva el historial completo."""
        existente = await self.get_ultimo_por_tipo(
            db, feature_id=feature_id, tipo=tipo_artefacto
        )
        next_version = (existente.version + 1) if existente is not None else 1
        return await self.create(
            db,
            obj_in={
                "feature_id": feature_id,
                "grafo_id": grafo_id,
                "tipo_artefacto": tipo_artefacto,
                "contenido": contenido,
                "version": next_version,
            },
        )


artefacto_service = ArtefactoMemoriaService(ArtefactoMemoriaAgente)
