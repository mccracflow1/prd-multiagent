import uuid
from typing import Any

from sqlalchemy import select, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import ADR, AlcanceADR, EstadoADR, CapaADR


class ADRService(CRUDBase[ADR]):

    async def get_by_titulo(
        self, db: AsyncSession, *, feature_id: uuid.UUID, titulo: str
    ) -> ADR | None:
        """Busca un ADR por (feature_id, titulo) — usado para dedup/upsert."""
        result = await db.execute(
            select(ADR).where(ADR.feature_id == feature_id, ADR.titulo == titulo)
        )
        return result.scalar_one_or_none()

    async def upsert(self, db: AsyncSession, *, obj_in: dict[str, Any]) -> ADR:
        """Crea o actualiza un ADR por (feature_id, titulo).

        - Si ya existe un ADR con el mismo (feature_id, titulo): actualiza todos los
          campos EXCEPTO 'estado' si el existente ya está APROBADO (no se degrada).
        - Si no existe: crea uno nuevo.
        Retorna el objeto resultante (nuevo o actualizado).
        """
        feature_id_val = obj_in.get("feature_id")
        titulo_val = obj_in.get("titulo", "")

        existente: ADR | None = None
        if feature_id_val and titulo_val:
            existente = await self.get_by_titulo(
                db, feature_id=feature_id_val, titulo=titulo_val
            )

        if existente is not None:
            # No degradar estado: si ya está APROBADO, ignorar el nuevo estado BORRADOR
            campos_a_actualizar = {k: v for k, v in obj_in.items()}
            if (
                existente.estado == EstadoADR.APROBADO
                and campos_a_actualizar.get("estado") == EstadoADR.BORRADOR
            ):
                campos_a_actualizar.pop("estado", None)
            # No modificar feature_id / proyecto_id (integridad referencial)
            campos_a_actualizar.pop("feature_id", None)
            campos_a_actualizar.pop("proyecto_id", None)
            return await self.update(db, id=existente.id, obj_in=campos_a_actualizar)

        return await self.create(db, obj_in=obj_in)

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
