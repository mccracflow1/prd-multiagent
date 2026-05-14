"""Tests for gi MCP tools."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.mcp_server.tools import gi


@pytest.fixture(autouse=True)
def _patch_serializer():
    with patch.object(gi, "_ser", side_effect=lambda x: x):
        yield


class TestGiLeer:
    @pytest.mark.asyncio
    async def test_gi_leer_encontrado(
        self, mock_db, mock_session, mock_artefacto_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.gi.get_session", mock_session):
            with patch("backend.mcp_server.tools.gi.artefacto_service") as mock_service:
                mock_service.get_ultimo_por_tipo = AsyncMock(return_value=mock_artefacto_obj)
                result = await gi.gi_leer(sample_feature_id, tipo="GI_FINAL")

        assert result == mock_artefacto_obj

    @pytest.mark.asyncio
    async def test_gi_leer_no_encontrado(self, mock_db, mock_session, sample_feature_id):
        with patch("backend.mcp_server.tools.gi.get_session", mock_session):
            with patch("backend.mcp_server.tools.gi.artefacto_service") as mock_service:
                mock_service.get_ultimo_por_tipo = AsyncMock(return_value=None)
                result = await gi.gi_leer(sample_feature_id)

        assert result is None

    @pytest.mark.asyncio
    async def test_gi_leer_gi_borrador(self, mock_db, mock_session, mock_artefacto_obj, sample_feature_id):
        with patch("backend.mcp_server.tools.gi.get_session", mock_session):
            with patch("backend.mcp_server.tools.gi.artefacto_service") as mock_service:
                mock_service.get_ultimo_por_tipo = AsyncMock(return_value=mock_artefacto_obj)
                result = await gi.gi_leer(sample_feature_id, tipo="GI_BORRADOR")

        assert result == mock_artefacto_obj


class TestGiEscribir:
    @pytest.mark.asyncio
    async def test_gi_escribir_gi_final(
        self, mock_db, mock_session, mock_artefacto_obj, sample_feature_id
    ):
        mock_db.flush = AsyncMock()
        with patch("backend.mcp_server.tools.gi.get_session", mock_session):
            with patch("backend.mcp_server.tools.gi.check_acl_artefacto"):
                with patch("backend.mcp_server.tools.gi.artefacto_service") as mock_service:
                    mock_service.upsert = AsyncMock(return_value=mock_artefacto_obj)
                    result = await gi.gi_escribir(
                        grafo_id="GRAFO_2",
                        feature_id=sample_feature_id,
                        tipo="GI_FINAL",
                        contenido={"descripcionFuncional": "test"},
                    )

        assert result == mock_artefacto_obj
        mock_service.upsert.assert_called_once()

    @pytest.mark.asyncio
    async def test_gi_escribir_gi_borrador(
        self, mock_db, mock_session, mock_artefacto_obj, sample_feature_id
    ):
        mock_db.flush = AsyncMock()
        with patch("backend.mcp_server.tools.gi.get_session", mock_session):
            with patch("backend.mcp_server.tools.gi.check_acl_artefacto"):
                with patch("backend.mcp_server.tools.gi.artefacto_service") as mock_service:
                    mock_service.upsert = AsyncMock(return_value=mock_artefacto_obj)
                    result = await gi.gi_escribir(
                        grafo_id="GRAFO_1",
                        feature_id=sample_feature_id,
                        tipo="GI_BORRADOR",
                        contenido={"test": "content"},
                    )

        assert result == mock_artefacto_obj

    @pytest.mark.asyncio
    async def test_gi_escribir_acl_denied(self, mock_db, mock_session, sample_feature_id):
        with patch("backend.mcp_server.tools.gi.get_session", mock_session):
            with patch("backend.mcp_server.tools.gi.check_acl_artefacto") as mock_check:
                mock_check.side_effect = ValueError("ACL error")
                with pytest.raises(ValueError, match="ACL error"):
                    await gi.gi_escribir(
                        grafo_id="GRAFO_0",
                        feature_id=sample_feature_id,
                        tipo="GI_FINAL",
                        contenido={},
                    )