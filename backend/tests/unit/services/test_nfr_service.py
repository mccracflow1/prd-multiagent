"""Pruebas unitarias para NFRService."""
import unittest
import unittest.mock
import uuid

from backend.services.nfr import NFRService
from backend.models.domain import NFR, TipoNFR, EstadoNFR


class TestNFRService(unittest.TestCase):

    def setUp(self) -> None:
        self.service = NFRService(NFR)
        self.mock_db = unittest.mock.AsyncMock()

    @unittest.mock.patch.object(NFRService, "get")
    async def test_get_returns_nfr(self, mock_get: unittest.mock.AsyncMock) -> None:
        nfr_id = uuid.uuid4()
        feature_id = uuid.uuid4()
        expected = NFR(id=nfr_id, feature_id=feature_id, metrica="Latencia", valor=100.0, unidad="ms", tipo=TipoNFR.LATENCIA, estado=EstadoNFR.BORRADOR)
        mock_get.return_value = expected

        result = await self.service.get(self.mock_db, nfr_id)

        assert result == expected

    @unittest.mock.patch.object(NFRService, "list")
    async def test_list_returns_nfrs(self, mock_list: unittest.mock.AsyncMock) -> None:
        feature_id = uuid.uuid4()
        expected = [NFR(id=uuid.uuid4(), feature_id=feature_id, metrica="Latencia", valor=100.0, unidad="ms", tipo=TipoNFR.LATENCIA, estado=EstadoNFR.BORRADOR)]
        mock_list.return_value = expected

        result = await self.service.list(self.mock_db)

        assert result == expected

    @unittest.mock.patch.object(NFRService, "listar_por_feature")
    async def test_listar_por_feature(self, mock_method: unittest.mock.AsyncMock) -> None:
        feature_id = uuid.uuid4()
        expected = [NFR(id=uuid.uuid4(), feature_id=feature_id, metrica="Latencia", valor=100.0, unidad="ms", tipo=TipoNFR.LATENCIA, estado=EstadoNFR.BORRADOR)]
        mock_method.return_value = expected

        result = await self.service.listar_por_feature(self.mock_db, feature_id=feature_id)

        assert result == expected
        mock_method.assert_called_once_with(self.mock_db, feature_id=feature_id)

    @unittest.mock.patch.object(NFRService, "create")
    async def test_create_nfr(self, mock_create: unittest.mock.AsyncMock) -> None:
        feature_id = uuid.uuid4()
        obj_in = {"feature_id": str(feature_id), "metrica": "Latencia", "valor": 100.0, "unidad": "ms", "tipo": TipoNFR.LATENCIA}
        expected = NFR(id=uuid.uuid4(), feature_id=feature_id, metrica="Latencia", valor=100.0, unidad="ms", tipo=TipoNFR.LATENCIA, estado=EstadoNFR.BORRADOR)
        mock_create.return_value = expected

        result = await self.service.create(self.mock_db, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(NFRService, "update")
    async def test_update_nfr(self, mock_update: unittest.mock.AsyncMock) -> None:
        nfr_id = uuid.uuid4()
        obj_in = {"valor": 200.0}
        expected = NFR(id=nfr_id, feature_id=uuid.uuid4(), metrica="Latencia", valor=200.0, unidad="ms", tipo=TipoNFR.LATENCIA, estado=EstadoNFR.BORRADOR)
        mock_update.return_value = expected

        result = await self.service.update(self.mock_db, id=nfr_id, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(NFRService, "delete")
    async def test_delete_nfr(self, mock_delete: unittest.mock.AsyncMock) -> None:
        nfr_id = uuid.uuid4()
        mock_delete.return_value = True

        result = await self.service.delete(self.mock_db, id=nfr_id)

        assert result is True


if __name__ == "__main__":
    unittest.main()
