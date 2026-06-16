"""Servicio CRUD para Interrupciones HITL."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import InterruptHITL, EstadoInterruptHITL


class InterruptHITLService(CRUDBase[InterruptHITL]):
    """Servicio CRUD base para el modelo InterruptHITL.

    Incluye métodos adicionales para gestión de interrupts activos.
    """

    async def get_activo(
        self,
        db: AsyncSession,
        *,
        feature_id: uuid.UUID,
        grafo_id: str | None = None,
    ) -> InterruptHITL | None:
        """Busca el interrupt activo para una feature.

        Args:
            db: Sesión de BD.
            feature_id: UUID de la feature asociada.
            grafo_id: Opcional, filtra por grafo específico.

        Returns:
            El interrupt activo más reciente o None.
        """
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
        """Busca el interrupt activo por thread_id (para Grafo 4, thread_id = prd_id).

        Args:
            db: Sesión de BD.
            thread_id: ID del thread de conversación.
            grafo_id: Opcional, filtra por grafo específico.

        Returns:
            El interrupt activo más reciente o None.
        """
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
        """Registra la respuesta a un interrupt.

        Args:
            db: Sesión de BD.
            interrupt_id: UUID del interrupt.
            respuesta: Dict con la respuesta del usuario.

        Returns:
            El interrupt actualizado o None si no existe.
        """
        interrupt = await self.get(db, interrupt_id)
        if interrupt is None:
            return None
        interrupt.respuesta = respuesta
        interrupt.estado = EstadoInterruptHITL.RESPONDIDO
        interrupt.respondido_en = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(interrupt)
        return interrupt

    async def get_por_feature(
        self,
        db: AsyncSession,
        *,
        feature_id: uuid.UUID,
        grafo_id: str | None = None,
    ) -> list[InterruptHITL]:
        """Busca todos los interrupts para una feature (cualquier estado).

        Útil para reconstruir el historial completo de interacciones HITL.
        Ordenados por creation timestamp ascendente.

        Args:
            db: Sesión de BD.
            feature_id: UUID de la feature asociada.
            grafo_id: Opcional, filtra por grafo específico.

        Returns:
            Lista de interrupts ordenados por creado_en ASC.
        """
        conditions = [InterruptHITL.feature_id == feature_id]
        if grafo_id is not None:
            conditions.append(InterruptHITL.grafo_id == grafo_id)
        result = await db.execute(
            select(InterruptHITL)
            .where(*conditions)
            .order_by(InterruptHITL.creado_en.asc())
        )
        return list(result.scalars().all())

    async def get_por_thread(
        self,
        db: AsyncSession,
        *,
        thread_id: str,
        grafo_id: str | None = None,
    ) -> list[InterruptHITL]:
        """Busca todos los interrupts para un thread_id (cualquier estado).

        Args:
            db: Sesión de BD.
            thread_id: ID del thread de conversación.
            grafo_id: Opcional, filtra por grafo específico.

        Returns:
            Lista de interrupts ordenados por creado_en ASC.
        """
        conditions = [InterruptHITL.thread_id == thread_id]
        if grafo_id is not None:
            conditions.append(InterruptHITL.grafo_id == grafo_id)
        result = await db.execute(
            select(InterruptHITL)
            .where(*conditions)
            .order_by(InterruptHITL.creado_en.asc())
        )
        return list(result.scalars().all())

    async def marcar_procesado(
        self, db: AsyncSession, *, interrupt_id: uuid.UUID
    ) -> InterruptHITL | None:
        """Marca un interrupt como PROCESADO.

        Args:
            db: Sesión de BD.
            interrupt_id: UUID del interrupt.

        Returns:
            El interrupt actualizado o None si no existe.
        """
        interrupt = await self.get(db, interrupt_id)
        if interrupt is None:
            return None
        interrupt.estado = EstadoInterruptHITL.PROCESADO
        await db.flush()
        await db.refresh(interrupt)
        return interrupt


interrupt_service = InterruptHITLService(InterruptHITL)
