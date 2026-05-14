"""Unit tests for backend.mcp_server.tools.componente."""
from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

import pytest

from backend.database import DatabaseSessionError


def _make_session_ctx(db_mock):
    @asynccontextmanager
    async def _ctx():
        yield db_mock
    return _ctx


def _comp_obj():
    obj = MagicMock()
    obj.id = uuid.uuid4()
    return obj


def _nfr_obj(nfr_id=None):
    obj = MagicMock()
    obj.id = nfr_id or uuid.uuid4()
    return obj


# ─── componente_crear ─────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_componente_crear_without_tecnologias(mocker):
    from backend.mcp_server.tools.componente import componente_crear

    db = AsyncMock()
    comp = _comp_obj()
    mocker.patch("backend.mcp_server.tools.componente.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.componente.componente_service.create", new=AsyncMock(return_value=comp))
    mocker.patch("backend.mcp_server.tools.componente.componente_service.get", new=AsyncMock(return_value=comp))
    mocker.patch("backend.mcp_server.tools.componente._ser", return_value={"id": str(comp.id)})

    result = await componente_crear(
        feature_id=str(uuid.uuid4()),
        nombre="API",
        responsabilidad="Handles REST",
    )
    assert result["id"] == str(comp.id)


@pytest.mark.asyncio
async def test_componente_crear_with_tecnologias(mocker):
    from backend.mcp_server.tools.componente import componente_crear

    db = AsyncMock()
    comp = _comp_obj()
    mocker.patch("backend.mcp_server.tools.componente.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.componente.componente_service.create", new=AsyncMock(return_value=comp))
    mocker.patch("backend.mcp_server.tools.componente.componente_service.get", new=AsyncMock(return_value=comp))
    tec_create = mocker.patch("backend.mcp_server.tools.componente.tecnologia_service.create", new=AsyncMock(return_value=MagicMock()))
    mocker.patch("backend.mcp_server.tools.componente._ser", return_value={"id": str(comp.id)})

    await componente_crear(
        feature_id=str(uuid.uuid4()),
        nombre="API",
        responsabilidad="Handles REST",
        tecnologias=[{"nombre": "FastAPI", "version": "0.115"}],
    )
    tec_create.assert_awaited_once()


# ─── componente_leer ─────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_componente_leer_returns_list(mocker):
    from backend.mcp_server.tools.componente import componente_leer

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.componente.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.componente.componente_service.listar_por_feature", new=AsyncMock(return_value=[]))
    mocker.patch("backend.mcp_server.tools.componente._ser", return_value=[])

    result = await componente_leer(feature_id=str(uuid.uuid4()))
    assert result == []


# ─── tecnologia_leer ──────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_tecnologia_leer_returns_list(mocker):
    from backend.mcp_server.tools.componente import tecnologia_leer

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.componente.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.componente.tecnologia_service.listar_por_componente", new=AsyncMock(return_value=[]))
    mocker.patch("backend.mcp_server.tools.componente._ser", return_value=[])

    result = await tecnologia_leer(componente_id=str(uuid.uuid4()))
    assert result == []


# ─── nfr_crear ───────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_nfr_crear_success(mocker):
    from backend.mcp_server.tools.componente import nfr_crear

    db = AsyncMock()
    nfr = _nfr_obj()
    mocker.patch("backend.mcp_server.tools.componente.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.componente.nfr_service.create", new=AsyncMock(return_value=nfr))
    mocker.patch("backend.mcp_server.tools.componente._ser", return_value={"id": str(nfr.id)})

    result = await nfr_crear(
        feature_id=str(uuid.uuid4()),
        metrica="p95_latency",
        valor=200.0,
        unidad="ms",
        tipo="LATENCIA",
    )
    assert result["id"] == str(nfr.id)


@pytest.mark.asyncio
async def test_nfr_crear_invalid_tipo_raises():
    from backend.mcp_server.tools.componente import nfr_crear
    with pytest.raises((ValueError, DatabaseSessionError)):
        await nfr_crear(
            feature_id=str(uuid.uuid4()),
            metrica="p95",
            valor=100.0,
            unidad="ms",
            tipo="INVALID_TIPO",
        )


# ─── nfr_leer ────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_nfr_leer_returns_list(mocker):
    from backend.mcp_server.tools.componente import nfr_leer

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.componente.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.componente.nfr_service.listar_por_feature", new=AsyncMock(return_value=[]))
    mocker.patch("backend.mcp_server.tools.componente._ser", return_value=[])

    result = await nfr_leer(feature_id=str(uuid.uuid4()))
    assert result == []


# ─── nfr_actualizar_estado ───────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_nfr_actualizar_estado_not_found(mocker):
    from backend.mcp_server.tools.componente import nfr_actualizar_estado

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.componente.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.componente.nfr_service.update", new=AsyncMock(return_value=None))

    with pytest.raises(ValueError, match="no encontrado"):
        await nfr_actualizar_estado(nfr_id=str(uuid.uuid4()), estado="CONFIRMADO")


@pytest.mark.asyncio
async def test_nfr_actualizar_estado_success(mocker):
    from backend.mcp_server.tools.componente import nfr_actualizar_estado

    db = AsyncMock()
    nfr = _nfr_obj()
    mocker.patch("backend.mcp_server.tools.componente.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.componente.nfr_service.update", new=AsyncMock(return_value=nfr))
    mocker.patch("backend.mcp_server.tools.componente._ser", return_value={"id": str(nfr.id)})

    result = await nfr_actualizar_estado(nfr_id=str(uuid.uuid4()), estado="CONFIRMADO")
    assert result["id"] == str(nfr.id)
