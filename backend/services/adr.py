"""ADR — Advanced Design Record: servicio de gestión de decisiones."""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import ADR, AlcanceADR, EstadoADR, CapaADR

_ESTADOS_VALIDOS_CONSULTA = [EstadoADR.APROBADO, EstadoADR.VIGENTE]


class ADRService(CRUDBase[ADR]):

    async def get_by_titulo(
        self, db: AsyncSession, *, feature_id: uuid.UUID, titulo: str
    ) -> ADR | None:
        """Busca un ADR por (feature_id, titulo) — usado para dedup/upsert.

        Args:
            db: Sesión de base de datos.
            feature_id: UUID de la feature asociada.
            titulo: Título del ADR.

        Returns:
            El ADR encontrado o None si no existe.
        """
        result = await db.execute(
            select(ADR).where(ADR.feature_id == feature_id, ADR.titulo == titulo)
        )
        return result.scalar_one_or_none()

    async def _build_condiciones_alcance(
        self,
        proyecto_id: uuid.UUID,
        feature_id: uuid.UUID | None = None,
    ) -> list[Any]:
        """Construye condiciones de alcance para consultas.

        Args:
            proyecto_id: UUID del proyecto.
            feature_id: UUID opcional de feature.

        Returns:
            Lista de condiciones para usar con or_().
        """
        condiciones = [
            ADR.alcance == AlcanceADR.GLOBAL,
            and_(ADR.alcance == AlcanceADR.PROYECTO, ADR.proyecto_id == proyecto_id),
        ]
        if feature_id:
            condiciones.append(
                and_(ADR.alcance == AlcanceADR.FEATURE, ADR.feature_id == feature_id)
            )
        return condiciones

    async def upsert(self, db: AsyncSession, *, obj_in: dict[str, Any]) -> ADR:
        """Crea o actualiza un ADR por (feature_id, titulo).

        Si ya existe un ADR con el mismo (feature_id, titulo): actualiza todos los
        campos EXCEPTO 'estado' si el existente ya está APROBADO (no se degrada).
        Si no existe: crea uno nuevo.

        Args:
            db: Sesión de base de datos.
            obj_in: Diccionario con campos del ADR.

        Returns:
            El ADR creado o actualizado.
        """
        feature_id_val = obj_in.get("feature_id")
        titulo_val = obj_in.get("titulo", "")

        existente: ADR | None = None
        if feature_id_val and titulo_val:
            existente = await self.get_by_titulo(
                db, feature_id=feature_id_val, titulo=titulo_val
            )

        if existente is not None:
            return await self._actualizar_sin_degradar(db, existente, obj_in)

        return await self.create(db, obj_in=dict(obj_in))

    async def _actualizar_sin_degradar(
        self, db: AsyncSession, existente: ADR, obj_in: dict[str, Any]
    ) -> ADR:
        """Actualiza un ADR existente sin degradar estado APROBADO.

        Args:
            db: Sesión de base de datos.
            existente: ADR existente a actualizar.
            obj_in: Nuevos valores.

        Returns:
            El ADR actualizado.
        """
        campos_a_actualizar = dict(obj_in)
        if (
            existente.estado == EstadoADR.APROBADO
            and campos_a_actualizar.get("estado") == EstadoADR.BORRADOR
        ):
            campos_a_actualizar.pop("estado", None)
        campos_a_actualizar.pop("feature_id", None)
        campos_a_actualizar.pop("proyecto_id", None)
        return await self.update(db, id=existente.id, obj_in=campos_a_actualizar)

    async def listar_por_feature(
        self, db: AsyncSession, *, feature_id: uuid.UUID
    ) -> list[ADR]:
        """Lista ADRs asociados a una feature.

        Args:
            db: Sesión de base de datos.
            feature_id: UUID de la feature.

        Returns:
            Lista de ADRs de la feature.
        """
        result = await db.execute(
            select(ADR).where(ADR.feature_id == feature_id)
        )
        return list(result.scalars().all())

    async def listar_por_proyecto(
        self, db: AsyncSession, *, proyecto_id: uuid.UUID
    ) -> list[ADR]:
        """Lista ADRs de un proyecto.

        Args:
            db: Sesión de base de datos.
            proyecto_id: UUID del proyecto.

        Returns:
            Lista de ADRs del proyecto.
        """
        result = await db.execute(
            select(ADR).where(ADR.proyecto_id == proyecto_id)
        )
        return list(result.scalars().all())

    async def consulta_inicial_grafo(
        self,
        db: AsyncSession,
        *,
        proyecto_id: uuid.UUID,
        feature_id: uuid.UUID | None = None,
    ) -> list[ADR]:
        """Consulta inicial de ADRs que hacen todos los grafos al arrancar.

        Devuelve: GLOBAL + PROYECTO(proyectoId) + FEATURE(featureId)
        con estado APROBADO|VIGENTE.

        Args:
            db: Sesión de base de datos.
            proyecto_id: UUID del proyecto.
            feature_id: UUID opcional de feature.

        Returns:
            Lista de ADRs válidos para el grafo.
        """
        condiciones = await self._build_condiciones_alcance(proyecto_id, feature_id)
        result = await db.execute(
            select(ADR)
            .where(ADR.estado.in_(_ESTADOS_VALIDOS_CONSULTA), or_(*condiciones))
            .order_by(ADR.alcance, ADR.creado_en.desc())
        )
        return list(result.scalars().all())

    async def consulta_por_capa(
        self,
        db: AsyncSession,
        *,
        proyecto_id: uuid.UUID,
        feature_id: uuid.UUID | None = None,
        capas: list[CapaADR],
    ) -> list[ADR]:
        """Consulta filtrada por capas para workers específicos.

        Args:
            db: Sesión de base de datos.
            proyecto_id: UUID del proyecto.
            feature_id: UUID opcional de feature.
            capas: Lista de capas a filtrar.

        Returns:
            Lista de ADRs que pertenecen a las capas especificadas.
        """
        condiciones = await self._build_condiciones_alcance(proyecto_id, feature_id)
        result = await db.execute(
            select(ADR)
            .where(
                ADR.estado.in_(_ESTADOS_VALIDOS_CONSULTA),
                ADR.capa.in_(capas),
                or_(*condiciones),
            )
        )
        return list(result.scalars().all())


adr_service = ADRService()