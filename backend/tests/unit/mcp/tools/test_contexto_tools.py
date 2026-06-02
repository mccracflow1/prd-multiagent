"""Tests for contexto MCP tools."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.mcp_server.tools import contexto
from backend.models.domain import TipoArtefacto


@pytest.fixture(autouse=True)
def _patch_serializer():
    with patch.object(contexto, "_ser", side_effect=lambda x: x):
        yield


class TestContextoUpsert:
    @pytest.mark.asyncio
    async def test_contexto_upsert_exito(
        self, mock_db, mock_session, mock_artefacto_obj, sample_feature_id
    ):
        mock_db.flush = AsyncMock()
        with patch("backend.mcp_server.tools.contexto.get_session", mock_session):
            with patch("backend.mcp_server.tools.contexto.check_acl_artefacto"):
                with patch("backend.mcp_server.tools.contexto.artefacto_service") as mock_service:
                    mock_service.upsert = AsyncMock(return_value=mock_artefacto_obj)
                    result = await contexto.contexto_upsert(
                        grafo_id="GRAFO_0",
                        feature_id=sample_feature_id,
                        contenido={"grafo": "GRAFO_0", "rondaActual": 1},
                    )

        assert result == mock_artefacto_obj
        mock_service.upsert.assert_called_once()

    @pytest.mark.asyncio
    async def test_contexto_upsert_acl_denied(self, mock_db, mock_session, sample_feature_id):
        with patch("backend.mcp_server.tools.contexto.get_session", mock_session):
            with patch("backend.mcp_server.tools.contexto.check_acl_artefacto") as mock_check:
                mock_check.side_effect = ValueError("ACL error")
                with pytest.raises(ValueError):
                    await contexto.contexto_upsert(
                        grafo_id="INVALID",
                        feature_id=sample_feature_id,
                        contenido={},
                    )


class TestContextoLeer:
    @pytest.mark.asyncio
    async def test_contexto_leer_encontrado(
        self, mock_db, mock_session, mock_artefacto_obj, sample_feature_id
    ):
        mock_artefacto_obj.version = 2
        mock_artefacto_obj.tipo_artefacto = TipoArtefacto.CONTEXTO_SESION
        mock_artefacto_obj.grafo_id = "GRAFO_0"
        with patch("backend.mcp_server.tools.contexto.get_session", mock_session):
            with patch("backend.mcp_server.tools.contexto.artefacto_service") as mock_service:
                mock_service.listar_por_feature = AsyncMock(return_value=[mock_artefacto_obj])
                result = await contexto.contexto_leer(sample_feature_id, "GRAFO_0")

        assert result == mock_artefacto_obj

    @pytest.mark.asyncio
    async def test_contexto_leer_no_encontrado(self, mock_db, mock_session, sample_feature_id):
        with patch("backend.mcp_server.tools.contexto.get_session", mock_session):
            with patch("backend.mcp_server.tools.contexto.artefacto_service") as mock_service:
                mock_service.listar_por_feature = AsyncMock(return_value=[])
                result = await contexto.contexto_leer(sample_feature_id, "GRAFO_0")

        assert result is None