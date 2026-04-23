"""
CRUDBase — servicio genérico asíncrono para SQLAlchemy 2.0.
Todas las operaciones básicas comparten esta base.
"""
from __future__ import annotations

import uuid
from typing import Any, Generic, Optional, Type, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import Base

ModelType = TypeVar("ModelType", bound=Base)


class CRUDBase(Generic[ModelType]):
    def __init__(self, model: Type[ModelType]) -> None:
        self.model = model

    async def get(self, db: AsyncSession, id: uuid.UUID) -> Optional[ModelType]:
        result = await db.execute(select(self.model).where(self.model.id == id))
        return result.scalar_one_or_none()

    async def list(
        self,
        db: AsyncSession,
        *,
        skip: int = 0,
        limit: int = 100,
        **filters: Any,
    ) -> list[ModelType]:
        q = select(self.model)
        for key, val in filters.items():
            if val is not None and hasattr(self.model, key):
                q = q.where(getattr(self.model, key) == val)
        q = q.offset(skip).limit(limit)
        result = await db.execute(q)
        return list(result.scalars().all())

    async def create(self, db: AsyncSession, *, obj_in: dict[str, Any]) -> ModelType:
        obj = self.model(**obj_in)
        db.add(obj)
        await db.flush()          # obtiene el id sin hacer commit todavía
        await db.refresh(obj)
        return obj

    async def update(
        self, db: AsyncSession, *, id: uuid.UUID, obj_in: dict[str, Any]
    ) -> Optional[ModelType]:
        obj = await self.get(db, id)
        if obj is None:
            return None
        for key, val in obj_in.items():
            if hasattr(obj, key):
                setattr(obj, key, val)
        await db.flush()
        await db.refresh(obj)
        return obj

    async def delete(self, db: AsyncSession, *, id: uuid.UUID) -> bool:
        obj = await self.get(db, id)
        if obj is None:
            return False
        await db.delete(obj)
        await db.flush()
        return True
