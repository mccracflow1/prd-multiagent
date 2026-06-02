import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.services.plan_desarrollo import PlanDesarrolloService, plan_service, ESTADO_BORRADOR
from backend.models.domain import PlanDesarrollo, EstadoPlan


@pytest.fixture
def mock_db():
    return AsyncMock()


@pytest.fixture
def service():
    return PlanDesarrolloService(PlanDesarrollo)


class TestGetPorFeature:
    async def test_get_por_feature_encontrado(self, service, mock_db):
        feature_id = uuid.uuid4()
        plan_mock = MagicMock(spec=PlanDesarrollo)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = plan_mock
        mock_db.execute.return_value = mock_result

        result = await service.get_por_feature(mock_db, feature_id=feature_id)

        assert result == plan_mock

    async def test_get_por_feature_no_encontrado(self, service, mock_db):
        feature_id = uuid.uuid4()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        result = await service.get_por_feature(mock_db, feature_id=feature_id)

        assert result is None


class TestUpsert:
    async def test_upsert_inserta_nuevo(self, service, mock_db):
        feature_id = uuid.uuid4()
        componentes = {"componentes": ["a", "b"]}
        total_hus = 10

        plan_id = uuid.uuid4()

        with patch.object(service, "get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = MagicMock(spec=PlanDesarrollo)

            mock_result = MagicMock()
            mock_result.scalar_one.return_value = plan_id
            mock_db.execute.return_value = mock_result

            mock_db.refresh = AsyncMock()

            result = await service.upsert(
                mock_db,
                feature_id=feature_id,
                componentes_desarrollo=componentes,
                total_hus_estimadas=total_hus,
            )

            assert mock_db.execute.called
            # Verifica que el plan retornado viene del get() posterior al execute
            assert result is mock_get.return_value

    async def test_upsert_on_conflict_update(self, service, mock_db):
        feature_id = uuid.uuid4()
        componentes = {"componentes": ["nuevo"]}
        total_hus = 5

        plan_id = uuid.uuid4()

        with patch.object(service, "get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = MagicMock(spec=PlanDesarrollo)

            mock_result = MagicMock()
            mock_result.scalar_one.return_value = plan_id
            mock_db.execute.return_value = mock_result

            mock_db.refresh = AsyncMock()

            result = await service.upsert(
                mock_db,
                feature_id=feature_id,
                componentes_desarrollo=componentes,
                total_hus_estimadas=total_hus,
            )

            assert mock_db.execute.called


class TestAprobar:
    async def test_aprobar_con_aprobado_por(self, service, mock_db):
        plan_id = uuid.uuid4()
        aprobado_por = uuid.uuid4()

        plan_mock = MagicMock(spec=PlanDesarrollo)
        plan_mock.estado = None

        with patch.object(service, "get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = plan_mock

            mock_db.refresh = AsyncMock()

            result = await service.aprobar(mock_db, id=plan_id, aprobado_por=aprobado_por)

            assert result == plan_mock
            assert plan_mock.aprobado_por == aprobado_por
            mock_db.refresh.assert_called()

    async def test_aprobar_sin_aprobado_por(self, service, mock_db):
        plan_id = uuid.uuid4()

        plan_mock = MagicMock(spec=PlanDesarrollo)
        plan_mock.estado = None

        with patch.object(service, "get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = plan_mock

            mock_db.refresh = AsyncMock()

            result = await service.aprobar(mock_db, id=plan_id, aprobado_por=None)

            assert result == plan_mock

    async def test_aprobar_no_encontrado(self, service, mock_db):
        plan_id = uuid.uuid4()

        with patch.object(service, "get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = None

            result = await service.aprobar(mock_db, id=plan_id)

            assert result is None
            assert mock_db.flush.call_count == 0


class TestEstadoBorradorConstante:
    def test_estado_borrador_exports(self):
        assert ESTADO_BORRADOR == EstadoPlan.BORRADOR