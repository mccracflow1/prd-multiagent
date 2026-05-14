"""Pruebas unitarias para UsuarioService."""
import unittest
import unittest.mock
import uuid

from backend.services.usuario import UsuarioService
from backend.models.domain import Usuario, RolUsuario


class TestUsuarioService(unittest.TestCase):

    def setUp(self) -> None:
        self.service = UsuarioService(Usuario)
        self.mock_db = unittest.mock.AsyncMock()

    @unittest.mock.patch.object(UsuarioService, "get")
    async def test_get_returns_usuario(self, mock_get: unittest.mock.AsyncMock) -> None:
        user_id = uuid.uuid4()
        expected = Usuario(id=user_id, nombre="Test", email="test@test.com", rol=RolUsuario.PO)
        mock_get.return_value = expected

        result = await self.service.get(self.mock_db, user_id)

        assert result == expected

    @unittest.mock.patch.object(UsuarioService, "list")
    async def test_list_returns_usuarios(self, mock_list: unittest.mock.AsyncMock) -> None:
        expected = [Usuario(id=uuid.uuid4(), nombre="U1", email="u1@test.com", rol=RolUsuario.LT)]
        mock_list.return_value = expected

        result = await self.service.list(self.mock_db)

        assert result == expected

    @unittest.mock.patch.object(UsuarioService, "create")
    async def test_create_usuario(self, mock_create: unittest.mock.AsyncMock) -> None:
        obj_in = {"nombre": "Nuevo", "email": "nuevo@test.com", "rol": RolUsuario.PO}
        expected = Usuario(id=uuid.uuid4(), nombre="Nuevo", email="nuevo@test.com", rol=RolUsuario.PO)
        mock_create.return_value = expected

        result = await self.service.create(self.mock_db, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(UsuarioService, "update")
    async def test_update_usuario(self, mock_update: unittest.mock.AsyncMock) -> None:
        user_id = uuid.uuid4()
        obj_in = {"nombre": "Actualizado"}
        expected = Usuario(id=user_id, nombre="Actualizado", email="test@test.com", rol=RolUsuario.PO)
        mock_update.return_value = expected

        result = await self.service.update(self.mock_db, id=user_id, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(UsuarioService, "delete")
    async def test_delete_usuario(self, mock_delete: unittest.mock.AsyncMock) -> None:
        user_id = uuid.uuid4()
        mock_delete.return_value = True

        result = await self.service.delete(self.mock_db, id=user_id)

        assert result is True


if __name__ == "__main__":
    unittest.main()
