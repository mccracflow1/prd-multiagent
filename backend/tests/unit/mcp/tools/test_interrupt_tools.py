"""Tests for interrupt MCP tools."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch

import pytest

from backend.mcp_server.tools import interrupt


@pytest.fixture(autouse=True)
def _patch_serializer():
    with patch.object(interrupt, "_ser", side_effect=lambda x: x):
        yield


class TestInterruptCrear:
    @pytest.mark.asyncio
    async def test_interrupt_crear_exito(
        self, mock_db, mock_session, mock_interrupt_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.interrupt.get_session", mock_session):
            with patch("backend.mcp_server.tools.interrupt.check_acl_interrupt"):
                with patch("backend.mcp_server.tools.interrupt.interrupt_service") as mock_service:
                    mock_service.create = AsyncMock(return_value=mock_interrupt_obj)
                    result = await interrupt.interrupt_crear(
                        grafo_id="GRAFO_0",
                        feature_id=sample_feature_id,
                        tipo="DIAGNOSTICO_REVISION",
                        thread_id=sample_feature_id,
                        payload={"test": "payload"},
                    )

        assert result == mock_interrupt_obj
        mock_service.create.assert_called_once()

    @pytest.mark.asyncio
    async def test_interrupt_crear_acl_denied(self, mock_db, mock_session, sample_feature_id):
        with patch("backend.mcp_server.tools.interrupt.get_session", mock_session):
            with patch("backend.mcp_server.tools.interrupt.check_acl_interrupt") as mock_check:
                mock_check.side_effect = ValueError("ACL error")
                with pytest.raises(ValueError, match="ACL error"):
                    await interrupt.interrupt_crear(
                        grafo_id="INVALID",
                        feature_id=sample_feature_id,
                        tipo="DIAGNOSTICO_REVISION",
                        thread_id=sample_feature_id,
                        payload={},
                    )


class TestInterruptLeerActivo:
    @pytest.mark.asyncio
    async def test_interrupt_leer_activo_por_thread(
        self, mock_db, mock_session, mock_interrupt_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.interrupt.get_session", mock_session):
            with patch("backend.mcp_server.tools.interrupt.interrupt_service") as mock_service:
                mock_service.get_activo_por_thread = AsyncMock(return_value=mock_interrupt_obj)
                result = await interrupt.interrupt_leer_activo(thread_id=sample_feature_id)

        assert result == mock_interrupt_obj

    @pytest.mark.asyncio
    async def test_interrupt_leer_activo_por_feature(
        self, mock_db, mock_session, mock_interrupt_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.interrupt.get_session", mock_session):
            with patch("backend.mcp_server.tools.interrupt.interrupt_service") as mock_service:
                mock_service.get_activo = AsyncMock(return_value=mock_interrupt_obj)
                result = await interrupt.interrupt_leer_activo(feature_id=sample_feature_id)

        assert result == mock_interrupt_obj

    @pytest.mark.asyncio
    async def test_interrupt_leer_activo_no_encontrado(self, mock_db, mock_session, sample_feature_id):
        with patch("backend.mcp_server.tools.interrupt.get_session", mock_session):
            with patch("backend.mcp_server.tools.interrupt.interrupt_service") as mock_service:
                mock_service.get_activo = AsyncMock(return_value=None)
                result = await interrupt.interrupt_leer_activo(feature_id=sample_feature_id)

        assert result is None

    @pytest.mark.asyncio
    async def test_interrupt_leer_activo_sin_parametros(self, mock_db, mock_session):
        result = await interrupt.interrupt_leer_activo()
        assert result is None

    @pytest.mark.asyncio
    async def test_interrupt_leer_activo_por_grafo(
        self, mock_db, mock_session, mock_interrupt_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.interrupt.get_session", mock_session):
            with patch("backend.mcp_server.tools.interrupt.interrupt_service") as mock_service:
                mock_service.get_activo = AsyncMock(return_value=mock_interrupt_obj)
                result = await interrupt.interrupt_leer_activo(
                    feature_id=sample_feature_id, grafo_id="GRAFO_0"
                )

        assert result == mock_interrupt_obj