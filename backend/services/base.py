"""CRUDBase — servicio genérico asíncrono para SQLAlchemy 2.0."""
from __future__ import annotations

import uuid
from typing import Any, Generic, Optional, Type, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import Base

ModelType = TypeVar("ModelType", bound=Base)


class CRUDBase(Generic[ModelType]):
    """Base para servicios CRUD genéricos asíncronos."""

    def __init__(self, model: Type[ModelType] | None = None) -> None:
        object.__setattr__(self, '__model', model)

    @property
    def model(self) -> Type[ModelType]:
        """Accede al modelo, resolviendo lazily desde __orig_bases__ si no fue inyectado."""
        m = object.__getattribute__(self, '__model')
        if m is not None:
            return m
        # Auto-detectar desde __orig_bases__ de la jerarquía de clases
        for cls in self.__class__.__mro__:
            if cls in (CRUDBase, Generic, object):
                continue
            for ta in getattr(cls, '__orig_bases__', ()):
                # ta es una parameterized alias, ej: CRUDBase[ADR]
                args = getattr(ta, '__args__', None)
                if args:
                    model_type = args[0]
                    object.__setattr__(self, '__model', model_type)
                    return model_type
        raise AttributeError(
            f'{self.__class__.__name__}.model: no model provided and could not '
            'auto-detect from CRUDBase[ModelType]'
        )

    async def get(self, db: AsyncSession, id: uuid.UUID) -> Optional[ModelType]:
        """Obtiene un registro por su ID.

        Args:
            db: Sesión de base de datos.
            id: UUID del registro.

        Returns:
            El modelo encontrado o None si no existe.
        """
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
        """Lista registros con filtros opcionales y paginación.

        Args:
            db: Sesión de base de datos.
            skip: Cantidad de registros a omitir (offset).
            limit: Cantidad máxima de registros a devolver.
            **filters: Filtros como clave=valor aplicados como condiciones where.

        Returns:
            Lista de modelos que coinciden con los filtros.
        """
        query = select(self.model)
        for key, val in filters.items():
            if val is not None and hasattr(self.model, key):
                query = query.where(getattr(self.model, key) == val)
        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        return list(result.scalars().all())

    async def create(self, db: AsyncSession, *, obj_in: dict[str, Any]) -> ModelType:
        """Crea un nuevo registro.

        Args:
            db: Sesión de base de datos.
            obj_in: Diccionario con los campos del modelo.

        Returns:
            El modelo creado con su ID asignado.
        """
        obj = self.model(**obj_in)
        db.add(obj)
        await db.flush()
        await db.refresh(obj)
        return obj

    def _setattrs(self, obj: ModelType, obj_in: dict[str, Any]) -> None:
        """Aplica atributos de obj_in al objeto, solo si existen en el modelo.

        Args:
            obj: Instancia del modelo a actualizar.
            obj_in: Diccionario con campos a actualizar.
        """
        for key, val in obj_in.items():
            if hasattr(obj, key):
                setattr(obj, key, val)

    async def update(
        self, db: AsyncSession, *, id: uuid.UUID, obj_in: dict[str, Any]
    ) -> Optional[ModelType]:
        """Actualiza un registro existente.

        Args:
            db: Sesión de base de datos.
            id: UUID del registro a actualizar.
            obj_in: Diccionario con los campos a actualizar.

        Returns:
            El modelo actualizado o None si no existe.
        """
        obj = await self.get(db, id)
        if obj is None:
            return None
        self._setattrs(obj, obj_in)
        await db.flush()
        await db.refresh(obj)
        return obj

    async def delete(self, db: AsyncSession, *, id: uuid.UUID) -> bool:
        """Elimina un registro por su ID.

        Args:
            db: Sesión de base de datos.
            id: UUID del registro a eliminar.

        Returns:
            True si se eliminó, False si no existía.
        """
        obj = await self.get(db, id)
        if obj is None:
            return False
        await db.delete(obj)
        await db.flush()
        return True