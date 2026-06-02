"""Pruebas unitarias para ComponenteTecnicoService."""
import unittest
import unittest.mock
import uuid

from backend.services.componente_tecnico import ComponenteTecnicoService
from backend.models.domain import ComponenteTecnico


class TestComponenteTecnicoService(unittest.TestCase):

    def setUp(self) -> None:
        self.service = ComponenteTecnicoService(ComponenteTecnico)
        self.mock_db = unittest.mock.AsyncMock()

    @unittest.mock.patch.object(ComponenteTecnicoService, "get")
    async def test_get_returns_componente(self, mock_get: unittest.mock.AsyncMock) -> None:
        comp_id = uuid.uuid4()
        feature_id = uuid.uuid4()
        expected = ComponenteTecnico(id=comp_id, feature_id=feature_id, nombre="API", responsabilidad="Expose data")
        mock_get.return_value = expected

        result = await self.service.get(self.mock_db, comp_id)

        assert result == expected

    @unittest.mock.patch.object(ComponenteTecnicoService, "list")
    async def test_list_returns_componentes(self, mock_list: unittest.mock.AsyncMock) -> None:
        expected = [ComponenteTecnico(id=uuid.uuid4(), feature_id=uuid.uuid4(), nombre="API", responsabilidad="Expose data")]
        mock_list.return_value = expected

        result = await self.service.list(self.mock_db)

        assert result == expected

    @unittest.mock.patch.object(ComponenteTecnicoService, "listar_por_feature")
    async def test_listar_por_feature(self, mock_method: unittest.mock.AsyncMock) -> None:
        feature_id = uuid.uuid4()
        expected = [ComponenteTecnico(id=uuid.uuid4(), feature_id=feature_id, nombre="API", responsabilidad="Expose data")]
        mock_method.return_value = expected

        result = await self.service.listar_por_feature(self.mock_db, feature_id=feature_id)

        assert result == expected

    @unittest.mock.patch.object(ComponenteTecnicoService, "create")
    async def test_create_componente(self, mock_create: unittest.mock.AsyncMock) -> None:
        feature_id = uuid.uuid4()
        obj_in = {"feature_id": str(feature_id), "nombre": "API", "responsabilidad": "Expose data"}
        expected = ComponenteTecnico(id=uuid.uuid4(), feature_id=feature_id, nombre="API", responsabilidad="Expose data")
        mock_create.return_value = expected

        result = await self.service.create(self.mock_db, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(ComponenteTecnicoService, "update")
    async def test_update_componente(self, mock_update: unittest.mock.AsyncMock) -> None:
        comp_id = uuid.uuid4()
        obj_in = {"responsabilidad": "Updated responsibility"}
        expected = ComponenteTecnico(id=comp_id, feature_id=uuid.uuid4(), nombre="API", responsabilidad="Updated responsibility")
        mock_update.return_value = expected

        result = await self.service.update(self.mock_db, id=comp_id, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(ComponenteTecnicoService, "delete")
    async def test_delete_componente(self, mock_delete: unittest.mock.AsyncMock) -> None:
        comp_id = uuid.uuid4()
        mock_delete.return_value = True

        result = await self.service.delete(self.mock_db, id=comp_id)

        assert result is True


if __name__ == "__main__":
    unittest.main()
