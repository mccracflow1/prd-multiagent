"""Servicio Feature — incluye lógica de transición de estado."""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import Feature, EstadoFlujoFeature, SesionElicitacion, EstadoSesion

logger = logging.getLogger(__name__)

TRANSICIONES_VALIDAS: dict[EstadoFlujoFeature, list[EstadoFlujoFeature]] = {
    EstadoFlujoFeature.BORRADOR: [EstadoFlujoFeature.DIAGNOSTICANDO],
    EstadoFlujoFeature.DIAGNOSTICANDO: [EstadoFlujoFeature.ELICITANDO],
    EstadoFlujoFeature.ELICITANDO: [EstadoFlujoFeature.ELICITACION_COMPLETADA],
    EstadoFlujoFeature.ELICITACION_COMPLETADA: [
        EstadoFlujoFeature.GI_BORRADOR,
        EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS,
    ],
    EstadoFlujoFeature.GI_BORRADOR: [EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS],
    EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS: [EstadoFlujoFeature.GI_FINAL_PENDIENTE],
    EstadoFlujoFeature.GI_FINAL_PENDIENTE: [EstadoFlujoFeature.REQ_TECNICOS_APROBADOS],
    EstadoFlujoFeature.REQ_TECNICOS_APROBADOS: [EstadoFlujoFeature.GENERANDO_HU],
    EstadoFlujoFeature.GENERANDO_HU: [EstadoFlujoFeature.HU_APROBADAS],
    EstadoFlujoFeature.HU_APROBADAS: [
        EstadoFlujoFeature.GENERANDO_PRD,
        EstadoFlujoFeature.LISTA_PARA_DESARROLLO,
    ],
    EstadoFlujoFeature.GENERANDO_PRD: [
        EstadoFlujoFeature.LISTA_PARA_DESARROLLO,
        EstadoFlujoFeature.HU_APROBADAS,
    ],
    EstadoFlujoFeature.LISTA_PARA_DESARROLLO: [],
}

ESTADOS_INTERNOS_PERMITIDOS = {
    EstadoFlujoFeature.ELICITANDO,
    EstadoFlujoFeature.GI_FINAL_PENDIENTE,
}


class FeatureStateMachine:
    """Máquina de estados para transiciones de Feature."""

    def __init__(self) -> None:
        self._transiciones = TRANSICIONES_VALIDAS

    def es_transicion_valida(
        self, estado_actual: EstadoFlujoFeature, estado_nuevo: EstadoFlujoFeature
    ) -> bool:
        """Verifica si una transición de estado es válida.

        Args:
            estado_actual: Estado actual del feature.
            estado_nuevo: Estado destino deseado.

        Returns:
            True si la transición es válida, False en caso contrario.
        """
        return estado_nuevo in self._transiciones.get(estado_actual, [])

    def es_estado_terminal(self, estado: EstadoFlujoFeature) -> bool:
        """Indica si el estado es terminal (sin transiciones salientes).

        Args:
            estado: Estado a verificar.

        Returns:
            True si es terminal, False en caso contrario.
        """
        return len(self._transiciones.get(estado, [])) == 0


class FeatureService(CRUDBase[Feature]):

    def __init__(self) -> None:
        super().__init__(Feature)
        self._state_machine = FeatureStateMachine()

    def es_transicion_valida(
        self, estado_actual: EstadoFlujoFeature, estado_nuevo: EstadoFlujoFeature
    ) -> bool:
        """Verifica si una transición de estado es válida.

        Args:
            estado_actual: Estado actual del feature.
            estado_nuevo: Estado destino deseado.

        Returns:
            True si la transición es válida, False en caso contrario.
        """
        return self._state_machine.es_transicion_valida(estado_actual, estado_nuevo)

    async def transicionar(
        self,
        db: AsyncSession,
        *,
        id: uuid.UUID,
        nuevo_estado: EstadoFlujoFeature,
        extra: dict | None = None,
    ) -> Optional[Feature]:
        """Transiciona un feature a un nuevo estado.

        Args:
            db: Sesión de base de datos.
            id: UUID del feature a transicionar.
            nuevo_estado: Estado destino.
            extra: Campos adicionales a actualizar junto con el estado.

        Returns:
            El feature actualizado o None si no se encontró.

        Raises:
            ValueError: Si la transición no es válida.
        """
        feature = await self.get(db, id)
        if feature is None:
            return None
        if not self.es_transicion_valida(feature.estado_flujo_feature, nuevo_estado):
            raise ValueError(
                f"Transición inválida: {feature.estado_flujo_feature} → {nuevo_estado}"
            )
        feature.estado_flujo_feature = nuevo_estado
        if extra:
            for k, v in extra.items():
                if hasattr(feature, k):
                    setattr(feature, k, v)
        await db.flush()
        await db.refresh(feature)
        logger.debug("Feature %s transicionado a %s", id, nuevo_estado)
        return feature

    async def _cerrar_sesion_si_existe(
        self, db: AsyncSession, feature_id: uuid.UUID
    ) -> Optional[SesionElicitacion]:
        """Busca y cierra la sesión activa de un feature si existe.

        Args:
            db: Sesión de base de datos.
            feature_id: UUID del feature.

        Returns:
            La sesión cerrada o None si no existía sesión activa.
        """
        result = await db.execute(
            select(SesionElicitacion).where(
                SesionElicitacion.feature_id == feature_id,
                SesionElicitacion.estado == EstadoSesion.ACTIVA,
            )
        )
        sesion = result.scalar_one_or_none()
        if sesion:
            sesion.estado = EstadoSesion.CERRADA
            sesion.cerrada_en = datetime.now(timezone.utc)
            await db.flush()
            logger.debug("Sesión %s cerrada para feature %s", sesion.id, feature_id)
        return sesion

    async def cerrar_sesion_activa(
        self, db: AsyncSession, *, feature_id: uuid.UUID
    ) -> Optional[Feature]:
        """Cierra la sesión de elicitación activa de un feature.

        Args:
            db: Sesión de base de datos.
            feature_id: UUID del feature.

        Returns:
            El feature actualizado o None si no se encontró.
        """
        feature = await self.get(db, feature_id)
        if feature is None:
            return None
        await self._cerrar_sesion_si_existe(db, feature_id)
        return feature

    async def listar_por_proyecto(
        self, db: AsyncSession, *, proyecto_id: uuid.UUID, skip: int = 0, limit: int = 100
    ) -> list[Feature]:
        """Lista features de un proyecto con paginación.

        Args:
            db: Sesión de base de datos.
            proyecto_id: UUID del proyecto.
            skip: Cantidad de registros a omitir.
            limit: Cantidad máxima de registros.

        Returns:
            Lista de features del proyecto.
        """
        result = await db.execute(
            select(Feature)
            .where(Feature.proyecto_id == proyecto_id)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())


feature_service = FeatureService()