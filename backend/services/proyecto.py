"""Servicio CRUD para Proyectos."""
from __future__ import annotations

from .base import CRUDBase
from ..models.domain import Proyecto


class ProyectoService(CRUDBase[Proyecto]):
    """Servicio CRUD base para el modelo Proyecto."""

    pass


proyecto_service = ProyectoService(Proyecto)
