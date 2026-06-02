"""Pruebas unitarias para ProyectoService."""
import unittest
import unittest.mock
import uuid

from backend.services.proyecto import ProyectoService
from backend.models.domain import Proyecto


class TestProyectoService(unittest.TestCase):

    def setUp(self) -> None:
        self.service = ProyectoService(Proyecto)
        self.mock_db = unittest.mock.AsyncMock()

    @unittest.mock.patch.object(ProyectoService, "get")
    async def test_get_returns_proyecto(self, mock_get: unittest.mock.AsyncMock) -> None:
        project_id = uuid.uuid4()
        expected = Proyecto(id=project_id, nombre="Test", descripcion="Desc", propietario_id=uuid.uuid4())
        mock_get.return_value = expected

        result = await self.service.get(self.mock_db, project_id)

        assert result == expected
        mock_get.assert_called_once_with(self.mock_db, project_id)

    @unittest.mock.patch.object(ProyectoService, "list")
    async def test_list_returns_proyectos(self, mock_list: unittest.mock.AsyncMock) -> None:
        expected = [Proyecto(id=uuid.uuid4(), nombre="P1", descripcion="", propietario_id=uuid.uuid4())]
        mock_list.return_value = expected

        result = await self.service.list(self.mock_db)

        assert result == expected

    @unittest.mock.patch.object(ProyectoService, "create")
    async def test_create_proyecto(self, mock_create: unittest.mock.AsyncMock) -> None:
        obj_in = {"nombre": "Nuevo", "descripcion": "Desc", "propietario_id": str(uuid.uuid4())}
        expected = Proyecto(id=uuid.uuid4(), nombre="Nuevo", descripcion="Desc", propietario_id=uuid.uuid4())
        mock_create.return_value = expected

        result = await self.service.create(self.mock_db, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(ProyectoService, "update")
    async def test_update_proyecto(self, mock_update: unittest.mock.AsyncMock) -> None:
        project_id = uuid.uuid4()
        obj_in = {"nombre": "Actualizado"}
        expected = Proyecto(id=project_id, nombre="Actualizado", descripcion="Desc", propietario_id=uuid.uuid4())
        mock_update.return_value = expected

        result = await self.service.update(self.mock_db, id=project_id, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(ProyectoService, "delete")
    async def test_delete_proyecto(self, mock_delete: unittest.mock.AsyncMock) -> None:
        project_id = uuid.uuid4()
        mock_delete.return_value = True

        result = await self.service.delete(self.mock_db, id=project_id)

        assert result is True


if __name__ == "__main__":
    unittest.main()
