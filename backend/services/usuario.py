"""Servicio CRUD para Usuarios."""
from __future__ import annotations

from .base import CRUDBase
from ..models.domain import Usuario


class UsuarioService(CRUDBase[Usuario]):
    """Servicio CRUD base para el modelo Usuario."""

    pass


usuario_service = UsuarioService(Usuario)
