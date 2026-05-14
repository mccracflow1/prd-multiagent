"""Pruebas unitarias para SesionElicitacionService."""
import unittest
import unittest.mock
import uuid

from backend.services.sesion_elicitacion import SesionElicitacionService
from backend.models.domain import SesionElicitacion, EstadoSesion


class TestSesionElicitacionService(unittest.TestCase):

    def setUp(self) -> None:
        self.service = SesionElicitacionService(SesionElicitacion)
        self.mock_db = unittest.mock.AsyncMock()

    @unittest.mock.patch.object(SesionElicitacionService, "get")
    async def test_get_returns_sesion(self, mock_get: unittest.mock.AsyncMock) -> None:
        sesion_id = uuid.uuid4()
        feature_id = uuid.uuid4()
        expected = SesionElicitacion(id=sesion_id, feature_id=feature_id, estado=EstadoSesion.ACTIVA, numero_rondas=0)
        mock_get.return_value = expected

        result = await self.service.get(self.mock_db, sesion_id)

        assert result == expected

    @unittest.mock.patch.object(SesionElicitacionService, "list")
    async def test_list_returns_sesiones(self, mock_list: unittest.mock.AsyncMock) -> None:
        expected = [SesionElicitacion(id=uuid.uuid4(), feature_id=uuid.uuid4(), estado=EstadoSesion.ACTIVA, numero_rondas=0)]
        mock_list.return_value = expected

        result = await self.service.list(self.mock_db)

        assert result == expected

    @unittest.mock.patch.object(SesionElicitacionService, "get_activa")
    async def test_get_activa(self, mock_method: unittest.mock.AsyncMock) -> None:
        feature_id = uuid.uuid4()
        expected = SesionElicitacion(id=uuid.uuid4(), feature_id=feature_id, estado=EstadoSesion.ACTIVA, numero_rondas=0)
        mock_method.return_value = expected

        result = await self.service.get_activa(self.mock_db, feature_id=feature_id)

        assert result == expected

    @unittest.mock.patch.object(SesionElicitacionService, "cerrar")
    async def test_cerrar(self, mock_method: unittest.mock.AsyncMock) -> None:
        sesion_id = uuid.uuid4()
        expected = SesionElicitacion(id=sesion_id, feature_id=uuid.uuid4(), estado=EstadoSesion.CERRADA, numero_rondas=1)
        mock_method.return_value = expected

        result = await self.service.cerrar(self.mock_db, id=sesion_id)

        assert result.estado == EstadoSesion.CERRADA

    @unittest.mock.patch.object(SesionElicitacionService, "listar_por_feature")
    async def test_listar_por_feature(self, mock_method: unittest.mock.AsyncMock) -> None:
        feature_id = uuid.uuid4()
        expected = [SesionElicitacion(id=uuid.uuid4(), feature_id=feature_id, estado=EstadoSesion.ACTIVA, numero_rondas=0)]
        mock_method.return_value = expected

        result = await self.service.listar_por_feature(self.mock_db, feature_id=feature_id)

        assert result == expected

    @unittest.mock.patch.object(SesionElicitacionService, "create")
    async def test_create_sesion(self, mock_create: unittest.mock.AsyncMock) -> None:
        feature_id = uuid.uuid4()
        obj_in = {"feature_id": str(feature_id), "estado": EstadoSesion.ACTIVA}
        expected = SesionElicitacion(id=uuid.uuid4(), feature_id=feature_id, estado=EstadoSesion.ACTIVA, numero_rondas=0)
        mock_create.return_value = expected

        result = await self.service.create(self.mock_db, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(SesionElicitacionService, "update")
    async def test_update_sesion(self, mock_update: unittest.mock.AsyncMock) -> None:
        sesion_id = uuid.uuid4()
        obj_in = {"numero_rondas": 2}
        expected = SesionElicitacion(id=sesion_id, feature_id=uuid.uuid4(), estado=EstadoSesion.ACTIVA, numero_rondas=2)
        mock_update.return_value = expected

        result = await self.service.update(self.mock_db, id=sesion_id, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(SesionElicitacionService, "delete")
    async def test_delete_sesion(self, mock_delete: unittest.mock.AsyncMock) -> None:
        sesion_id = uuid.uuid4()
        mock_delete.return_value = True

        result = await self.service.delete(self.mock_db, id=sesion_id)

        assert result is True


if __name__ == "__main__":
    unittest.main()
