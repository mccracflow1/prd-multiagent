from .base import CRUDBase
from ..models.domain import Usuario


class UsuarioService(CRUDBase[Usuario]):
    pass


usuario_service = UsuarioService(Usuario)
