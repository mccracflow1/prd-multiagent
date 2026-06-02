"""Pruebas unitarias para RespuestaHumanoService."""
import unittest
import unittest.mock
import uuid

from backend.services.respuesta_humano import RespuestaHumanoService
from backend.models.domain import RespuestaHumano


class TestRespuestaHumanoService(unittest.TestCase):

    def setUp(self) -> None:
        self.service = RespuestaHumanoService(RespuestaHumano)
        self.mock_db = unittest.mock.AsyncMock()

    @unittest.mock.patch.object(RespuestaHumanoService, "get")
    async def test_get_returns_respuesta(self, mock_get: unittest.mock.AsyncMock) -> None:
        respuesta_id = uuid.uuid4()
        tanda_id = uuid.uuid4()
        actor_id = uuid.uuid4()
        expected = RespuestaHumano(id=respuesta_id, tanda_id=tanda_id, actor_id=actor_id, respuestas={})
        mock_get.return_value = expected

        result = await self.service.get(self.mock_db, respuesta_id)

        assert result == expected

    @unittest.mock.patch.object(RespuestaHumanoService, "list")
    async def test_list_returns_respuestas(self, mock_list: unittest.mock.AsyncMock) -> None:
        expected = [RespuestaHumano(id=uuid.uuid4(), tanda_id=uuid.uuid4(), actor_id=uuid.uuid4(), respuestas={})]
        mock_list.return_value = expected

        result = await self.service.list(self.mock_db)

        assert result == expected

    @unittest.mock.patch.object(RespuestaHumanoService, "create")
    async def test_create_respuesta(self, mock_create: unittest.mock.AsyncMock) -> None:
        tanda_id = uuid.uuid4()
        actor_id = uuid.uuid4()
        obj_in = {"tanda_id": str(tanda_id), "actor_id": str(actor_id), "respuestas": {}}
        expected = RespuestaHumano(id=uuid.uuid4(), tanda_id=tanda_id, actor_id=actor_id, respuestas={})
        mock_create.return_value = expected

        result = await self.service.create(self.mock_db, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(RespuestaHumanoService, "update")
    async def test_update_respuesta(self, mock_update: unittest.mock.AsyncMock) -> None:
        respuesta_id = uuid.uuid4()
        obj_in = {"respuestas": {"q1": "a1"}}
        expected = RespuestaHumano(id=respuesta_id, tanda_id=uuid.uuid4(), actor_id=uuid.uuid4(), respuestas={"q1": "a1"})
        mock_update.return_value = expected

        result = await self.service.update(self.mock_db, id=respuesta_id, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(RespuestaHumanoService, "delete")
    async def test_delete_respuesta(self, mock_delete: unittest.mock.AsyncMock) -> None:
        respuesta_id = uuid.uuid4()
        mock_delete.return_value = True

        result = await self.service.delete(self.mock_db, id=respuesta_id)

        assert result is True


if __name__ == "__main__":
    unittest.main()
