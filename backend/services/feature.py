"""Servicio Feature — incluye lógica de transición de estado."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import Feature, EstadoFlujoFeature, SesionElicitacion, EstadoSesion

# Grafo de transiciones válidas (estado_actual → estados_permitidos)
TRANSICIONES_VALIDAS: dict[EstadoFlujoFeature, list[EstadoFlujoFeature]] = {
    EstadoFlujoFeature.BORRADOR: [EstadoFlujoFeature.DIAGNOSTICANDO],
    EstadoFlujoFeature.DIAGNOSTICANDO: [EstadoFlujoFeature.ELICITANDO],         # señal interna
    EstadoFlujoFeature.ELICITANDO: [EstadoFlujoFeature.ELICITACION_COMPLETADA],
    EstadoFlujoFeature.ELICITACION_COMPLETADA: [EstadoFlujoFeature.GI_BORRADOR, EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS],
    EstadoFlujoFeature.GI_BORRADOR: [EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS],
    EstadoFlujoFeature.DEFINIENDO_REQ_TECNICOS: [EstadoFlujoFeature.GI_FINAL_PENDIENTE],  # señal interna
    EstadoFlujoFeature.GI_FINAL_PENDIENTE: [EstadoFlujoFeature.REQ_TECNICOS_APROBADOS],
    EstadoFlujoFeature.REQ_TECNICOS_APROBADOS: [EstadoFlujoFeature.GENERANDO_HU],
    EstadoFlujoFeature.GENERANDO_HU: [EstadoFlujoFeature.HU_APROBADAS],
    EstadoFlujoFeature.HU_APROBADAS: [EstadoFlujoFeature.GENERANDO_PRD, EstadoFlujoFeature.LISTA_PARA_DESARROLLO],
    EstadoFlujoFeature.GENERANDO_PRD: [EstadoFlujoFeature.LISTA_PARA_DESARROLLO, EstadoFlujoFeature.HU_APROBADAS],
    EstadoFlujoFeature.LISTA_PARA_DESARROLLO: [],
}

# Sólo estos estados pueden ser señalizados por grafos vía /internal/
ESTADOS_INTERNOS_PERMITIDOS = {
    EstadoFlujoFeature.ELICITANDO,
    EstadoFlujoFeature.GI_FINAL_PENDIENTE,
}


class FeatureService(CRUDBase[Feature]):

    def es_transicion_valida(
        self, estado_actual: EstadoFlujoFeature, estado_nuevo: EstadoFlujoFeature
    ) -> bool:
        return estado_nuevo in TRANSICIONES_VALIDAS.get(estado_actual, [])

    async def transicionar(
        self,
        db: AsyncSession,
        *,
        id: uuid.UUID,
        nuevo_estado: EstadoFlujoFeature,
        extra: dict | None = None,
    ) -> Feature | None:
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
        return feature

    async def cerrar_sesion_activa(self, db: AsyncSession, *, feature_id: uuid.UUID) -> None:
        """Cierra la sesión de elicitación activa de un feature."""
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

    async def listar_por_proyecto(
        self, db: AsyncSession, *, proyecto_id: uuid.UUID, skip: int = 0, limit: int = 100
    ) -> list[Feature]:
        result = await db.execute(
            select(Feature)
            .where(Feature.proyecto_id == proyecto_id)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())


feature_service = FeatureService(Feature)
