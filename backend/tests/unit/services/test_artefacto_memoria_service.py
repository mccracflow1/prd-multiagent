"""Tests unitarios para ArtefactoMemoriaService."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.models.domain import ArtefactoMemoriaAgente, TipoArtefacto
from backend.services.artefacto_memoria import ArtefactoMemoriaService, artefacto_service

_TIPO_TEST = TipoArtefacto.CONTEXTO_SESION


def _make_db():
    db = MagicMock()
    db.execute = AsyncMock()
    db.flush = AsyncMock()
    db.refresh = AsyncMock()
    db.add = MagicMock()
    return db


def _scalar_result(value):
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = value
    return mock_result


def _scalars_result(items: list):
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = items
    return mock_result


@pytest.fixture
def service():
    return ArtefactoMemoriaService(ArtefactoMemoriaAgente)


# ─────────────────────────────────────────────────────────────────────────────
# listar_por_feature
# ─────────────────────────────────────────────────────────────────────────────


class TestListarPorFeature:
    @pytest.mark.asyncio
    async def test_listar_por_feature_retorna_lista(self, service) -> None:
        """listar_por_feature ejecuta query y retorna lista."""
        feature_id = uuid.uuid4()
        mock_db = _make_db()
        mock_db.execute.return_value = _scalars_result([MagicMock(spec=ArtefactoMemoriaAgente)])

        result = await service.listar_por_feature(mock_db, feature_id=feature_id)

        assert len(result) == 1
        mock_db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_listar_por_feature_vacia(self, service) -> None:
        """listar_por_feature retorna lista vacía cuando no hay artefactos."""
        mock_db = _make_db()
        mock_db.execute.return_value = _scalars_result([])

        result = await service.listar_por_feature(mock_db, feature_id=uuid.uuid4())

        assert result == []


# ─────────────────────────────────────────────────────────────────────────────
# listar_versiones
# ─────────────────────────────────────────────────────────────────────────────


class TestListarVersiones:
    @pytest.mark.asyncio
    async def test_listar_versiones_retorna_lista_ordenada(self, service) -> None:
        """listar_versiones retorna artefactos correctamente."""
        feature_id = uuid.uuid4()
        mock_db = _make_db()
        mock_db.execute.return_value = _scalars_result([MagicMock(spec=ArtefactoMemoriaAgente)])

        result = await service.listar_versiones(mock_db, feature_id=feature_id, tipo=_TIPO_TEST)

        assert len(result) == 1
        mock_db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_listar_versiones_vacia(self, service) -> None:
        """listar_versiones retorna vacío cuando no hay versiones."""
        mock_db = _make_db()
        mock_db.execute.return_value = _scalars_result([])

        result = await service.listar_versiones(mock_db, feature_id=uuid.uuid4(), tipo=_TIPO_TEST)

        assert result == []


# ─────────────────────────────────────────────────────────────────────────────
# get_ultimo_por_tipo
# ─────────────────────────────────────────────────────────────────────────────


class TestGetUltimoPorTipo:
    @pytest.mark.asyncio
    async def test_get_ultimo_por_tipo_encontrado(self, service) -> None:
        """get_ultimo_por_tipo retorna el artefacto cuando existe."""
        feature_id = uuid.uuid4()
        mock_db = _make_db()
        mock_artefacto = MagicMock(spec=ArtefactoMemoriaAgente)
        mock_db.execute.return_value = _scalar_result(mock_artefacto)

        result = await service.get_ultimo_por_tipo(mock_db, feature_id=feature_id, tipo=_TIPO_TEST)

        assert result is mock_artefacto

    @pytest.mark.asyncio
    async def test_get_ultimo_por_tipo_no_encontrado(self, service) -> None:
        """get_ultimo_por_tipo retorna None cuando no existe."""
        mock_db = _make_db()
        mock_db.execute.return_value = _scalar_result(None)

        result = await service.get_ultimo_por_tipo(mock_db, feature_id=uuid.uuid4(), tipo=_TIPO_TEST)

        assert result is None


# ─────────────────────────────────────────────────────────────────────────────
# _calcular_siguiente_version
# ─────────────────────────────────────────────────────────────────────────────


class TestCalcularSiguienteVersion:
    def test_primera_version_cuando_no_hay_existente(self, service) -> None:
        """Sin existente devuelve versión 1."""
        result = service._calcular_siguiente_version(None)
        assert result == 1

    def test_incrementa_version_del_existente(self, service) -> None:
        """Con existente version=3 devuelve 4."""
        existente = MagicMock(spec=ArtefactoMemoriaAgente)
        existente.version = 3
        result = service._calcular_siguiente_version(existente)
        assert result == 4

    def test_incrementa_version_1(self, service) -> None:
        """Con existente version=1 devuelve 2."""
        existente = MagicMock(spec=ArtefactoMemoriaAgente)
        existente.version = 1
        result = service._calcular_siguiente_version(existente)
        assert result == 2


# ─────────────────────────────────────────────────────────────────────────────
# upsert
# ─────────────────────────────────────────────────────────────────────────────


class TestUpsert:
    @pytest.mark.asyncio
    async def test_upsert_primera_version(self, service) -> None:
        """upsert con version=None crea artefacto con version=1."""
        feature_id = uuid.uuid4()
        grafo_id = "grafo-123"
        tipo = _TIPO_TEST
        contenido = {"datos": "test"}

        mock_db = _make_db()
        mock_db.execute.return_value = _scalar_result(None)  # no existe version previa

        with patch.object(service, "create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = MagicMock(spec=ArtefactoMemoriaAgente)

            await service.upsert(
                mock_db,
                feature_id=feature_id,
                grafo_id=grafo_id,
                tipo_artefacto=tipo,
                contenido=contenido,
            )

            mock_create.assert_called_once()
            call_kwargs = mock_create.call_args[1]
            assert call_kwargs["obj_in"]["version"] == 1

    @pytest.mark.asyncio
    async def test_upsert_incrementa_version(self, service) -> None:
        """upsert con version=3 existente crea nueva con version=4."""
        feature_id = uuid.uuid4()
        grafo_id = "grafo-123"
        tipo = _TIPO_TEST
        contenido = {"datos": "test"}

        existente = MagicMock(spec=ArtefactoMemoriaAgente)
        existente.version = 3

        mock_db = _make_db()
        mock_db.execute.return_value = _scalar_result(existente)

        with patch.object(service, "create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = MagicMock(spec=ArtefactoMemoriaAgente)

            await service.upsert(
                mock_db,
                feature_id=feature_id,
                grafo_id=grafo_id,
                tipo_artefacto=tipo,
                contenido=contenido,
            )

            mock_create.assert_called_once()
            call_kwargs = mock_create.call_args[1]
            assert call_kwargs["obj_in"]["version"] == 4

    @pytest.mark.asyncio
    async def test_upsert_pasa_contenido_correcto(self, service) -> None:
        """upsert pasa feature_id, grafo_id, tipo_artefacto y contenido a create."""
        feature_id = uuid.uuid4()
        grafo_id = "g0"
        tipo = _TIPO_TEST
        contenido = {"clave": "valor"}

        mock_db = _make_db()
        mock_db.execute.return_value = _scalar_result(None)

        with patch.object(service, "create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = MagicMock(spec=ArtefactoMemoriaAgente)

            await service.upsert(
                mock_db,
                feature_id=feature_id,
                grafo_id=grafo_id,
                tipo_artefacto=tipo,
                contenido=contenido,
            )

            call_kwargs = mock_create.call_args[1]["obj_in"]
            assert call_kwargs["feature_id"] == feature_id
            assert call_kwargs["grafo_id"] == grafo_id
            assert call_kwargs["tipo_artefacto"] == tipo
            assert call_kwargs["contenido"] == contenido


# ─────────────────────────────────────────────────────────────────────────────
# singleton
# ─────────────────────────────────────────────────────────────────────────────


class TestSingleton:
    def test_artefacto_service_is_instance(self) -> None:
        """artefacto_service es una instancia de ArtefactoMemoriaService."""
        assert isinstance(artefacto_service, ArtefactoMemoriaService)
