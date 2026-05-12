import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import InterruptHITL, EstadoInterruptHITL


class InterruptHITLService(CRUDBase[InterruptHITL]):

    async def get_activo(
        self,
        db: AsyncSession,
        *,
        feature_id: uuid.UUID,
        grafo_id: str | None = None,
    ) -> InterruptHITL | None:
        conditions = [
            InterruptHITL.feature_id == feature_id,
            InterruptHITL.estado == EstadoInterruptHITL.ESPERANDO_RESPUESTA,
        ]
        if grafo_id is not None:
            conditions.append(InterruptHITL.grafo_id == grafo_id)
        result = await db.execute(
            select(InterruptHITL)
            .where(*conditions)
            .order_by(InterruptHITL.creado_en.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def get_activo_por_thread(
        self,
        db: AsyncSession,
        *,
        thread_id: str,
        grafo_id: str | None = None,
    ) -> InterruptHITL | None:
        """Busca el interrupt activo por thread_id (para Grafo 4, thread_id = prd_id)."""
        conditions = [
            InterruptHITL.thread_id == thread_id,
            InterruptHITL.estado == EstadoInterruptHITL.ESPERANDO_RESPUESTA,
        ]
        if grafo_id is not None:
            conditions.append(InterruptHITL.grafo_id == grafo_id)
        result = await db.execute(
            select(InterruptHITL)
            .where(*conditions)
            .order_by(InterruptHITL.creado_en.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def responder(
        self,
        db: AsyncSession,
        *,
        interrupt_id: uuid.UUID,
        respuesta: dict,
    ) -> InterruptHITL | None:
        interrupt = await self.get(db, interrupt_id)
        if interrupt is None:
            return None
        interrupt.respuesta = respuesta
        interrupt.estado = EstadoInterruptHITL.RESPONDIDO
        interrupt.respondido_en = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(interrupt)
        return interrupt

    async def marcar_procesado(
        self, db: AsyncSession, *, interrupt_id: uuid.UUID
    ) -> InterruptHITL | None:
        interrupt = await self.get(db, interrupt_id)
        if interrupt is None:
            return None
        interrupt.estado = EstadoInterruptHITL.PROCESADO
        await db.flush()
        await db.refresh(interrupt)
        return interrupt


interrupt_service = InterruptHITLService(InterruptHITL)
