"""Unit tests for backend.mcp_server.tools.feature."""
from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

import pytest

from backend.models.domain import EstadoFlujoFeature


def _make_session_ctx(db_mock):
    @asynccontextmanager
    async def _ctx():
        yield db_mock
    return _ctx


def _feature_obj(fid=None, padre_id=None):
    obj = MagicMock()
    obj.id = fid or uuid.uuid4()
    obj.titulo_idea = "Feature title"
    obj.descripcion_idea = "Description"
    obj.estado_flujo_feature = EstadoFlujoFeature.BORRADOR
    obj.feature_padre_id = padre_id
    return obj


# ─── feature_leer ────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_feature_leer_returns_none_when_not_found(mocker):
    from backend.mcp_server.tools.feature import feature_leer

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.feature.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.feature.feature_service.get", new=AsyncMock(return_value=None))
    mocker.patch("backend.mcp_server.tools.feature._ser", return_value=None)

    result = await feature_leer(feature_id=str(uuid.uuid4()))
    assert result is None


@pytest.mark.asyncio
async def test_feature_leer_returns_serialized(mocker):
    from backend.mcp_server.tools.feature import feature_leer

    db = AsyncMock()
    f = _feature_obj()
    mocker.patch("backend.mcp_server.tools.feature.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.feature.feature_service.get", new=AsyncMock(return_value=f))
    mocker.patch("backend.mcp_server.tools.feature._ser", return_value={"id": str(f.id)})

    result = await feature_leer(feature_id=str(f.id))
    assert result["id"] == str(f.id)


# ─── feature_listar_por_proyecto ─────────────────────────────────────────────

@pytest.mark.asyncio
async def test_feature_listar_por_proyecto_empty(mocker):
    from backend.mcp_server.tools.feature import feature_listar_por_proyecto

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.feature.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.feature.feature_service.listar_por_proyecto", new=AsyncMock(return_value=[]))

    result = await feature_listar_por_proyecto(proyecto_id=str(uuid.uuid4()))
    assert result == []


@pytest.mark.asyncio
async def test_feature_listar_por_proyecto_excludes_feature(mocker):
    from backend.mcp_server.tools.feature import feature_listar_por_proyecto

    db = AsyncMock()
    f1 = _feature_obj()
    f2 = _feature_obj()
    mocker.patch("backend.mcp_server.tools.feature.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.feature.feature_service.listar_por_proyecto", new=AsyncMock(return_value=[f1, f2]))

    result = await feature_listar_por_proyecto(
        proyecto_id=str(uuid.uuid4()),
        excluir_feature_id=str(f1.id),
    )
    ids = [r["id"] for r in result]
    assert str(f1.id) not in ids
    assert str(f2.id) in ids


@pytest.mark.asyncio
async def test_feature_listar_por_proyecto_includes_all_when_no_excluir(mocker):
    from backend.mcp_server.tools.feature import feature_listar_por_proyecto

    db = AsyncMock()
    features = [_feature_obj() for _ in range(3)]
    mocker.patch("backend.mcp_server.tools.feature.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.feature.feature_service.listar_por_proyecto", new=AsyncMock(return_value=features))

    result = await feature_listar_por_proyecto(proyecto_id=str(uuid.uuid4()))
    assert len(result) == 3


@pytest.mark.asyncio
async def test_feature_listar_maps_estado_to_value(mocker):
    from backend.mcp_server.tools.feature import feature_listar_por_proyecto

    db = AsyncMock()
    f = _feature_obj()
    mocker.patch("backend.mcp_server.tools.feature.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.feature.feature_service.listar_por_proyecto", new=AsyncMock(return_value=[f]))

    result = await feature_listar_por_proyecto(proyecto_id=str(uuid.uuid4()))
    assert result[0]["estado_flujo_feature"] == "BORRADOR"


@pytest.mark.asyncio
async def test_feature_listar_maps_padre_id_to_string(mocker):
    from backend.mcp_server.tools.feature import feature_listar_por_proyecto

    db = AsyncMock()
    padre_id = uuid.uuid4()
    f = _feature_obj(padre_id=padre_id)
    mocker.patch("backend.mcp_server.tools.feature.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.feature.feature_service.listar_por_proyecto", new=AsyncMock(return_value=[f]))

    result = await feature_listar_por_proyecto(proyecto_id=str(uuid.uuid4()))
    assert result[0]["feature_padre_id"] == str(padre_id)


@pytest.mark.asyncio
async def test_feature_listar_padre_id_none_when_no_padre(mocker):
    from backend.mcp_server.tools.feature import feature_listar_por_proyecto

    db = AsyncMock()
    f = _feature_obj(padre_id=None)
    mocker.patch("backend.mcp_server.tools.feature.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.feature.feature_service.listar_por_proyecto", new=AsyncMock(return_value=[f]))

    result = await feature_listar_por_proyecto(proyecto_id=str(uuid.uuid4()))
    assert result[0]["feature_padre_id"] is None
