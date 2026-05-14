"""Tests for feature MCP tools."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.mcp_server.tools import feature


@pytest.fixture(autouse=True)
def _patch_serializer():
    with patch.object(feature, "_ser", side_effect=lambda x: x):
        yield


class TestFeatureLeer:
    @pytest.mark.asyncio
    async def test_feature_leer_encontrado(
        self, mock_db, mock_session, mock_feature_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.feature.get_session", mock_session):
            with patch("backend.mcp_server.tools.feature.feature_service") as mock_service:
                mock_service.get = AsyncMock(return_value=mock_feature_obj)
                result = await feature.feature_leer(sample_feature_id)

        assert result == mock_feature_obj

    @pytest.mark.asyncio
    async def test_feature_leer_no_encontrado(self, mock_db, mock_session, sample_feature_id):
        with patch("backend.mcp_server.tools.feature.get_session", mock_session):
            with patch("backend.mcp_server.tools.feature.feature_service") as mock_service:
                mock_service.get = AsyncMock(return_value=None)
                result = await feature.feature_leer(sample_feature_id)

        assert result is None


class TestFeatureListarPorProyecto:
    @pytest.mark.asyncio
    async def test_feature_listar_por_proyecto(
        self, mock_db, mock_session, mock_feature_obj, sample_proyecto_id, sample_feature_id
    ):
        mock_feature_obj.feature_padre_id = None
        with patch("backend.mcp_server.tools.feature.get_session", mock_session):
            with patch("backend.mcp_server.tools.feature.feature_service") as mock_service:
                mock_service.listar_por_proyecto = AsyncMock(return_value=[mock_feature_obj])
                result = await feature.feature_listar_por_proyecto(sample_proyecto_id)

        assert len(result) == 1
        assert result[0]["titulo_idea"] == mock_feature_obj.titulo_idea
        assert result[0]["estado_flujo_feature"] == mock_feature_obj.estado_flujo_feature.value

    @pytest.mark.asyncio
    async def test_feature_listar_por_proyecto_con_exclusion(
        self, mock_db, mock_session, mock_feature_obj, sample_proyecto_id, sample_feature_id
    ):
        mock_feature_obj.feature_padre_id = None
        with patch("backend.mcp_server.tools.feature.get_session", mock_session):
            with patch("backend.mcp_server.tools.feature.feature_service") as mock_service:
                mock_service.listar_por_proyecto = AsyncMock(return_value=[mock_feature_obj])
                result = await feature.feature_listar_por_proyecto(
                    sample_proyecto_id, excluir_feature_id=str(mock_feature_obj.id)
                )

        assert len(result) == 0

    @pytest.mark.asyncio
    async def test_feature_listar_por_proyecto_vacio(self, mock_db, mock_session, sample_proyecto_id):
        with patch("backend.mcp_server.tools.feature.get_session", mock_session):
            with patch("backend.mcp_server.tools.feature.feature_service") as mock_service:
                mock_service.listar_por_proyecto = AsyncMock(return_value=[])
                result = await feature.feature_listar_por_proyecto(sample_proyecto_id)

        assert result == []