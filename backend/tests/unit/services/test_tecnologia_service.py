"""Pruebas unitarias para TecnologiaService."""
import unittest
import unittest.mock
import uuid

from backend.services.tecnologia import TecnologiaService
from backend.models.domain import Tecnologia


class TestTecnologiaService(unittest.TestCase):

    def setUp(self) -> None:
        self.service = TecnologiaService(Tecnologia)
        self.mock_db = unittest.mock.AsyncMock()

    @unittest.mock.patch.object(TecnologiaService, "get")
    async def test_get_returns_tecnologia(self, mock_get: unittest.mock.AsyncMock) -> None:
        tech_id = uuid.uuid4()
        comp_id = uuid.uuid4()
        expected = Tecnologia(id=tech_id, componente_tecnico_id=comp_id, nombre="Python", version="3.11")
        mock_get.return_value = expected

        result = await self.service.get(self.mock_db, tech_id)

        assert result == expected

    @unittest.mock.patch.object(TecnologiaService, "list")
    async def test_list_returns_tecnologias(self, mock_list: unittest.mock.AsyncMock) -> None:
        expected = [Tecnologia(id=uuid.uuid4(), componente_tecnico_id=uuid.uuid4(), nombre="Python", version="3.11")]
        mock_list.return_value = expected

        result = await self.service.list(self.mock_db)

        assert result == expected

    @unittest.mock.patch.object(TecnologiaService, "listar_por_componente")
    async def test_listar_por_componente(self, mock_method: unittest.mock.AsyncMock) -> None:
        comp_id = uuid.uuid4()
        expected = [Tecnologia(id=uuid.uuid4(), componente_tecnico_id=comp_id, nombre="Python", version="3.11")]
        mock_method.return_value = expected

        result = await self.service.listar_por_componente(self.mock_db, componente_tecnico_id=comp_id)

        assert result == expected

    @unittest.mock.patch.object(TecnologiaService, "create")
    async def test_create_tecnologia(self, mock_create: unittest.mock.AsyncMock) -> None:
        comp_id = uuid.uuid4()
        obj_in = {"componente_tecnico_id": str(comp_id), "nombre": "Python", "version": "3.11"}
        expected = Tecnologia(id=uuid.uuid4(), componente_tecnico_id=comp_id, nombre="Python", version="3.11")
        mock_create.return_value = expected

        result = await self.service.create(self.mock_db, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(TecnologiaService, "update")
    async def test_update_tecnologia(self, mock_update: unittest.mock.AsyncMock) -> None:
        tech_id = uuid.uuid4()
        obj_in = {"version": "3.12"}
        expected = Tecnologia(id=tech_id, componente_tecnico_id=uuid.uuid4(), nombre="Python", version="3.12")
        mock_update.return_value = expected

        result = await self.service.update(self.mock_db, id=tech_id, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(TecnologiaService, "delete")
    async def test_delete_tecnologia(self, mock_delete: unittest.mock.AsyncMock) -> None:
        tech_id = uuid.uuid4()
        mock_delete.return_value = True

        result = await self.service.delete(self.mock_db, id=tech_id)

        assert result is True


if __name__ == "__main__":
    unittest.main()
