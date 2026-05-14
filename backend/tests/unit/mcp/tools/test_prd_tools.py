"""Tests for prd MCP tools."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch

import pytest

from backend.mcp_server.tools import prd


@pytest.fixture(autouse=True)
def _patch_serializer():
    with patch.object(prd, "_ser", side_effect=lambda x: x):
        yield


class TestPrdLeer:
    @pytest.mark.asyncio
    async def test_prd_leer_exito(
        self, mock_db, mock_session, mock_prd_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.prd.get_session", mock_session):
            with patch("backend.mcp_server.tools.prd.prd_service") as mock_service:
                mock_service.listar_por_feature = AsyncMock(return_value=[mock_prd_obj])
                result = await prd.prd_leer(sample_feature_id)

        assert len(result) == 1
        assert result[0] == mock_prd_obj


class TestPrdLeerUno:
    @pytest.mark.asyncio
    async def test_prd_leer_uno_encontrado(
        self, mock_db, mock_session, mock_prd_obj, sample_prd_id
    ):
        with patch("backend.mcp_server.tools.prd.get_session", mock_session):
            with patch("backend.mcp_server.tools.prd.prd_service") as mock_service:
                mock_service.get = AsyncMock(return_value=mock_prd_obj)
                result = await prd.prd_leer_uno(sample_prd_id)

        assert result == mock_prd_obj

    @pytest.mark.asyncio
    async def test_prd_leer_uno_no_encontrado(self, mock_db, mock_session, sample_prd_id):
        with patch("backend.mcp_server.tools.prd.get_session", mock_session):
            with patch("backend.mcp_server.tools.prd.prd_service") as mock_service:
                mock_service.get = AsyncMock(return_value=None)
                result = await prd.prd_leer_uno(sample_prd_id)

        assert result is None


class TestPrdLeerPorFeature:
    @pytest.mark.asyncio
    async def test_prd_leer_por_feature_exito(
        self, mock_db, mock_session, mock_prd_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.prd.get_session", mock_session):
            with patch("backend.mcp_server.tools.prd.prd_service") as mock_service:
                mock_service.listar_por_feature = AsyncMock(return_value=[mock_prd_obj])
                result = await prd.prd_leer_por_feature(sample_feature_id)

        assert len(result) == 1


class TestPrdCrear:
    @pytest.mark.asyncio
    async def test_prd_crear_exito(
        self, mock_db, mock_session, mock_prd_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.prd.get_session", mock_session):
            with patch("backend.mcp_server.tools.prd.prd_service") as mock_service:
                mock_service.create = AsyncMock(return_value=mock_prd_obj)
                mock_service.get = AsyncMock(return_value=mock_prd_obj)
                mock_service.asociar_historias = AsyncMock()
                result = await prd.prd_crear(
                    feature_id=sample_feature_id,
                    hu_ids=[str(uuid.uuid4())],
                    contenido_markdown="# Test PRD",
                )

        assert result == mock_prd_obj

    @pytest.mark.asyncio
    async def test_prd_crear_sin_hu_ids(
        self, mock_db, mock_session, mock_prd_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.prd.get_session", mock_session):
            with patch("backend.mcp_server.tools.prd.prd_service") as mock_service:
                mock_service.create = AsyncMock(return_value=mock_prd_obj)
                mock_service.get = AsyncMock(return_value=mock_prd_obj)
                result = await prd.prd_crear(feature_id=sample_feature_id, hu_ids=[])

        assert result == mock_prd_obj


class TestPrdActualizar:
    @pytest.mark.asyncio
    async def test_prd_actualizar_exito(
        self, mock_db, mock_session, mock_prd_obj, sample_prd_id
    ):
        with patch("backend.mcp_server.tools.prd.get_session", mock_session):
            with patch("backend.mcp_server.tools.prd.prd_service") as mock_service:
                mock_service.actualizar = AsyncMock(return_value=mock_prd_obj)
                result = await prd.prd_actualizar(
                    prd_id=sample_prd_id,
                    contenido_markdown="# Updated PRD",
                )

        assert result == mock_prd_obj

    @pytest.mark.asyncio
    async def test_prd_actualizar_estado_generando(
        self, mock_db, mock_session, mock_prd_obj, sample_prd_id
    ):
        with patch("backend.mcp_server.tools.prd.get_session", mock_session):
            with patch("backend.mcp_server.tools.prd.prd_service") as mock_service:
                mock_service.actualizar = AsyncMock(return_value=mock_prd_obj)
                result = await prd.prd_actualizar(
                    prd_id=sample_prd_id,
                    estado="GENERANDO",
                )

        assert result == mock_prd_obj

    @pytest.mark.asyncio
    async def test_prd_actualizar_no_encontrado(
        self, mock_db, mock_session, sample_prd_id
    ):
        with patch("backend.mcp_server.tools.prd.get_session", mock_session):
            with patch("backend.mcp_server.tools.prd.prd_service") as mock_service:
                mock_service.actualizar = AsyncMock(return_value=None)
                mock_service.get = AsyncMock(return_value=None)
                with pytest.raises(ValueError, match=f"PRD {sample_prd_id} no encontrado"):
                    await prd.prd_actualizar(prd_id=sample_prd_id)

    @pytest.mark.asyncio
    async def test_prd_actualizar_conflictos_json(
        self, mock_db, mock_session, mock_prd_obj, sample_prd_id
    ):
        with patch("backend.mcp_server.tools.prd.get_session", mock_session):
            with patch("backend.mcp_server.tools.prd.prd_service") as mock_service:
                mock_service.actualizar = AsyncMock(return_value=mock_prd_obj)
                result = await prd.prd_actualizar(
                    prd_id=sample_prd_id,
                    conflictos_json='{"conflicto1": "detalle"}',
                )

        assert result == mock_prd_obj


class TestPrdAprobar:
    @pytest.mark.asyncio
    async def test_prd_aprobar_exito(
        self, mock_db, mock_session, mock_prd_obj, sample_prd_id
    ):
        with patch("backend.mcp_server.tools.prd.get_session", mock_session):
            with patch("backend.mcp_server.tools.prd.prd_service") as mock_service:
                mock_service.aprobar = AsyncMock(return_value=mock_prd_obj)
                result = await prd.prd_aprobar(
                    prd_id=sample_prd_id, aprobado_por=str(uuid.uuid4())
                )

        assert result == mock_prd_obj

    @pytest.mark.asyncio
    async def test_prd_aprobar_no_encontrado(self, mock_db, mock_session, sample_prd_id):
        with patch("backend.mcp_server.tools.prd.get_session", mock_session):
            with patch("backend.mcp_server.tools.prd.prd_service") as mock_service:
                mock_service.aprobar = AsyncMock(return_value=None)
                with pytest.raises(ValueError, match=f"PRD {sample_prd_id} no encontrado"):
                    await prd.prd_aprobar(prd_id=sample_prd_id, aprobado_por=str(uuid.uuid4()))


class TestPrdGuardarFeedback:
    @pytest.mark.asyncio
    async def test_prd_guardar_feedback_exito(
        self, mock_db, mock_session, mock_prd_obj, sample_prd_id
    ):
        with patch("backend.mcp_server.tools.prd.get_session", mock_session):
            with patch("backend.mcp_server.tools.prd.prd_service") as mock_service:
                mock_service.registrar_feedback = AsyncMock(return_value=mock_prd_obj)
                result = await prd.prd_guardar_feedback(
                    prd_id=sample_prd_id,
                    tipo="REVISION_PUNTUAL",
                    comentarios="Feedback test",
                )

        assert result == mock_prd_obj

    @pytest.mark.asyncio
    async def test_prd_guardar_feedback_no_encontrado(
        self, mock_db, mock_session, sample_prd_id
    ):
        with patch("backend.mcp_server.tools.prd.get_session", mock_session):
            with patch("backend.mcp_server.tools.prd.prd_service") as mock_service:
                mock_service.registrar_feedback = AsyncMock(return_value=None)
                with pytest.raises(ValueError, match=f"PRD {sample_prd_id} no encontrado"):
                    await prd.prd_guardar_feedback(
                        prd_id=sample_prd_id,
                        tipo="REVISION_PUNTUAL",
                        comentarios="test",
                    )