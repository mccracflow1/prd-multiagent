import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.services.historia_usuario import HistoriaUsuarioService, historia_service
from backend.models.domain import HistoriaUsuario, EstadoHU


@pytest.fixture
def mock_db():
    db = MagicMock()
    db.execute = AsyncMock()
    db.flush = AsyncMock()
    db.refresh = AsyncMock()
    return db


@pytest.fixture
def service():
    return HistoriaUsuarioService(HistoriaUsuario)


class TestGet:
    @pytest.mark.asyncio
    async def test_get_con_criterios_precargados(self, service, mock_db) -> None:
        """get ejecuta query y retorna HU (selectinload se compila internamente)."""
        hu_id = uuid.uuid4()
        hu_mock = MagicMock(spec=HistoriaUsuario)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = hu_mock
        mock_db.execute.return_value = mock_result

        result = await service.get(mock_db, hu_id)

        assert result is hu_mock
        mock_db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_no_encontrado(self, service, mock_db) -> None:
        """get retorna None cuando HU no existe."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        result = await service.get(mock_db, uuid.uuid4())

        assert result is None


class TestListarPorPlan:
    @pytest.mark.asyncio
    async def test_listar_por_plan_ordenado(self, service, mock_db) -> None:
        """listar_por_plan retorna HUs ejecutando query correctamente."""
        plan_id = uuid.uuid4()
        hu_mock = MagicMock(spec=HistoriaUsuario)

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [hu_mock]
        mock_db.execute.return_value = mock_result

        result = await service.listar_por_plan(mock_db, plan_desarrollo_id=plan_id)

        assert len(result) == 1
        mock_db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_listar_por_plan_vacia(self, service, mock_db) -> None:
        """listar_por_plan retorna vacío cuando no hay HUs."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db.execute.return_value = mock_result

        result = await service.listar_por_plan(mock_db, plan_desarrollo_id=uuid.uuid4())

        assert result == []


class TestContarNoAprobadas:
    @pytest.mark.asyncio
    async def test_contar_no_aprobadas(self, service, mock_db) -> None:
        """contar_no_aprobadas retorna el conteo correcto."""
        plan_id = uuid.uuid4()

        mock_result = MagicMock()
        mock_result.scalar_one.return_value = 5
        mock_db.execute.return_value = mock_result

        result = await service.contar_no_aprobadas(mock_db, plan_desarrollo_id=plan_id)

        assert result == 5

    @pytest.mark.asyncio
    async def test_contar_no_aprobadas_cero(self, service, mock_db) -> None:
        """contar_no_aprobadas retorna 0 cuando todas aprobadas."""
        mock_result = MagicMock()
        mock_result.scalar_one.return_value = 0
        mock_db.execute.return_value = mock_result

        result = await service.contar_no_aprobadas(mock_db, plan_desarrollo_id=uuid.uuid4())

        assert result == 0


class TestMarcarConPRD:
    @pytest.mark.asyncio
    async def test_marcar_con_prd(self, service, mock_db) -> None:
        """marcar_con_prd actualiza todas las HUs y retorna el conteo."""
        hu_ids = [uuid.uuid4(), uuid.uuid4()]
        hu_mock = MagicMock(spec=HistoriaUsuario)

        with patch.object(service, "get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = hu_mock

            result = await service.marcar_con_prd(mock_db, hu_ids=hu_ids)

            assert result == 2
            assert mock_get.call_count == 2
            mock_db.flush.assert_called_once()

    @pytest.mark.asyncio
    async def test_marcar_con_prd_hu_no_encontrada(self, service, mock_db) -> None:
        """marcar_con_prd ignora HUs que no existen."""
        hu_ids = [uuid.uuid4()]

        with patch.object(service, "get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = None  # no existe

            result = await service.marcar_con_prd(mock_db, hu_ids=hu_ids)

            assert result == 0

    @pytest.mark.asyncio
    async def test_marcar_con_prd_lista_vacia(self, service, mock_db) -> None:
        """marcar_con_prd con lista vacía retorna 0."""
        result = await service.marcar_con_prd(mock_db, hu_ids=[])
        assert result == 0


class TestDeletePorPlan:
    @pytest.mark.asyncio
    async def test_delete_por_plan(self, service, mock_db) -> None:
        """delete_por_plan retorna el conteo de HUs eliminadas."""
        plan_id = uuid.uuid4()

        mock_result = MagicMock()
        mock_result.all.return_value = [MagicMock(), MagicMock()]
        mock_db.execute.return_value = mock_result

        result = await service.delete_por_plan(mock_db, plan_desarrollo_id=plan_id)

        assert result == 2

    @pytest.mark.asyncio
    async def test_delete_por_plan_vacio(self, service, mock_db) -> None:
        """delete_por_plan retorna 0 cuando no hay HUs."""
        mock_result = MagicMock()
        mock_result.all.return_value = []
        mock_db.execute.return_value = mock_result

        result = await service.delete_por_plan(mock_db, plan_desarrollo_id=uuid.uuid4())

        assert result == 0


class TestSingleton:
    def test_historia_service_is_instance(self) -> None:
        """historia_service es instancia de HistoriaUsuarioService."""
        assert isinstance(historia_service, HistoriaUsuarioService)
