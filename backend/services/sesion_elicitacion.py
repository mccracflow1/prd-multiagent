import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import SesionElicitacion, EstadoSesion


class SesionElicitacionService(CRUDBase[SesionElicitacion]):

    async def get_activa(
        self, db: AsyncSession, *, feature_id: uuid.UUID
    ) -> SesionElicitacion | None:
        """Devuelve la sesión ACTIVA más reciente para la feature.

        Usa ORDER BY + LIMIT 1 para tolerar el caso de múltiples sesiones ACTIVA
        (puede ocurrir si el grafo es relanzado sin cerrar la sesión anterior).
        """
        result = await db.execute(
            select(SesionElicitacion)
            .where(
                SesionElicitacion.feature_id == feature_id,
                SesionElicitacion.estado == EstadoSesion.ACTIVA,
            )
            .order_by(SesionElicitacion.iniciada_en.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def cerrar(
        self, db: AsyncSession, *, id: uuid.UUID
    ) -> SesionElicitacion | None:
        sesion = await self.get(db, id)
        if sesion is None:
            return None
        sesion.estado = EstadoSesion.CERRADA
        sesion.cerrada_en = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(sesion)
        return sesion

    async def registrar_cierre(
        self, db: AsyncSession, *, id: uuid.UUID, resumen_cierre: dict
    ) -> SesionElicitacion | None:
        """Persiste el resumen de cierre (datos del Sub Crítico) en la sesión.

        resumen_cierre: {
            "rondas_completadas": int,
            "items_cerrados": [...],
            "workers_activos": [...],
            "analisis_final": str
        }
        """
        sesion = await self.get(db, id)
        if sesion is None:
            return None
        sesion.resumen_cierre = resumen_cierre
        await db.flush()
        await db.refresh(sesion)
        return sesion

    async def listar_por_feature(
        self, db: AsyncSession, *, feature_id: uuid.UUID
    ) -> list[SesionElicitacion]:
        result = await db.execute(
            select(SesionElicitacion).where(SesionElicitacion.feature_id == feature_id)
        )
        return list(result.scalars().all())


sesion_service = SesionElicitacionService(SesionElicitacion)
