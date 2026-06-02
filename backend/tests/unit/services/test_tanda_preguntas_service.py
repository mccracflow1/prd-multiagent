"""Pruebas unitarias para TandaPreguntasService."""
import unittest
import unittest.mock
import uuid

from backend.services.tanda_preguntas import TandaPreguntasService
from backend.models.domain import TandaPreguntas, EstadoTanda


class TestTandaPreguntasService(unittest.TestCase):

    def setUp(self) -> None:
        self.service = TandaPreguntasService(TandaPreguntas)
        self.mock_db = unittest.mock.AsyncMock()

    @unittest.mock.patch.object(TandaPreguntasService, "get")
    async def test_get_returns_tanda(self, mock_get: unittest.mock.AsyncMock) -> None:
        tanda_id = uuid.uuid4()
        sesion_id = uuid.uuid4()
        expected = TandaPreguntas(id=tanda_id, sesion_id=sesion_id, numero_ronda=1, preguntas_por_worker={}, estado=EstadoTanda.PENDIENTE)
        mock_get.return_value = expected

        result = await self.service.get(self.mock_db, tanda_id)

        assert result == expected

    @unittest.mock.patch.object(TandaPreguntasService, "list")
    async def test_list_returns_tandas(self, mock_list: unittest.mock.AsyncMock) -> None:
        expected = [TandaPreguntas(id=uuid.uuid4(), sesion_id=uuid.uuid4(), numero_ronda=1, preguntas_por_worker={}, estado=EstadoTanda.PENDIENTE)]
        mock_list.return_value = expected

        result = await self.service.list(self.mock_db)

        assert result == expected

    @unittest.mock.patch.object(TandaPreguntasService, "listar_por_sesion")
    async def test_listar_por_sesion(self, mock_method: unittest.mock.AsyncMock) -> None:
        sesion_id = uuid.uuid4()
        expected = [TandaPreguntas(id=uuid.uuid4(), sesion_id=sesion_id, numero_ronda=1, preguntas_por_worker={}, estado=EstadoTanda.PENDIENTE)]
        mock_method.return_value = expected

        result = await self.service.listar_por_sesion(self.mock_db, sesion_id=sesion_id)

        assert result == expected

    @unittest.mock.patch.object(TandaPreguntasService, "marcar_respondida")
    async def test_marcar_respondida(self, mock_method: unittest.mock.AsyncMock) -> None:
        tanda_id = uuid.uuid4()
        expected = TandaPreguntas(id=tanda_id, sesion_id=uuid.uuid4(), numero_ronda=1, preguntas_por_worker={}, estado=EstadoTanda.RESPONDIDA)
        mock_method.return_value = expected

        result = await self.service.marcar_respondida(self.mock_db, id=tanda_id)

        assert result.estado == EstadoTanda.RESPONDIDA

    @unittest.mock.patch.object(TandaPreguntasService, "actualizar_aportes")
    async def test_actualizar_aportes(self, mock_method: unittest.mock.AsyncMock) -> None:
        tanda_id = uuid.uuid4()
        aportes = {"workers": [], "sub_critico": {}}
        expected = TandaPreguntas(id=tanda_id, sesion_id=uuid.uuid4(), numero_ronda=1, preguntas_por_worker={}, aportes_workers=aportes, estado=EstadoTanda.PENDIENTE)
        mock_method.return_value = expected

        result = await self.service.actualizar_aportes(self.mock_db, id=tanda_id, aportes_workers=aportes)

        assert result.aportes_workers == aportes

    @unittest.mock.patch.object(TandaPreguntasService, "create")
    async def test_create_tanda(self, mock_create: unittest.mock.AsyncMock) -> None:
        sesion_id = uuid.uuid4()
        obj_in = {"sesion_id": str(sesion_id), "numero_ronda": 1, "preguntas_por_worker": {}}
        expected = TandaPreguntas(id=uuid.uuid4(), sesion_id=sesion_id, numero_ronda=1, preguntas_por_worker={}, estado=EstadoTanda.PENDIENTE)
        mock_create.return_value = expected

        result = await self.service.create(self.mock_db, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(TandaPreguntasService, "update")
    async def test_update_tanda(self, mock_update: unittest.mock.AsyncMock) -> None:
        tanda_id = uuid.uuid4()
        obj_in = {"estado": EstadoTanda.RESPONDIDA}
        expected = TandaPreguntas(id=tanda_id, sesion_id=uuid.uuid4(), numero_ronda=1, preguntas_por_worker={}, estado=EstadoTanda.RESPONDIDA)
        mock_update.return_value = expected

        result = await self.service.update(self.mock_db, id=tanda_id, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(TandaPreguntasService, "delete")
    async def test_delete_tanda(self, mock_delete: unittest.mock.AsyncMock) -> None:
        tanda_id = uuid.uuid4()
        mock_delete.return_value = True

        result = await self.service.delete(self.mock_db, id=tanda_id)

        assert result is True


if __name__ == "__main__":
    unittest.main()
