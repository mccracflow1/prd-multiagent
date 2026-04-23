from .base import CRUDBase
from ..models.domain import RespuestaHumano


class RespuestaHumanoService(CRUDBase[RespuestaHumano]):
    pass


respuesta_service = RespuestaHumanoService(RespuestaHumano)
