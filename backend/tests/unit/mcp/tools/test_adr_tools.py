"""Tests for adr MCP tools."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.mcp_server.tools import adr


@pytest.fixture(autouse=True)
def _patch_serializer():
    with patch.object(adr, "_ser", side_effect=lambda x: x):
        yield


class TestAdrConsultaInicial:
    @pytest.mark.asyncio
    async def test_adr_consulta_inicial(
        self, mock_db, mock_session, mock_adr_obj, sample_proyecto_id
    ):
        with patch("backend.mcp_server.tools.adr.get_session", mock_session):
            with patch("backend.mcp_server.tools.adr.adr_service") as mock_service:
                mock_service.consulta_inicial_grafo = AsyncMock(return_value=[mock_adr_obj])
                result = await adr.adr_consulta_inicial(sample_proyecto_id)

        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_adr_consulta_inicial_empty_proyecto_id(self, mock_db, mock_session):
        result = await adr.adr_consulta_inicial("")
        assert result == []

    @pytest.mark.asyncio
    async def test_adr_consulta_inicial_whitespace_proyecto_id(self, mock_db, mock_session):
        result = await adr.adr_consulta_inicial("   ")
        assert result == []


class TestAdrConsultaPorCapa:
    @pytest.mark.asyncio
    async def test_adr_consulta_por_capa(
        self, mock_db, mock_session, mock_adr_obj, sample_proyecto_id
    ):
        with patch("backend.mcp_server.tools.adr.get_session", mock_session):
            with patch("backend.mcp_server.tools.adr.adr_service") as mock_service:
                mock_service.consulta_por_capa = AsyncMock(return_value=[mock_adr_obj])
                result = await adr.adr_consulta_por_capa(sample_proyecto_id, ["BACKEND"])

        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_adr_consulta_por_capa_empty_proyecto_id(self, mock_db, mock_session):
        result = await adr.adr_consulta_por_capa("", ["BACKEND"])
        assert result == []


class TestAdrLeer:
    @pytest.mark.asyncio
    async def test_adr_leer_encontrado(self, mock_db, mock_session, mock_adr_obj, sample_adr_id):
        with patch("backend.mcp_server.tools.adr.get_session", mock_session):
            with patch("backend.mcp_server.tools.adr.adr_service") as mock_service:
                mock_service.get = AsyncMock(return_value=mock_adr_obj)
                result = await adr.adr_leer(sample_adr_id)

        assert result == mock_adr_obj

    @pytest.mark.asyncio
    async def test_adr_leer_no_encontrado(self, mock_db, mock_session, sample_adr_id):
        with patch("backend.mcp_server.tools.adr.get_session", mock_session):
            with patch("backend.mcp_server.tools.adr.adr_service") as mock_service:
                mock_service.get = AsyncMock(return_value=None)
                result = await adr.adr_leer(sample_adr_id)

        assert result is None


class TestAdrCrear:
    @pytest.mark.asyncio
    async def test_adr_crear_decision_implementacion(
        self, mock_db, mock_session, mock_adr_obj, sample_proyecto_id
    ):
        result_mock = MagicMock()
        result_mock.scalar_one_or_none.return_value = mock_adr_obj
        mock_db.execute = AsyncMock(return_value=result_mock)
        mock_db.flush = AsyncMock()
        with patch("backend.mcp_server.tools.adr.get_session", mock_session):
            with patch("backend.mcp_server.tools.adr.check_acl_adr"):
                with patch("backend.mcp_server.tools.adr.adr_service") as mock_service:
                    mock_service.upsert = AsyncMock(return_value=mock_adr_obj)
                    result = await adr.adr_crear(
                        grafo_id="GRAFO_3",
                        titulo="Test ADR",
                        contexto="Test context",
                        decision_elegida="Test decision",
                        consecuencias="Test consequences",
                        tipo_adr="DECISION_IMPLEMENTACION",
                        alcance="PROYECTO",
                        capa="BACKEND",
                        subagente="test",
                        proyecto_id=sample_proyecto_id,
                    )

        assert result == mock_adr_obj
        mock_service.upsert.assert_called_once()

    @pytest.mark.asyncio
    async def test_adr_crear_formal_sin_alternativas_error(
        self, mock_db, mock_session, sample_proyecto_id
    ):
        with patch("backend.mcp_server.tools.adr.get_session", mock_session):
            with patch("backend.mcp_server.tools.adr.check_acl_adr"):
                with pytest.raises(ValueError, match="ADR FORMAL requiere mínimo 2 alternativas"):
                    await adr.adr_crear(
                        grafo_id="GRAFO_2",
                        titulo="Test ADR",
                        contexto="Test context",
                        decision_elegida="Test decision",
                        consecuencias="Test consequences",
                        tipo_adr="FORMAL",
                        alcance="PROYECTO",
                        capa="BACKEND",
                        subagente="test",
                        proyecto_id=sample_proyecto_id,
                    )

    @pytest.mark.asyncio
    async def test_adr_crear_formal_con_alternativas(
        self, mock_db, mock_session, mock_adr_obj, sample_proyecto_id
    ):
        result_mock = MagicMock()
        result_mock.scalar_one_or_none.return_value = mock_adr_obj
        mock_db.execute = AsyncMock(return_value=result_mock)
        mock_db.flush = AsyncMock()
        with patch("backend.mcp_server.tools.adr.get_session", mock_session):
            with patch("backend.mcp_server.tools.adr.check_acl_adr"):
                with patch("backend.mcp_server.tools.adr.adr_service") as mock_service:
                    mock_service.upsert = AsyncMock(return_value=mock_adr_obj)
                    result = await adr.adr_crear(
                        grafo_id="GRAFO_2",
                        titulo="Test ADR",
                        contexto="Test context",
                        decision_elegida="Test decision",
                        consecuencias="Test consequences",
                        tipo_adr="FORMAL",
                        alcance="PROYECTO",
                        capa="BACKEND",
                        subagente="test",
                        proyecto_id=sample_proyecto_id,
                        alternativas=[
                            {"titulo": "Alt 1", "pros": ["a"], "contras": ["b"]},
                            {"titulo": "Alt 2", "pros": ["c"], "contras": ["d"]},
                        ],
                    )

        assert result == mock_adr_obj


class TestAdrActualizarEstado:
    @pytest.mark.asyncio
    async def test_adr_actualizar_estado_exito(
        self, mock_db, mock_session, mock_adr_obj, sample_adr_id
    ):
        result_mock = MagicMock()
        result_mock.scalar_one_or_none.return_value = mock_adr_obj
        mock_db.execute = AsyncMock(return_value=result_mock)
        mock_db.flush = AsyncMock()
        with patch("backend.mcp_server.tools.adr.get_session", mock_session):
            with patch("backend.mcp_server.tools.adr.adr_service") as mock_service:
                mock_service.update = AsyncMock(return_value=mock_adr_obj)
                result = await adr.adr_actualizar_estado(
                    grafo_id="GRAFO_2", adr_id=sample_adr_id, nuevo_estado="APROBADO"
                )

        assert result == mock_adr_obj

    @pytest.mark.asyncio
    async def test_adr_actualizar_estado_grafo_no_valido(self, mock_db, mock_session, sample_adr_id):
        with pytest.raises(ValueError, match="ACL: solo GRAFO_2 puede actualizar"):
            await adr.adr_actualizar_estado(
                grafo_id="GRAFO_3", adr_id=sample_adr_id, nuevo_estado="APROBADO"
            )

    @pytest.mark.asyncio
    async def test_adr_actualizar_estado_no_encontrado(
        self, mock_db, mock_session, sample_adr_id
    ):
        result_mock = MagicMock()
        result_mock.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=result_mock)
        with patch("backend.mcp_server.tools.adr.get_session", mock_session):
            with patch("backend.mcp_server.tools.adr.adr_service") as mock_service:
                mock_service.update = AsyncMock(return_value=None)
                with pytest.raises(ValueError, match=f"ADR {sample_adr_id} no encontrado"):
                    await adr.adr_actualizar_estado(
                        grafo_id="GRAFO_2", adr_id=sample_adr_id, nuevo_estado="APROBADO"
                    )