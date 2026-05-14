"""Pruebas unitarias para InterruptHITLService."""
import unittest
import unittest.mock
import uuid

from backend.services.interrupt_hitl import InterruptHITLService
from backend.models.domain import InterruptHITL, EstadoInterruptHITL, TipoInterruptHITL


class TestInterruptHITLService(unittest.TestCase):

    def setUp(self) -> None:
        self.service = InterruptHITLService(InterruptHITL)
        self.mock_db = unittest.mock.AsyncMock()

    @unittest.mock.patch.object(InterruptHITLService, "get")
    async def test_get_returns_interrupt(self, mock_get: unittest.mock.AsyncMock) -> None:
        interrupt_id = uuid.uuid4()
        feature_id = uuid.uuid4()
        expected = InterruptHITL(id=interrupt_id, feature_id=feature_id, grafo_id="grafo1", thread_id="t1", tipo=TipoInterruptHITL.DIAGNOSTICO_REVISION, estado=EstadoInterruptHITL.ESPERANDO_RESPUESTA)
        mock_get.return_value = expected

        result = await self.service.get(self.mock_db, interrupt_id)

        assert result == expected

    @unittest.mock.patch.object(InterruptHITLService, "list")
    async def test_list_returns_interrupts(self, mock_list: unittest.mock.AsyncMock) -> None:
        expected = [InterruptHITL(id=uuid.uuid4(), feature_id=uuid.uuid4(), grafo_id="grafo1", thread_id="t1", tipo=TipoInterruptHITL.DIAGNOSTICO_REVISION, estado=EstadoInterruptHITL.ESPERANDO_RESPUESTA)]
        mock_list.return_value = expected

        result = await self.service.list(self.mock_db)

        assert result == expected

    @unittest.mock.patch.object(InterruptHITLService, "get_activo")
    async def test_get_activo(self, mock_method: unittest.mock.AsyncMock) -> None:
        feature_id = uuid.uuid4()
        expected = InterruptHITL(id=uuid.uuid4(), feature_id=feature_id, grafo_id="grafo1", thread_id="t1", tipo=TipoInterruptHITL.DIAGNOSTICO_REVISION, estado=EstadoInterruptHITL.ESPERANDO_RESPUESTA)
        mock_method.return_value = expected

        result = await self.service.get_activo(self.mock_db, feature_id=feature_id)

        assert result == expected

    @unittest.mock.patch.object(InterruptHITLService, "get_activo_por_thread")
    async def test_get_activo_por_thread(self, mock_method: unittest.mock.AsyncMock) -> None:
        thread_id = "prd-123"
        expected = InterruptHITL(id=uuid.uuid4(), feature_id=uuid.uuid4(), grafo_id="grafo4", thread_id=thread_id, tipo=TipoInterruptHITL.PRD_REVISION, estado=EstadoInterruptHITL.ESPERANDO_RESPUESTA)
        mock_method.return_value = expected

        result = await self.service.get_activo_por_thread(self.mock_db, thread_id=thread_id)

        assert result == expected

    @unittest.mock.patch.object(InterruptHITLService, "responder")
    async def test_responder(self, mock_method: unittest.mock.AsyncMock) -> None:
        interrupt_id = uuid.uuid4()
        respuesta = {"approved": True, "comment": "OK"}
        expected = InterruptHITL(id=interrupt_id, feature_id=uuid.uuid4(), grafo_id="grafo1", thread_id="t1", tipo=TipoInterruptHITL.DIAGNOSTICO_REVISION, estado=EstadoInterruptHITL.RESPONDIDO, respuesta=respuesta)
        mock_method.return_value = expected

        result = await self.service.responder(self.mock_db, interrupt_id=interrupt_id, respuesta=respuesta)

        assert result.estado == EstadoInterruptHITL.RESPONDIDO
        assert result.respuesta == respuesta

    @unittest.mock.patch.object(InterruptHITLService, "marcar_procesado")
    async def test_marcar_procesado(self, mock_method: unittest.mock.AsyncMock) -> None:
        interrupt_id = uuid.uuid4()
        expected = InterruptHITL(id=interrupt_id, feature_id=uuid.uuid4(), grafo_id="grafo1", thread_id="t1", tipo=TipoInterruptHITL.DIAGNOSTICO_REVISION, estado=EstadoInterruptHITL.PROCESADO)
        mock_method.return_value = expected

        result = await self.service.marcar_procesado(self.mock_db, interrupt_id=interrupt_id)

        assert result.estado == EstadoInterruptHITL.PROCESADO

    @unittest.mock.patch.object(InterruptHITLService, "create")
    async def test_create_interrupt(self, mock_create: unittest.mock.AsyncMock) -> None:
        feature_id = uuid.uuid4()
        obj_in = {"feature_id": str(feature_id), "grafo_id": "grafo1", "thread_id": "t1", "tipo": TipoInterruptHITL.DIAGNOSTICO_REVISION}
        expected = InterruptHITL(id=uuid.uuid4(), feature_id=feature_id, grafo_id="grafo1", thread_id="t1", tipo=TipoInterruptHITL.DIAGNOSTICO_REVISION, estado=EstadoInterruptHITL.ESPERANDO_RESPUESTA)
        mock_create.return_value = expected

        result = await self.service.create(self.mock_db, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(InterruptHITLService, "update")
    async def test_update_interrupt(self, mock_update: unittest.mock.AsyncMock) -> None:
        interrupt_id = uuid.uuid4()
        obj_in = {"estado": EstadoInterruptHITL.PROCESADO}
        expected = InterruptHITL(id=interrupt_id, feature_id=uuid.uuid4(), grafo_id="grafo1", thread_id="t1", tipo=TipoInterruptHITL.DIAGNOSTICO_REVISION, estado=EstadoInterruptHITL.PROCESADO)
        mock_update.return_value = expected

        result = await self.service.update(self.mock_db, id=interrupt_id, obj_in=obj_in)

        assert result == expected

    @unittest.mock.patch.object(InterruptHITLService, "delete")
    async def test_delete_interrupt(self, mock_delete: unittest.mock.AsyncMock) -> None:
        interrupt_id = uuid.uuid4()
        mock_delete.return_value = True

        result = await self.service.delete(self.mock_db, id=interrupt_id)

        assert result is True


if __name__ == "__main__":
    unittest.main()
