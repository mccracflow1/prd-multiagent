from .base import CRUDBase
from ..models.domain import Proyecto


class ProyectoService(CRUDBase[Proyecto]):
    pass


proyecto_service = ProyectoService(Proyecto)
