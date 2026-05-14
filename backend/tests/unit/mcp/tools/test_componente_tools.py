"""Tests for componente MCP tools."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch

import pytest

from backend.mcp_server.tools import componente


@pytest.fixture(autouse=True)
def _patch_serializer():
    with patch.object(componente, "_ser", side_effect=lambda x: x):
        yield


class TestComponenteCrear:
    @pytest.mark.asyncio
    async def test_componente_crear_exito(
        self, mock_db, mock_session, mock_componente_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.componente.get_session", mock_session):
            with patch("backend.mcp_server.tools.componente.componente_service") as mock_comp_service:
                with patch("backend.mcp_server.tools.componente.tecnologia_service") as mock_tec_service:
                    mock_comp_service.create = AsyncMock(return_value=mock_componente_obj)
                    mock_comp_service.get = AsyncMock(return_value=mock_componente_obj)
                    mock_tec_service.create = AsyncMock()
                    result = await componente.componente_crear(
                        feature_id=sample_feature_id,
                        nombre="Test Component",
                        responsabilidad="Test responsibility",
                        tecnologias=[{"nombre": "Python", "version": "3.11"}],
                    )

        assert result == mock_componente_obj


class TestComponenteLeer:
    @pytest.mark.asyncio
    async def test_componente_leer_exito(
        self, mock_db, mock_session, mock_componente_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.componente.get_session", mock_session):
            with patch("backend.mcp_server.tools.componente.componente_service") as mock_service:
                mock_service.listar_por_feature = AsyncMock(return_value=[mock_componente_obj])
                result = await componente.componente_leer(sample_feature_id)

        assert len(result) == 1
        assert result[0] == mock_componente_obj


class TestTecnologiaLeer:
    @pytest.mark.asyncio
    async def test_tecnologia_leer_exito(
        self, mock_db, mock_session, mock_tecnologia_obj, sample_componente_id
    ):
        with patch("backend.mcp_server.tools.componente.get_session", mock_session):
            with patch("backend.mcp_server.tools.componente.tecnologia_service") as mock_service:
                mock_service.listar_por_componente = AsyncMock(return_value=[mock_tecnologia_obj])
                result = await componente.tecnologia_leer(sample_componente_id)

        assert len(result) == 1
        assert result[0] == mock_tecnologia_obj


class TestNfrCrear:
    @pytest.mark.asyncio
    async def test_nfr_crear_exito(
        self, mock_db, mock_session, mock_nfr_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.componente.get_session", mock_session):
            with patch("backend.mcp_server.tools.componente.nfr_service") as mock_service:
                mock_service.create = AsyncMock(return_value=mock_nfr_obj)
                result = await componente.nfr_crear(
                    feature_id=sample_feature_id,
                    metrica="p95_latency",
                    valor=200.0,
                    unidad="ms",
                    tipo="LATENCIA",
                )

        assert result == mock_nfr_obj


class TestNfrLeer:
    @pytest.mark.asyncio
    async def test_nfr_leer_exito(
        self, mock_db, mock_session, mock_nfr_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.componente.get_session", mock_session):
            with patch("backend.mcp_server.tools.componente.nfr_service") as mock_service:
                mock_service.listar_por_feature = AsyncMock(return_value=[mock_nfr_obj])
                result = await componente.nfr_leer(sample_feature_id)

        assert len(result) == 1
        assert result[0] == mock_nfr_obj


class TestNfrActualizarEstado:
    @pytest.mark.asyncio
    async def test_nfr_actualizar_estado_exito(
        self, mock_db, mock_session, mock_nfr_obj, sample_nfr_id
    ):
        with patch("backend.mcp_server.tools.componente.get_session", mock_session):
            with patch("backend.mcp_server.tools.componente.nfr_service") as mock_service:
                mock_service.update = AsyncMock(return_value=mock_nfr_obj)
                result = await componente.nfr_actualizar_estado(
                    nfr_id=sample_nfr_id, estado="CONFIRMADO"
                )

        assert result == mock_nfr_obj

    @pytest.mark.asyncio
    async def test_nfr_actualizar_estado_no_encontrado(
        self, mock_db, mock_session, sample_nfr_id
    ):
        with patch("backend.mcp_server.tools.componente.get_session", mock_session):
            with patch("backend.mcp_server.tools.componente.nfr_service") as mock_service:
                mock_service.update = AsyncMock(return_value=None)
                with pytest.raises(ValueError, match=f"NFR {sample_nfr_id} no encontrado"):
                    await componente.nfr_actualizar_estado(
                        nfr_id=sample_nfr_id, estado="CONFIRMADO"
                    )