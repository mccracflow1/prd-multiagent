import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.services.prd import PRDService, prd_service
from backend.models.domain import PRD, EstadoPRD, EstadoFeedback


@pytest.fixture
def mock_db():
    return AsyncMock()


@pytest.fixture
def service():
    return PRDService(PRD)


@pytest.fixture
def sample_prd_id():
    return uuid.uuid4()


class TestCreate:
    async def test_create_con_id(self, service, mock_db):
        prd_id = uuid.uuid4()
        obj_in = {"id": prd_id, "feature_id": uuid.uuid4(), "contenido": {}}

        with patch.object(service, "get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = MagicMock(spec=PRD)

            mock_result = MagicMock()
            mock_result.scalar_one.return_value = prd_id
            mock_db.execute.return_value = mock_result

            result = await service.create(mock_db, obj_in=obj_in)

            assert mock_db.execute.called
            mock_get.assert_called_once_with(mock_db, prd_id)

    async def test_create_sin_id_genera_uuid(self, service, mock_db):
        obj_in = {"feature_id": uuid.uuid4(), "contenido": {}}

        with patch.object(service, "get", new_callable=AsyncMock) as mock_get:
            generated_id = uuid.uuid4()
            mock_get.return_value = MagicMock(spec=PRD)

            mock_result = MagicMock()
            mock_result.scalar_one.return_value = generated_id
            mock_db.execute.return_value = mock_result

            result = await service.create(mock_db, obj_in=obj_in)

            # Verifica que execute fue llamado (INSERT) y luego get() con el id retornado
            assert mock_db.execute.called
            mock_get.assert_called_once_with(mock_db, generated_id)


class TestActualizar:
    async def test_actualizar_con_datos(self, service, mock_db, sample_prd_id):
        obj_in = {"contenido": {"texto": "nuevo"}}

        with patch.object(service, "get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = MagicMock(spec=PRD)

            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = sample_prd_id
            mock_db.execute.return_value = mock_result

            result = await service.actualizar(mock_db, id=sample_prd_id, obj_in=obj_in)

            assert mock_db.execute.called
            mock_get.assert_called()

    async def test_actualizar_dict_vacio(self, service, mock_db, sample_prd_id):
        existing_prd = MagicMock(spec=PRD)
        with patch.object(service, "get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = existing_prd

            result = await service.actualizar(mock_db, id=sample_prd_id, obj_in={})

            assert mock_db.execute.call_count == 0
            mock_get.assert_called_once_with(mock_db, sample_prd_id)
            assert result == existing_prd

    async def test_actualizar_no_encontrado(self, service, mock_db, sample_prd_id):
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        result = await service.actualizar(
            mock_db, id=sample_prd_id, obj_in={"contenido": {}}
        )

        assert result is None


class TestAprobar:
    async def test_aprobar_encontrado(self, service, mock_db, sample_prd_id):
        aprobado_por = uuid.uuid4()
        updated_prd = MagicMock(spec=PRD)

        with patch.object(service, "get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = updated_prd

            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = sample_prd_id
            mock_db.execute.return_value = mock_result

            result = await service.aprobar(mock_db, id=sample_prd_id, aprobado_por=aprobado_por)

            assert result == updated_prd
            mock_get.assert_called()

    async def test_aprobar_no_encontrado(self, service, mock_db, sample_prd_id):
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        result = await service.aprobar(
            mock_db, id=sample_prd_id, aprobado_por=uuid.uuid4()
        )

        assert result is None


class TestRegistrarFeedback:
    async def test_registrar_feedback_revision_puntual(self, service, mock_db, sample_prd_id):
        tipo = EstadoFeedback.REVISION_PUNTUAL
        comentarios = "Revisar sección 2"
        updated_prd = MagicMock(spec=PRD)

        with patch.object(service, "get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = updated_prd

            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = sample_prd_id
            mock_db.execute.return_value = mock_result

            result = await service.registrar_feedback(
                mock_db, id=sample_prd_id, tipo=tipo, comentarios=comentarios
            )

            assert result == updated_prd

    async def test_registrar_feedback_reconstruir(self, service, mock_db, sample_prd_id):
        tipo = EstadoFeedback.RECONSTRUIR
        comentarios = "Replantear enfoque"
        updated_prd = MagicMock(spec=PRD)

        with patch.object(service, "get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = updated_prd

            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = sample_prd_id
            mock_db.execute.return_value = mock_result

            result = await service.registrar_feedback(
                mock_db, id=sample_prd_id, tipo=tipo, comentarios=comentarios
            )

            assert result == updated_prd

    async def test_registrar_feedback_no_encontrado(self, service, mock_db, sample_prd_id):
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        result = await service.registrar_feedback(
            mock_db,
            id=sample_prd_id,
            tipo=EstadoFeedback.REVISION_PUNTUAL,
            comentarios="test",
        )

        assert result is None


class TestFetchIdOrNone:
    async def test_fetch_id_encontrado(self, service, mock_db, sample_prd_id):
        """_fetch_id_or_none retorna el id cuando la fila existe."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_prd_id
        mock_db.execute.return_value = mock_result

        result = await service._fetch_id_or_none(mock_db, id=sample_prd_id)

        assert result == sample_prd_id

    async def test_fetch_id_no_encontrado(self, service, mock_db, sample_prd_id):
        """_fetch_id_or_none retorna None cuando la fila no existe."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        result = await service._fetch_id_or_none(mock_db, id=sample_prd_id)

        assert result is None


class TestListarPorFeature:
    async def test_listar_por_feature_retorna_lista(self, service, mock_db):
        """listar_por_feature retorna PRDs de una feature."""
        feature_id = uuid.uuid4()
        prd_mock = MagicMock(spec=PRD)

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [prd_mock]
        mock_db.execute.return_value = mock_result

        result = await service.listar_por_feature(mock_db, feature_id=feature_id)

        assert result == [prd_mock]
        mock_db.execute.assert_called_once()

    async def test_listar_por_feature_vacia(self, service, mock_db):
        """listar_por_feature retorna vacío cuando no hay PRDs."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db.execute.return_value = mock_result

        result = await service.listar_por_feature(mock_db, feature_id=uuid.uuid4())

        assert result == []


class TestAsociarHistorias:
    async def test_asociar_historias(self, service, mock_db, sample_prd_id):
        hu_ids = [uuid.uuid4(), uuid.uuid4()]

        mock_db.execute = AsyncMock()
        mock_db.flush = AsyncMock()

        await service.asociar_historias(mock_db, prd_id=sample_prd_id, hu_ids=hu_ids)

        assert mock_db.execute.call_count == 2
        mock_db.flush.assert_called_once()