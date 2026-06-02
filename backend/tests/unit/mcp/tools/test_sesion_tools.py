"""Tests for sesion MCP tools."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.mcp_server.tools import sesion
from backend.models.domain import EstadoSesion


@pytest.fixture(autouse=True)
def _patch_serializer():
    with patch.object(sesion, "_ser", side_effect=lambda x: x):
        yield


class TestSesionCrear:
    @pytest.mark.asyncio
    async def test_sesion_crear_exito(
        self, mock_db, mock_session, mock_sesion_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.sesion.get_session", mock_session):
            with patch("backend.mcp_server.tools.sesion.sesion_service") as mock_service:
                mock_service.create = AsyncMock(return_value=mock_sesion_obj)
                result = await sesion.sesion_crear(sample_feature_id)

        assert result == mock_sesion_obj
        mock_service.create.assert_called_once()


class TestSesionLeer:
    @pytest.mark.asyncio
    async def test_sesion_leer_encontrado(
        self, mock_db, mock_session, mock_sesion_obj, sample_feature_id
    ):
        with patch("backend.mcp_server.tools.sesion.get_session", mock_session):
            with patch("backend.mcp_server.tools.sesion.sesion_service") as mock_service:
                mock_service.get_activa = AsyncMock(return_value=mock_sesion_obj)
                result = await sesion.sesion_leer(sample_feature_id)

        assert result == mock_sesion_obj

    @pytest.mark.asyncio
    async def test_sesion_leer_no_encontrado(self, mock_db, mock_session, sample_feature_id):
        with patch("backend.mcp_server.tools.sesion.get_session", mock_session):
            with patch("backend.mcp_server.tools.sesion.sesion_service") as mock_service:
                mock_service.get_activa = AsyncMock(return_value=None)
                result = await sesion.sesion_leer(sample_feature_id)

        assert result is None


class TestSesionAvanzarRonda:
    @pytest.mark.asyncio
    async def test_sesion_avanzar_ronda_exito(
        self, mock_db, mock_session, mock_sesion_obj, sample_sesion_id
    ):
        mock_sesion_obj.numero_rondas = 0
        with patch("backend.mcp_server.tools.sesion.get_session", mock_session):
            with patch("backend.mcp_server.tools.sesion.sesion_service") as mock_service:
                mock_service.get = AsyncMock(return_value=mock_sesion_obj)
                mock_service.update = AsyncMock(return_value=mock_sesion_obj)
                result = await sesion.sesion_avanzar_ronda(sample_sesion_id)

        assert result == mock_sesion_obj

    @pytest.mark.asyncio
    async def test_sesion_avanzar_ronda_no_encontrada(self, mock_db, mock_session, sample_sesion_id):
        with patch("backend.mcp_server.tools.sesion.get_session", mock_session):
            with patch("backend.mcp_server.tools.sesion.sesion_service") as mock_service:
                mock_service.get = AsyncMock(return_value=None)
                with pytest.raises(ValueError, match=f"Sesión {sample_sesion_id} no encontrada"):
                    await sesion.sesion_avanzar_ronda(sample_sesion_id)


class TestSesionCerrar:
    @pytest.mark.asyncio
    async def test_sesion_cerrar_exito(
        self, mock_db, mock_session, mock_sesion_obj, sample_sesion_id
    ):
        mock_sesion_obj.estado = MagicMock(value="ACTIVA")
        with patch("backend.mcp_server.tools.sesion.get_session", mock_session):
            with patch("backend.mcp_server.tools.sesion.sesion_service") as mock_service:
                mock_service.get = AsyncMock(return_value=mock_sesion_obj)
                mock_service.update = AsyncMock(return_value=mock_sesion_obj)
                result = await sesion.sesion_cerrar(sample_sesion_id)

        assert result == mock_sesion_obj

    @pytest.mark.asyncio
    async def test_sesion_cerrar_ya_cerrada(
        self, mock_db, mock_session, mock_sesion_obj, sample_sesion_id
    ):
        mock_sesion_obj.estado = EstadoSesion.CERRADA
        mock_sesion_obj.cerrada_en = datetime.now(timezone.utc)
        with patch("backend.mcp_server.tools.sesion.get_session", mock_session):
            with patch("backend.mcp_server.tools.sesion.sesion_service") as mock_service:
                mock_service.get = AsyncMock(return_value=mock_sesion_obj)
                with pytest.raises(ValueError, match="ya está cerrada"):
                    await sesion.sesion_cerrar(sample_sesion_id)


class TestSesionRegistrarCierre:
    @pytest.mark.asyncio
    async def test_sesion_registrar_cierre_exito(
        self, mock_db, mock_session, mock_sesion_obj, sample_sesion_id
    ):
        with patch("backend.mcp_server.tools.sesion.get_session", mock_session):
            with patch("backend.mcp_server.tools.sesion.sesion_service") as mock_service:
                mock_service.registrar_cierre = AsyncMock(return_value=mock_sesion_obj)
                result = await sesion.sesion_registrar_cierre(
                    sample_sesion_id, {"rondas_completadas": 3}
                )

        assert result == mock_sesion_obj

    @pytest.mark.asyncio
    async def test_sesion_registrar_cierre_no_encontrada(self, mock_db, mock_session, sample_sesion_id):
        with patch("backend.mcp_server.tools.sesion.get_session", mock_session):
            with patch("backend.mcp_server.tools.sesion.sesion_service") as mock_service:
                mock_service.registrar_cierre = AsyncMock(return_value=None)
                with pytest.raises(ValueError, match=f"Sesión {sample_sesion_id} no encontrada"):
                    await sesion.sesion_registrar_cierre(sample_sesion_id, {})


class TestTandaCrear:
    @pytest.mark.asyncio
    async def test_tanda_crear_exito(
        self, mock_db, mock_session, mock_tanda_obj, sample_sesion_id
    ):
        with patch("backend.mcp_server.tools.sesion.get_session", mock_session):
            with patch("backend.mcp_server.tools.sesion.tanda_service") as mock_service:
                mock_service.create = AsyncMock(return_value=mock_tanda_obj)
                result = await sesion.tanda_crear(
                    sesion_id=sample_sesion_id,
                    numero_ronda=1,
                    preguntas_por_worker={"worker1": [{"id": "q1", "texto": "test"}]},
                )

        assert result == mock_tanda_obj


class TestTandaLeer:
    @pytest.mark.asyncio
    async def test_tanda_leer_exito(
        self, mock_db, mock_session, mock_tanda_obj, sample_sesion_id
    ):
        with patch("backend.mcp_server.tools.sesion.get_session", mock_session):
            with patch("backend.mcp_server.tools.sesion.tanda_service") as mock_service:
                mock_service.listar_por_sesion = AsyncMock(return_value=[mock_tanda_obj])
                result = await sesion.tanda_leer(sample_sesion_id)

        assert len(result) == 1
        assert result[0] == mock_tanda_obj


class TestTandaActualizarAportes:
    @pytest.mark.asyncio
    async def test_tanda_actualizar_aportes_exito(
        self, mock_db, mock_session, mock_tanda_obj, sample_tanda_id
    ):
        with patch("backend.mcp_server.tools.sesion.get_session", mock_session):
            with patch("backend.mcp_server.tools.sesion.tanda_service") as mock_service:
                mock_service.actualizar_aportes = AsyncMock(return_value=mock_tanda_obj)
                result = await sesion.tanda_actualizar_aportes(
                    tanda_id=sample_tanda_id,
                    aportes_workers={"workers": [], "sub_critico": {}},
                )

        assert result == mock_tanda_obj

    @pytest.mark.asyncio
    async def test_tanda_actualizar_aportes_no_encontrada(self, mock_db, mock_session, sample_tanda_id):
        with patch("backend.mcp_server.tools.sesion.get_session", mock_session):
            with patch("backend.mcp_server.tools.sesion.tanda_service") as mock_service:
                mock_service.actualizar_aportes = AsyncMock(return_value=None)
                with pytest.raises(ValueError, match=f"Tanda {sample_tanda_id} no encontrada"):
                    await sesion.tanda_actualizar_aportes(
                        tanda_id=sample_tanda_id,
                        aportes_workers={},
                    )


class TestRespuestaRegistrar:
    @pytest.mark.asyncio
    async def test_respuesta_registrar_exito(
        self, mock_db, mock_session, mock_respuesta_obj, sample_tanda_id
    ):
        with patch("backend.mcp_server.tools.sesion.get_session", mock_session):
            with patch("backend.mcp_server.tools.sesion.respuesta_service") as mock_resp_service:
                with patch("backend.mcp_server.tools.sesion.tanda_service") as mock_tanda_service:
                    mock_resp_service.create = AsyncMock(return_value=mock_respuesta_obj)
                    mock_tanda_service.marcar_respondida = AsyncMock()
                    result = await sesion.respuesta_registrar(
                        tanda_id=sample_tanda_id,
                        actor_id=str(uuid.uuid4()),
                        respuestas={"q1": "answer1"},
                    )

        assert result == mock_respuesta_obj
        mock_tanda_service.marcar_respondida.assert_called_once()


class TestRespuestaLeer:
    @pytest.mark.asyncio
    async def test_respuesta_leer_encontrada(
        self, mock_db, mock_session, mock_respuesta_obj, sample_tanda_id
    ):
        with patch("backend.mcp_server.tools.sesion.get_session", mock_session):
            with patch("backend.mcp_server.tools.sesion.respuesta_service") as mock_service:
                mock_service.list = AsyncMock(return_value=[mock_respuesta_obj])
                result = await sesion.respuesta_leer(sample_tanda_id)

        assert result == mock_respuesta_obj

    @pytest.mark.asyncio
    async def test_respuesta_leer_no_encontrada(self, mock_db, mock_session, sample_tanda_id):
        with patch("backend.mcp_server.tools.sesion.get_session", mock_session):
            with patch("backend.mcp_server.tools.sesion.respuesta_service") as mock_service:
                mock_service.list = AsyncMock(return_value=[])
                result = await sesion.respuesta_leer(sample_tanda_id)

        assert result is None