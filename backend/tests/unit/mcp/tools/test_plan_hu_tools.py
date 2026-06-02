"""Tests for plan_hu MCP tools."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.mcp_server.tools import plan_hu


@pytest.fixture(autouse=True)
def _patch_serializer():
    with patch.object(plan_hu, "_ser", side_effect=lambda x: x):
        yield


class TestPlanCrear:
    @pytest.mark.asyncio
    async def test_plan_crear_exito(
        self, mock_db, mock_session, mock_plan_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.plan_hu.get_session", mock_session):
            with patch("backend.mcp_server.tools.plan_hu.plan_service") as mock_service:
                mock_service.upsert = AsyncMock(return_value=mock_plan_obj)
                result = await plan_hu.plan_crear(
                    feature_id=sample_feature_id,
                    componentes_desarrollo={"objetivos": [], "componentes": []},
                    total_hus_estimadas=5,
                )

        assert result == mock_plan_obj


class TestPlanLeer:
    @pytest.mark.asyncio
    async def test_plan_leer_encontrado(
        self, mock_db, mock_session, mock_plan_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.plan_hu.get_session", mock_session):
            with patch("backend.mcp_server.tools.plan_hu.plan_service") as mock_service:
                mock_service.get_por_feature = AsyncMock(return_value=mock_plan_obj)
                result = await plan_hu.plan_leer(sample_feature_id)

        assert result == mock_plan_obj

    @pytest.mark.asyncio
    async def test_plan_leer_no_encontrado(self, mock_db, mock_session, sample_feature_id):
        with patch("backend.mcp_server.tools.plan_hu.get_session", mock_session):
            with patch("backend.mcp_server.tools.plan_hu.plan_service") as mock_service:
                mock_service.get_por_feature = AsyncMock(return_value=None)
                result = await plan_hu.plan_leer(sample_feature_id)

        assert result is None


class TestPlanAprobar:
    @pytest.mark.asyncio
    async def test_plan_aprobar_exito(
        self, mock_db, mock_session, mock_plan_obj, sample_plan_id
    ):
        with patch("backend.mcp_server.tools.plan_hu.get_session", mock_session):
            with patch("backend.mcp_server.tools.plan_hu.plan_service") as mock_service:
                mock_service.aprobar = AsyncMock(return_value=mock_plan_obj)
                result = await plan_hu.plan_aprobar(
                    plan_id=sample_plan_id, aprobado_por=str(uuid.uuid4())
                )

        assert result == mock_plan_obj

    @pytest.mark.asyncio
    async def test_plan_aprobar_no_encontrado(self, mock_db, mock_session, sample_plan_id):
        with patch("backend.mcp_server.tools.plan_hu.get_session", mock_session):
            with patch("backend.mcp_server.tools.plan_hu.plan_service") as mock_service:
                mock_service.aprobar = AsyncMock(return_value=None)
                with pytest.raises(ValueError, match=f"Plan {sample_plan_id} no encontrado"):
                    await plan_hu.plan_aprobar(plan_id=sample_plan_id)


class TestHuCrearBatch:
    @pytest.mark.asyncio
    async def test_hu_crear_batch_exito(
        self, mock_db, mock_session, mock_hu_obj, sample_plan_id
    ):
        mock_hu_obj.criterios = []
        with patch("backend.mcp_server.tools.plan_hu.get_session", mock_session):
            with patch("backend.mcp_server.tools.plan_hu.historia_service") as mock_hist_service:
                with patch("backend.mcp_server.tools.plan_hu.criterio_service") as mock_crit_service:
                    mock_hist_service.create = AsyncMock(return_value=mock_hu_obj)
                    mock_hist_service.get = AsyncMock(return_value=mock_hu_obj)
                    mock_crit_service.create = AsyncMock()
                    result = await plan_hu.hu_crear_batch(
                        plan_desarrollo_id=sample_plan_id,
                        historias=[{
                            "titulo": "Test HU",
                            "descripcion": "Test desc",
                            "worker_responsable": "worker1",
                            "componente_desarrollo": "comp1",
                            "criterios": [
                                {"escenario": "EXITOSO", "dado": "given", "cuando": "when", "entonces": "then"},
                                {"escenario": "ERROR", "dado": "given", "cuando": "when", "entonces": "then"},
                                {"escenario": "REGLA_NEGOCIO", "dado": "given", "cuando": "when", "entonces": "then"},
                            ],
                        }],
                    )

        assert len(result) == 1


class TestHuLeer:
    @pytest.mark.asyncio
    async def test_hu_leer_por_plan(
        self, mock_db, mock_session, mock_hu_obj, sample_plan_id
    ):
        with patch("backend.mcp_server.tools.plan_hu.get_session", mock_session):
            with patch("backend.mcp_server.tools.plan_hu.historia_service") as mock_service:
                mock_service.listar_por_plan = AsyncMock(return_value=[mock_hu_obj])
                result = await plan_hu.hu_leer(plan_desarrollo_id=sample_plan_id)

        assert len(result) == 1
        assert result[0] == mock_hu_obj

    @pytest.mark.asyncio
    async def test_hu_leer_por_ids(
        self, mock_db, mock_session, mock_hu_obj, sample_hu_id
    ):
        with patch("backend.mcp_server.tools.plan_hu.get_session", mock_session):
            with patch("backend.mcp_server.tools.plan_hu.historia_service") as mock_service:
                mock_service.get = AsyncMock(return_value=mock_hu_obj)
                result = await plan_hu.hu_leer(hu_ids=[sample_hu_id])

        assert len(result) == 1
        assert result[0] == mock_hu_obj

    @pytest.mark.asyncio
    async def test_hu_leer_sin_parametros_error(self, mock_db, mock_session):
        with patch("backend.mcp_server.tools.plan_hu.get_session", mock_session):
            with pytest.raises(ValueError, match="no ambos vacíos"):
                await plan_hu.hu_leer()


class TestHuActualizar:
    @pytest.mark.asyncio
    async def test_hu_actualizar_exito(
        self, mock_db, mock_session, mock_hu_obj, sample_hu_id
    ):
        mock_hu_obj.criterios = []
        with patch("backend.mcp_server.tools.plan_hu.get_session", mock_session):
            with patch("backend.mcp_server.tools.plan_hu.historia_service") as mock_hist_service:
                with patch("backend.mcp_server.tools.plan_hu.criterio_service") as mock_crit_service:
                    mock_hist_service.update = AsyncMock(return_value=mock_hu_obj)
                    mock_hist_service.get = AsyncMock(return_value=mock_hu_obj)
                    mock_crit_service.listar_por_hu = AsyncMock(return_value=[])
                    mock_crit_service.create = AsyncMock()
                    result = await plan_hu.hu_actualizar(
                        hu_id=sample_hu_id,
                        titulo="Updated HU",
                        estado="EN_ITERACION",
                    )

        assert result == mock_hu_obj

    @pytest.mark.asyncio
    async def test_hu_actualizar_no_encontrada(
        self, mock_db, mock_session, sample_hu_id
    ):
        with patch("backend.mcp_server.tools.plan_hu.get_session", mock_session):
            with patch("backend.mcp_server.tools.plan_hu.historia_service") as mock_service:
                mock_service.update = AsyncMock(return_value=None)
                with pytest.raises(ValueError, match=f"Historia {sample_hu_id} no encontrada"):
                    await plan_hu.hu_actualizar(hu_id=sample_hu_id, titulo="test")


class TestHuMarcarConPrd:
    @pytest.mark.asyncio
    async def test_hu_marcar_con_prd_exito(
        self, mock_db, mock_session, sample_hu_id
    ):
        with patch("backend.mcp_server.tools.plan_hu.get_session", mock_session):
            with patch("backend.mcp_server.tools.plan_hu.historia_service") as mock_service:
                mock_service.marcar_con_prd = AsyncMock(return_value=1)
                result = await plan_hu.hu_marcar_con_prd(hu_ids=[sample_hu_id])

        assert result == [sample_hu_id]


class TestHuLimpiarPlan:
    @pytest.mark.asyncio
    async def test_hu_limpiar_plan_exito(
        self, mock_db, mock_session, sample_plan_id
    ):
        with patch("backend.mcp_server.tools.plan_hu.get_session", mock_session):
            with patch("backend.mcp_server.tools.plan_hu.historia_service") as mock_service:
                mock_service.delete_por_plan = AsyncMock(return_value=5)
                result = await plan_hu.hu_limpiar_plan(sample_plan_id)

        assert result["plan_desarrollo_id"] == sample_plan_id
        assert result["eliminadas"] == 5


class TestCriterioLeer:
    @pytest.mark.asyncio
    async def test_criterio_leer_exito(
        self, mock_db, mock_session, sample_hu_id
    ):
        mock_criterio = MagicMock()
        mock_criterio.id = uuid.uuid4()
        with patch("backend.mcp_server.tools.plan_hu.get_session", mock_session):
            with patch("backend.mcp_server.tools.plan_hu.criterio_service") as mock_service:
                mock_service.listar_por_hu = AsyncMock(return_value=[mock_criterio])
                result = await plan_hu.criterio_leer(sample_hu_id)

        assert len(result) == 1