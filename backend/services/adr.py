import uuid

from sqlalchemy import select, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import ADR, AlcanceADR, EstadoADR, CapaADR


class ADRService(CRUDBase[ADR]):

    async def listar_por_feature(
        self, db: AsyncSession, *, feature_id: uuid.UUID
    ) -> list[ADR]:
        result = await db.execute(
            select(ADR).where(ADR.feature_id == feature_id)
        )
        return list(result.scalars().all())

    async def listar_por_proyecto(
        self, db: AsyncSession, *, proyecto_id: uuid.UUID
    ) -> list[ADR]:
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
        Devuelve: GLOBAL + PROYECTO(proyectoId) + FEATURE(featureId) con estado APROBADO|VIGENTE.
        """
        estados_validos = [EstadoADR.APROBADO, EstadoADR.VIGENTE]
        condiciones = [
            ADR.alcance == AlcanceADR.GLOBAL,
            and_(ADR.alcance == AlcanceADR.PROYECTO, ADR.proyecto_id == proyecto_id),
        ]
        if feature_id:
            condiciones.append(
                and_(ADR.alcance == AlcanceADR.FEATURE, ADR.feature_id == feature_id)
            )
        result = await db.execute(
            select(ADR)
            .where(ADR.estado.in_(estados_validos), or_(*condiciones))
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
        """Consulta filtrada por capas para workers específicos."""
        estados_validos = [EstadoADR.APROBADO, EstadoADR.VIGENTE]
        condiciones_alcance = [
            ADR.alcance == AlcanceADR.GLOBAL,
            and_(ADR.alcance == AlcanceADR.PROYECTO, ADR.proyecto_id == proyecto_id),
        ]
        if feature_id:
            condiciones_alcance.append(
                and_(ADR.alcance == AlcanceADR.FEATURE, ADR.feature_id == feature_id)
            )
        result = await db.execute(
            select(ADR)
            .where(
                ADR.estado.in_(estados_validos),
                ADR.capa.in_(capas),
                or_(*condiciones_alcance),
            )
        )
        return list(result.scalars().all())


adr_service = ADRService(ADR)
