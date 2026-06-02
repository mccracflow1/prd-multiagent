"""Servicio CRUD para Respuestas Humanas."""
from __future__ import annotations

from .base import CRUDBase
from ..models.domain import RespuestaHumano


class RespuestaHumanoService(CRUDBase[RespuestaHumano]):
    """Servicio CRUD base para el modelo RespuestaHumano."""

    pass


respuesta_service = RespuestaHumanoService(RespuestaHumano)
