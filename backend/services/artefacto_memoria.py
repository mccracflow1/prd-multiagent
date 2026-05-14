"""Servicio para ArtefactoMemoriaAgente — historial versionado de artefactos."""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import ArtefactoMemoriaAgente, TipoArtefacto

# Versión inicial de cualquier artefacto nuevo
_VERSION_INICIAL: int = 1


class ArtefactoMemoriaService(CRUDBase[ArtefactoMemoriaAgente]):
    """Servicio CRUD para ArtefactoMemoriaAgente con historial de versiones."""

    async def listar_por_feature(
        self, db: AsyncSession, *, feature_id: uuid.UUID
    ) -> list[ArtefactoMemoriaAgente]:
        """Lista todos los artefactos de memoria de una feature.

        Ordena por tipo de artefacto y luego por fecha de creacion descendente
        (mas reciente primero dentro de cada tipo).
        """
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
        """Obtiene la versión más reciente de un tipo de artefacto para una feature."""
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

    def _calcular_siguiente_version(self, existente: ArtefactoMemoriaAgente | None) -> int:
        """Calcula la próxima versión para un artefacto.

        Si existe una versión previa, incrementa en 1.
        Si no existe (primera versión), retorna 1.
        """
        return (existente.version + 1) if existente is not None else _VERSION_INICIAL

    async def upsert(
        self,
        db: AsyncSession,
        *,
        feature_id: uuid.UUID,
        grafo_id: str,
        tipo_artefacto: TipoArtefacto,
        contenido: dict,
    ) -> ArtefactoMemoriaAgente:
        """Inserta una nueva version del artefacto - preserva el historial completo.

        Busca la última versión existente para calcular el siguiente número de versión.
        Crea una nueva fila con version+1 en lugar de actualizar la existente.
        """
        existente = await self.get_ultimo_por_tipo(
            db, feature_id=feature_id, tipo=tipo_artefacto
        )
        next_version = self._calcular_siguiente_version(existente)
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