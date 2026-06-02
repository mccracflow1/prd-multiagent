"""Tests for diagnostico MCP tools."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.mcp_server.tools import diagnostico


@pytest.fixture(autouse=True)
def _patch_serializer():
    with patch.object(diagnostico, "_ser", side_effect=lambda x: x):
        yield


class TestDiagnosticoEscribir:
    @pytest.mark.asyncio
    async def test_diagnostico_escribir_exito(
        self, mock_db, mock_session, mock_artefacto_obj, sample_feature_id
    ):
        mock_db.flush = AsyncMock()
        with patch("backend.mcp_server.tools.diagnostico.get_session", mock_session):
            with patch("backend.mcp_server.tools.diagnostico.artefacto_service") as mock_service:
                mock_service.upsert = AsyncMock(return_value=mock_artefacto_obj)
                result = await diagnostico.diagnostico_escribir(
                    feature_id=sample_feature_id,
                    contenido={
                        "vaciosDetectados": [],
                        "supuestosImplicitos": [],
                        "contradiccionesDetectadas": [],
                        "evaluacionAlcance": {"tipo": "FEATURE", "justificacion": "test"},
                        "conflictosADR": [],
                    },
                )

        assert result == mock_artefacto_obj
        mock_service.upsert.assert_called_once()


class TestComprensionEscribir:
    @pytest.mark.asyncio
    async def test_comprension_escribir_exito(
        self, mock_db, mock_session, mock_artefacto_obj, sample_feature_id
    ):
        mock_db.flush = AsyncMock()
        with patch("backend.mcp_server.tools.diagnostico.get_session", mock_session):
            with patch("backend.mcp_server.tools.diagnostico.artefacto_service") as mock_service:
                mock_service.upsert = AsyncMock(return_value=mock_artefacto_obj)
                result = await diagnostico.comprension_escribir(
                    feature_id=sample_feature_id,
                    contenido={
                        "queSeVaAConstruir": "Test queSeVaAConstruir content",
                        "objetivoNegocio": "Test objetivoNegocio content",
                        "valorEntregado": "Test valor",
                        "alcance": "Test alcance",
                    },
                )

        assert result == mock_artefacto_obj


class TestDiagnosticoLeer:
    @pytest.mark.asyncio
    async def test_diagnostico_leer_encontrado(
        self, mock_db, mock_session, mock_artefacto_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.diagnostico.get_session", mock_session):
            with patch("backend.mcp_server.tools.diagnostico.artefacto_service") as mock_service:
                mock_service.get_ultimo_por_tipo = AsyncMock(return_value=mock_artefacto_obj)
                result = await diagnostico.diagnostico_leer(sample_feature_id)

        assert result == mock_artefacto_obj

    @pytest.mark.asyncio
    async def test_diagnostico_leer_no_encontrado(self, mock_db, mock_session, sample_feature_id):
        with patch("backend.mcp_server.tools.diagnostico.get_session", mock_session):
            with patch("backend.mcp_server.tools.diagnostico.artefacto_service") as mock_service:
                mock_service.get_ultimo_por_tipo = AsyncMock(return_value=None)
                result = await diagnostico.diagnostico_leer(sample_feature_id)

        assert result is None


class TestComprensionLeer:
    @pytest.mark.asyncio
    async def test_comprension_leer_encontrado(
        self, mock_db, mock_session, mock_artefacto_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.diagnostico.get_session", mock_session):
            with patch("backend.mcp_server.tools.diagnostico.artefacto_service") as mock_service:
                mock_service.get_ultimo_por_tipo = AsyncMock(return_value=mock_artefacto_obj)
                result = await diagnostico.comprension_leer(sample_feature_id)

        assert result == mock_artefacto_obj

    @pytest.mark.asyncio
    async def test_comprension_leer_no_encontrado(self, mock_db, mock_session, sample_feature_id):
        with patch("backend.mcp_server.tools.diagnostico.get_session", mock_session):
            with patch("backend.mcp_server.tools.diagnostico.artefacto_service") as mock_service:
                mock_service.get_ultimo_por_tipo = AsyncMock(return_value=None)
                result = await diagnostico.comprension_leer(sample_feature_id)

        assert result is None