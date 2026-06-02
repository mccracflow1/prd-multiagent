"""Servicio CRUD para Sesiones de Elicitación."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import SesionElicitacion, EstadoSesion


class SesionElicitacionService(CRUDBase[SesionElicitacion]):
    """Servicio CRUD base para el modelo SesionElicitacion.

    Incluye métodos adicionales para gestión del ciclo de vida de la sesión.
    """

    async def get_activa(
        self, db: AsyncSession, *, feature_id: uuid.UUID, grafo_id: str | None = None
    ) -> SesionElicitacion | None:
        """Devuelve la sesión ACTIVA más reciente para la feature.

        Usa ORDER BY + LIMIT 1 para tolerar el caso de múltiples sesiones ACTIVA
        (puede ocurrir si el grafo es relanzado sin cerrar la sesión anterior).

        Args:
            db: Sesión de BD.
            feature_id: UUID de la feature asociada.
            grafo_id: Filtro opcional por grafo ('GRAFO_1' | 'GRAFO_2').
                      Si es None, retorna la sesión activa más reciente sin importar el grafo.

        Returns:
            La sesión activa más reciente o None si no hay ninguna.
        """
        filters = [
            SesionElicitacion.feature_id == feature_id,
            SesionElicitacion.estado == EstadoSesion.ACTIVA,
        ]
        if grafo_id is not None:
            filters.append(SesionElicitacion.grafo_id == grafo_id)
        result = await db.execute(
            select(SesionElicitacion)
            .where(*filters)
            .order_by(SesionElicitacion.iniciada_en.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def cerrar(
        self, db: AsyncSession, *, id: uuid.UUID
    ) -> SesionElicitacion | None:
        """Cierra una sesión cambiando su estado a CERRADA.

        Args:
            db: Sesión de BD.
            id: UUID de la sesión a cerrar.

        Returns:
            La sesión cerrada o None si no existe.
        """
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

        Args:
            db: Sesión de BD.
            id: UUID de la sesión.
            resumen_cierre: Dict con información de cierre:
                - rondas_completadas: int
                - items_cerrados: list
                - workers_activos: list
                - analisis_final: str

        Returns:
            La sesión con resumen actualizado o None si no existe.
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
        """Lista todas las sesiones asociadas a una feature.

        Args:
            db: Sesión de BD.
            feature_id: UUID de la feature asociada.

        Returns:
            Lista de sesiones para la feature.
        """
        result = await db.execute(
            select(SesionElicitacion).where(SesionElicitacion.feature_id == feature_id)
        )
        return list(result.scalars().all())


sesion_service = SesionElicitacionService(SesionElicitacion)
