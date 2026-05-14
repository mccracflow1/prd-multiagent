"""Pruebas unitarias para CriterioGherkinService."""
import unittest
import unittest.mock
import uuid

from backend.services.criterio_gherkin import CriterioGherkinService
from backend.models.domain import CriterioGherkin, EscenarioGherkin


class TestCriterioGherkinService(unittest.TestCase):

    def setUp(self) -> None:
        self.service = CriterioGherkinService(CriterioGherkin)
        self.mock_db = unittest.mock.AsyncMock()

    @unittest.mock.patch.object(CriterioGherkinService, "get")
    async def test_get_returns_criterio(self, mock_get: unittest.mock.AsyncMock) -> None:
        criterio_id = uuid.uuid4()
        hu_id = uuid.uuid4()
        expected = CriterioGherkin(id=criterio_id, hu_id=hu_id, escenario=EscenarioGherkin.EXITOSO, dado="Dado que", cuando="Cuando", entonces="Entonces")
        mock_get.return_value = expected

        result = await self.service.get(self.mock_db, criterio_id)

        assert result == expected

    @unittest.mock.patch.object(CriterioGherkinService, "list")
    async def test_list_returns_criterios(self, mock_list: unittest.mock.AsyncMock) -> None:
        expected = [CriterioGherkin(id=uuid.uuid4(), hu_id=uuid.uuid4(), escenario=EscenarioGherkin.EXITOSO, dado="Dado que", cuando="Cuando", entonces="Entonces")]
        mock_list.return_value = expected

        result = await self.service.list(self.mock_db)

        assert result == expected

    @unittest.mock.patch.object(CriterioGherkinService, "listar_por_hu")
    async def test_listar_por_hu(self, mock_method: unittest.mock.AsyncMock) -> None:
        hu_id = uuid.uuid4()
        expected = [CriterioGherkin(id=uuid.uuid4(), hu_id=hu_id, escenario=EscenarioGherkin.EXITOSO, dado="Dado que", cuando="Cuando", entonces="Entonces")]
        mock_method.return_value = expected

        result = await self.service.listar_por_hu(self.mock_db, hu_id=hu_id)

        assert result == expected

    @unittest.mock.patch.object(CriterioGherkinService, "create")
    async def test_create_criterio(self, mock_create: unittest.mock.AsyncMock) -> None:
        hu_id = uuid.uuid4()
        obj_in = {"hu_id": str(hu_id), "escenario": EscenarioGherkin.EXITOSO, "dado": "Dado que", "cuando": "Cuando", "entonces": "Entonces"}
        expected = CriterioGherkin(id=uuid.uuid4(), hu_id=hu_id, escenario=EscenarioGherkin.EXITOSO, dado="Dado que", cuando="Cuando", entonces="Entonces")
        mock_create.return_value = expected

        result = await self.service.create(self.mock_db, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(CriterioGherkinService, "update")
    async def test_update_criterio(self, mock_update: unittest.mock.AsyncMock) -> None:
        criterio_id = uuid.uuid4()
        obj_in = {"entonces": "Entonces actualizado"}
        expected = CriterioGherkin(id=criterio_id, hu_id=uuid.uuid4(), escenario=EscenarioGherkin.EXITOSO, dado="Dado que", cuando="Cuando", entonces="Entonces actualizado")
        mock_update.return_value = expected

        result = await self.service.update(self.mock_db, id=criterio_id, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(CriterioGherkinService, "delete")
    async def test_delete_criterio(self, mock_delete: unittest.mock.AsyncMock) -> None:
        criterio_id = uuid.uuid4()
        mock_delete.return_value = True

        result = await self.service.delete(self.mock_db, id=criterio_id)

        assert result is True


if __name__ == "__main__":
    unittest.main()
